"""Offline 3-pass humanizer and 5-signal AI-tell detection engine.

Adapted under the MIT License from Jakeschincariol/linkedin-agent-skill
(humanize.py, detect.py, slop.json) and pedrambuilds/linkedin-agent-skill
(words.json). Runs 100% locally with Python standard library only.
"""

from __future__ import annotations

import json
import re
import statistics
import unicodedata
from pathlib import Path
from typing import Any

from .common import SLOP_JSON, ConfigGetter, ToolError, error, ok

URL_RE = re.compile(r"https?://\S+|www\.\S+|\S+@\S+\.\S+")
SENT_RE = re.compile(r"[^.!?\n]+[.!?]*")
WORD_RE = re.compile(r"[A-Za-z']+")
CONTRACTIONS = re.compile(r"\b\w+'(?:s|t|re|ve|ll|d|m)\b", re.IGNORECASE)
PRONOUNS = re.compile(r"\b(i|me|my|mine|we|us|our|you|your)\b", re.IGNORECASE)
NUMBERS = re.compile(r"\b\d[\d,.]*%?\b|\$\d")
PROPER = re.compile(r"(?<![.!?]\s)(?<!^)\b[A-Z][a-z]{2,}\b", re.MULTILINE)

CHECKS = ("BURSTINESS", "SPECIFICITY", "SLOP DENSITY", "FINGERPRINT", "VOICE")


def load_lexicon(path: Path | str = SLOP_JSON) -> dict[str, Any]:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _cp(spec: str) -> int | tuple[int, int]:
    if "-" in spec:
        a, b = spec.split("-")
        return (int(a[2:], 16), int(b[2:], 16))
    return int(spec[2:], 16)


def _protect_urls(text: str) -> tuple[str, list[str]]:
    found: list[str] = []

    def stash(m: re.Match[str]) -> str:
        found.append(m.group(0))
        return f"\x00URL{len(found) - 1}\x00"

    return URL_RE.sub(stash, text), found


def _restore_urls(text: str, found: list[str]) -> str:
    for i, url in enumerate(found):
        text = text.replace(f"\x00URL{i}\x00", url)
    return text


def _match_case(src: str, repl: str) -> str:
    if not repl:
        return repl
    if src.isupper() and len(src) > 1:
        return repl.upper()
    if src[0].isupper():
        return repl[0].upper() + repl[1:]
    return repl


def pass_invisible(text: str, lex: dict[str, Any]) -> tuple[str, list[dict[str, Any]]]:
    hits: list[dict[str, Any]] = []
    for entry in lex.get("invisible", []):
        cp = _cp(entry["cp"])
        if isinstance(cp, tuple):
            pattern = "[" + re.escape(chr(cp[0])) + "-" + re.escape(chr(cp[1])) + "]"
        else:
            pattern = re.escape(chr(cp))
        n = len(re.findall(pattern, text))
        if n:
            hits.append({"name": f"{entry['cp']} {entry['name']}", "count": n, "action": entry["action"]})
            text = re.sub(pattern, "" if entry["action"] == "delete" else " ", text)
    stray = [c for c in text if unicodedata.category(c) == "Cf"]
    if stray:
        hits.append({"name": "other invisible format chars", "count": len(stray), "action": "delete"})
        text = "".join(c for c in text if unicodedata.category(c) != "Cf")
    return text, hits


def pass_typographic(text: str, lex: dict[str, Any]) -> tuple[str, list[dict[str, Any]]]:
    hits: list[dict[str, Any]] = []
    for entry in lex.get("typographic", []):
        ch = entry["from"]
        n = text.count(ch)
        if not n:
            continue
        hits.append({"name": f"{ch} {entry['name']}", "count": n, "to": entry["to"].strip() or "(space)"})
        if ch == "\u2014":
            text = re.sub(r"\s*\u2014\s*", ", ", text)
        elif ch == "\u2013":
            text = re.sub(r"\s*\u2013\s*(?=\d)", "-", text)
            text = re.sub(r"\s+\u2013\s+", ", ", text)
            text = text.replace("\u2013", "-")
        else:
            text = text.replace(ch, entry["to"])
    text = re.sub(r",\s*([,.;:!?])", r"\1", text)
    text = re.sub(r",\s*\n", "\n", text)
    return text, hits


def pass_lexical(text: str, lex: dict[str, Any]) -> tuple[str, list[dict[str, Any]]]:
    hits: list[dict[str, Any]] = []
    entries = sorted(
        lex.get("phrases", []) + lex.get("words", []),
        key=lambda e: len(e["find"]),
        reverse=True,
    )
    for entry in entries:
        find = entry["find"]
        pattern = re.compile(r"\b" + re.escape(find).replace(r"\ ", r"\s+") + r"\b", re.IGNORECASE)
        found = pattern.findall(text)
        if not found:
            continue
        hits.append(
            {
                "find": find,
                "replace": entry["replace"] or "(deleted)",
                "count": len(found),
                "family": entry.get("family", "lexicon"),
            }
        )
        text = pattern.sub(lambda m, r=entry["replace"]: _match_case(m.group(0), r), text)

    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"(?m)^[ \t]*([,.;:])\s*", "", text)
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    text = re.sub(r"(?m)^[ \t]+$", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(
        r",\s*(also|so|still|basically|in the end)\s*,\s*",
        lambda m: ". " + m.group(1)[0].upper() + m.group(1)[1:] + ", ",
        text,
    )
    return text, hits


def scan_watch_terms(text: str, lex: dict[str, Any]) -> list[dict[str, Any]]:
    hits: list[dict[str, Any]] = []
    for term in lex.get("watch", []):
        pattern = re.compile(r"\b" + re.escape(term).replace(r"\ ", r"\s+") + r"\b", re.IGNORECASE)
        n = len(pattern.findall(text))
        if n:
            hits.append({"term": term, "count": n})
    return hits


def scan_structures(text: str, lex: dict[str, Any]) -> list[dict[str, Any]]:
    flags: list[dict[str, Any]] = []
    for s in lex.get("structures", []):
        try:
            pattern = re.compile(s["regex"], re.MULTILINE)
        except re.error:
            continue
        found = pattern.findall(text)
        if found:
            flags.append({"id": s.get("id", ""), "name": s["name"], "count": len(found), "fix": s["fix"]})
    lens = [len(s.split()) for s in SENT_RE.findall(text) if len(s.split()) > 2]
    if len(lens) >= 4:
        mean = sum(lens) / len(lens)
        var = sum((n - mean) ** 2 for n in lens) / len(lens)
        cv = (var**0.5) / mean if mean else 0
        if cv < 0.35:
            flags.append(
                {
                    "id": "uniform-sentences",
                    "name": f"Uniform sentence length (variation {cv:.2f})",
                    "count": len(lens),
                    "fix": "Break one sentence in half. Let another run long. Machines write even.",
                }
            )
    return flags


def humanize(text: str, lex: dict[str, Any] | None = None) -> tuple[str, dict[str, Any]]:
    lex = lex or load_lexicon()
    text, urls = _protect_urls(text)
    text, inv = pass_invisible(text, lex)
    text, typo = pass_typographic(text, lex)
    text, lexi = pass_lexical(text, lex)
    text = _restore_urls(text, urls)
    cleaned = text.strip() + "\n"
    report = {
        "invisible": inv,
        "typographic": typo,
        "lexical": lexi,
        "watch": scan_watch_terms(cleaned, lex),
        "structures": scan_structures(cleaned, lex),
    }
    report["artefacts_removed"] = (
        sum(h["count"] for h in inv) + sum(h["count"] for h in typo) + sum(h["count"] for h in lexi)
    )
    return cleaned, report


def _clamp(n: float) -> float:
    return max(0.0, min(100.0, n))


def _scale(value: float, human_val: float, machine_val: float) -> float:
    if human_val == machine_val:
        return 50.0
    return _clamp((value - machine_val) / (human_val - machine_val) * 100.0)


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in SENT_RE.findall(text) if len(s.split()) > 2]


def _words(text: str) -> list[str]:
    return WORD_RE.findall(text)


def _check_burstiness(text: str) -> tuple[float, str]:
    lens = [len(s.split()) for s in _sentences(text)]
    if len(lens) < 4:
        return 50.0, "too short to judge (<4 sentences)"
    mean = statistics.mean(lens)
    cv = statistics.pstdev(lens) / mean if mean else 0.0
    score = _scale(cv, human_val=0.70, machine_val=0.22)
    return score, f"variation {cv:.2f} across {len(lens)} sentences (want 0.55+)"


def _check_specificity(text: str) -> tuple[float, str]:
    w = _words(text)
    if len(w) < 25:
        return 50.0, "too short to judge (<25 words)"
    per100 = 100.0 / len(w)
    hits = len(NUMBERS.findall(text)) + len(set(PROPER.findall(text)))
    density = hits * per100
    score = _scale(density, human_val=6.0, machine_val=0.5)
    return score, f"{hits} concrete markers, {density:.1f} per 100 words (want 4+)"


def _check_slop(text: str, lex: dict[str, Any]) -> tuple[float, str]:
    w = _words(text)
    if not w:
        return 50.0, "empty"
    hits = 0
    found: list[str] = []
    terms = [e["find"] for e in lex.get("words", []) + lex.get("phrases", [])] + list(lex.get("watch", []))
    for term in terms:
        pattern = re.compile(r"\b" + re.escape(term).replace(r"\ ", r"\s+") + r"\b", re.IGNORECASE)
        n = len(pattern.findall(text))
        if n:
            hits += n
            found.append(term)
    density = hits * 100.0 / len(w)
    score = _scale(density, human_val=0.0, machine_val=4.0)
    detail = f"{hits} stock terms, {density:.1f} per 100 words"
    if found:
        top = sorted(set(found))
        detail += " (" + ", ".join(top[:4]) + (", ..." if len(top) > 4 else "") + ")"
    return score, detail


def _check_fingerprint(text: str) -> tuple[float, str]:
    invisible = sum(1 for c in text if unicodedata.category(c) == "Cf")
    em = text.count("\u2014")
    curly = sum(text.count(c) for c in "\u2018\u2019\u201c\u201d")
    ellip = text.count("\u2026")
    nbsp = sum(text.count(c) for c in "\u00a0\u202f\u2009")
    total = invisible * 4 + em * 2 + curly + ellip + nbsp
    per1k = total * 1000.0 / max(len(text), 1)
    score = _scale(per1k, human_val=0.0, machine_val=12.0)
    detail = (
        f"{invisible} invisible, {em} em dash, {curly} curly quote, "
        f"{ellip} ellipsis, {nbsp} hard space"
    )
    return score, detail


def _check_voice(text: str, lex: dict[str, Any]) -> tuple[float, str]:
    w = _words(text)
    if len(w) < 25:
        return 50.0, "too short to judge (<25 words)"
    per100 = 100.0 / len(w)
    contractions = len(CONTRACTIONS.findall(text)) * per100
    person = len(PRONOUNS.findall(text)) * per100
    tells = 0
    names: list[str] = []
    for s in lex.get("structures", []):
        try:
            n = len(re.compile(s["regex"], re.MULTILINE).findall(text))
        except re.error:
            continue
        if n:
            tells += n
            names.append(s["id"])
    bullets = [len(b.split()) for b in re.findall(r"(?m)^\s*[-*\u2022]\s+(.+)$", text)]
    uniform = len(bullets) >= 3 and statistics.pstdev(bullets) < 1.6
    score = (
        _scale(contractions, human_val=3.0, machine_val=0.0) * 0.35
        + _scale(person, human_val=8.0, machine_val=1.0) * 0.35
        + _clamp(100.0 - tells * 22.0) * 0.30
    )
    if uniform:
        score -= 12.0
        names.append("uniform-bullets")
    detail = (
        f"{contractions:.1f} contractions, {person:.1f} personal pronouns "
        f"per 100 words, {tells} structural tell(s)"
    )
    if names:
        detail += " [" + ", ".join(names[:4]) + "]"
    return _clamp(score), detail


def detect(text: str, lex: dict[str, Any] | None = None) -> dict[str, Any]:
    lex = lex or load_lexicon()
    results = {
        "BURSTINESS": _check_burstiness(text),
        "SPECIFICITY": _check_specificity(text),
        "SLOP DENSITY": _check_slop(text, lex),
        "FINGERPRINT": _check_fingerprint(text),
        "VOICE": _check_voice(text, lex),
    }
    scores = [results[c][0] for c in CHECKS]
    overall = statistics.mean(scores) * 0.6 + min(scores) * 0.4
    verdict = "PASS" if overall >= 70.0 and min(scores) >= 55.0 else ("REVIEW" if overall >= 50.0 else "FLAGGED")
    weakest = min(CHECKS, key=lambda c: results[c][0])
    word_count = len(_words(text))
    sent_count = len(_sentences(text))
    return {
        "checks": {k: {"score": round(v[0], 1), "detail": v[1]} for k, v in results.items()},
        "human_score": round(overall, 1),
        "verdict": verdict,
        "weakest_signal": weakest,
        "short_text_floor": word_count < 25 or sent_count < 4,
        "word_count": word_count,
        "sentence_count": sent_count,
        "char_count": len(text),
        "note": "Local heuristics only — not an external AI detector and never claims undetectability.",
    }


def humanize_tool(args: dict[str, Any], *, config_getter: ConfigGetter | None = None, **kwargs: Any) -> str:
    del config_getter, kwargs
    try:
        text = (args or {}).get("text", "")
        if not isinstance(text, str) or not text.strip():
            raise ToolError("invalid_args", "Non-empty 'text' string is required.")
        cleaned, report = humanize(text)
        return ok({"cleaned_text": cleaned, "report": report})
    except ToolError as exc:
        return error(exc.code, exc.message, exc.details)
    except Exception as exc:  # noqa: BLE001
        return error("humanize_failed", f"Humanizer failed: {exc}")


def detect_tool(args: dict[str, Any], *, config_getter: ConfigGetter | None = None, **kwargs: Any) -> str:
    del config_getter, kwargs
    try:
        text = (args or {}).get("text", "")
        compare_text = (args or {}).get("compare_text")
        if not isinstance(text, str) or not text.strip():
            raise ToolError("invalid_args", "Non-empty 'text' string is required.")
        lex = load_lexicon()
        primary = detect(text, lex)
        if compare_text is not None:
            if not isinstance(compare_text, str) or not compare_text.strip():
                raise ToolError("invalid_args", "'compare_text' must be a non-empty string when provided.")
            after = detect(compare_text, lex)
            delta = round(after["human_score"] - primary["human_score"], 1)
            return ok({"before": primary, "after": after, "delta": delta})
        return ok(primary)
    except ToolError as exc:
        return error(exc.code, exc.message, exc.details)
    except Exception as exc:  # noqa: BLE001
        return error("detect_failed", f"Detector failed: {exc}")
