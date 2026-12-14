#!/usr/bin/env python3
"""
detect.py - offline five-check panel that scores how machine-written a draft looks.

Adapted under the MIT License from Jakeschincariol/linkedin-agent-skill and
pedrambuilds/linkedin-agent-skill.

Exit code contract (resolves scan2 Finding 8):
  - Default: exits 0 whenever the detection panel renders cleanly (non-zero only
    on missing input or broken lexicon).
  - Pass --strict to exit 1 when the final verdict is REVIEW or FLAGGED (for CI).

Local heuristics only: never calls GPTZero, Originality, Copyleaks, Winston, or
Turnitin and never promises their verdict.

Usage:
  python detect.py draft.txt
  python detect.py before.txt after.txt
  python detect.py draft.txt --json
  python detect.py draft.txt --strict
"""

from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
LEX = os.path.join(HERE, "slop.json")

SENT_RE = re.compile(r"[^.!?\n]+[.!?]*")
WORD_RE = re.compile(r"[A-Za-z']+")
CONTRACTIONS = re.compile(r"\b\w+'(?:s|t|re|ve|ll|d|m)\b", re.IGNORECASE)
PRONOUNS = re.compile(r"\b(i|me|my|mine|we|us|our|you|your)\b", re.IGNORECASE)
NUMBERS = re.compile(r"\b\d[\d,.]*%?\b|\$\d")
PROPER = re.compile(r"(?<![.!?]\s)(?<!^)\b[A-Z][a-z]{2,}\b", re.MULTILINE)

CHECKS = ["BURSTINESS", "SPECIFICITY", "SLOP DENSITY", "FINGERPRINT", "VOICE"]


def clamp(n: float) -> float:
    return max(0.0, min(100.0, n))


def scale(value: float, human: float, machine: float) -> float:
    if human == machine:
        return 50.0
    return clamp((value - machine) / (human - machine) * 100.0)


def sentences(text: str):
    return [s.strip() for s in SENT_RE.findall(text) if len(s.split()) > 2]


def words(text: str):
    return WORD_RE.findall(text)


def check_burstiness(text: str):
    lens = [len(s.split()) for s in sentences(text)]
    if len(lens) < 4:
        return 50.0, "too short to judge"
    mean = statistics.mean(lens)
    cv = statistics.pstdev(lens) / mean if mean else 0
    return scale(cv, human=0.70, machine=0.22), f"variation {cv:.2f} across {len(lens)} sentences (want 0.55+)"


def check_specificity(text: str):
    w = words(text)
    if len(w) < 25:
        return 50.0, "too short to judge"
    per100 = 100 / len(w)
    hits = len(NUMBERS.findall(text)) + len(set(PROPER.findall(text)))
    density = hits * per100
    return scale(density, human=6.0, machine=0.5), f"{hits} concrete markers, {density:.1f} per 100 words (want 4+)"


def check_slop(text: str, lex: dict):
    w = words(text)
    if not w:
        return 50.0, "empty"
    hits, found = 0, []
    terms = [e["find"] for e in lex.get("words", []) + lex.get("phrases", [])] + list(lex.get("watch", []))
    for term in terms:
        pattern = re.compile(r"\b" + re.escape(term).replace(r"\ ", r"\s+") + r"\b", re.IGNORECASE)
        n = len(pattern.findall(text))
        if n:
            hits += n
            found.append(term)
    density = hits * 100 / len(w)
    score = scale(density, human=0.0, machine=4.0)
    detail = f"{hits} stock terms, {density:.1f} per 100 words"
    if found:
        top = sorted(set(found))
        detail += " (" + ", ".join(top[:4]) + (", ..." if len(top) > 4 else "") + ")"
    return score, detail


def check_fingerprint(text: str):
    invisible = sum(1 for c in text if unicodedata.category(c) == "Cf")
    em = text.count("\u2014")
    curly = sum(text.count(c) for c in "\u2018\u2019\u201c\u201d")
    ellip = text.count("\u2026")
    nbsp = sum(text.count(c) for c in "\u00a0\u202f\u2009")
    total = invisible * 4 + em * 2 + curly + ellip + nbsp
    per1k = total * 1000 / max(len(text), 1)
    score = scale(per1k, human=0.0, machine=12.0)
    detail = f"{invisible} invisible, {em} em dash, {curly} curly quote, {ellip} ellipsis, {nbsp} hard space"
    return score, detail


def check_voice(text: str, lex: dict):
    w = words(text)
    if len(w) < 25:
        return 50.0, "too short to judge"
    per100 = 100 / len(w)
    contractions = len(CONTRACTIONS.findall(text)) * per100
    person = len(PRONOUNS.findall(text)) * per100
    tells, names = 0, []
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
        scale(contractions, human=3.0, machine=0.0) * 0.35
        + scale(person, human=8.0, machine=1.0) * 0.35
        + clamp(100 - tells * 22) * 0.30
    )
    if uniform:
        score -= 12
        names.append("uniform-bullets")
    detail = f"{contractions:.1f} contractions, {person:.1f} personal pronouns per 100 words, {tells} structural tell(s)"
    if names:
        detail += " [" + ", ".join(names[:4]) + "]"
    return clamp(score), detail


def run(text: str, lex: dict):
    results = {
        "BURSTINESS": check_burstiness(text),
        "SPECIFICITY": check_specificity(text),
        "SLOP DENSITY": check_slop(text, lex),
        "FINGERPRINT": check_fingerprint(text),
        "VOICE": check_voice(text, lex),
    }
    scores = [results[c][0] for c in CHECKS]
    overall = statistics.mean(scores) * 0.6 + min(scores) * 0.4
    verdict = "PASS" if overall >= 70 and min(scores) >= 55 else ("REVIEW" if overall >= 50 else "FLAGGED")
    return results, overall, verdict


def bar(score: float, width: int = 24) -> str:
    filled = round(score / 100 * width)
    return "#" * filled + "." * (width - filled)


def render(results: dict, overall: float, verdict: str, label=None, out=sys.stdout) -> None:
    title = "AI DETECTION PANEL" + (f"  -  {label}" if label else "")
    print("\n" + title, file=out)
    print("=" * max(len(title), 62), file=out)
    for name in CHECKS:
        score, detail = results[name]
        print(f"  {name:<13} {bar(score)} {score:5.1f}", file=out)
        print(f"  {'':<13} {detail}", file=out)
    print("-" * 62, file=out)
    print(f"  {'HUMAN SCORE':<13} {bar(overall)} {overall:5.1f}   {verdict}", file=out)
    if verdict != "PASS":
        weakest = min(CHECKS, key=lambda c: results[c][0])
        print(f"\n  Weakest signal: {weakest}. Fix that first.", file=out)
    print("", file=out)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    ap = argparse.ArgumentParser(description="Score how machine-written a draft looks.")
    ap.add_argument("input", nargs="?", default="-", help="file, or - for stdin")
    ap.add_argument("compare", nargs="?", help="second file, to show before/after")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true", help="exit 1 if final verdict is not PASS")
    ap.add_argument("--lexicon", default=LEX)
    args = ap.parse_args()

    lex = json.load(open(args.lexicon, encoding="utf-8"))
    read = lambda p: sys.stdin.read() if p == "-" else open(p, encoding="utf-8").read()

    targets = [(args.input, read(args.input))]
    if args.compare:
        targets.append((args.compare, read(args.compare)))

    payload = []
    computed = []
    for name, text in targets:
        results, overall, verdict = run(text, lex)
        computed.append((name, results, overall, verdict))
        payload.append(
            {
                "source": name,
                "checks": {k: {"score": round(v[0], 1), "detail": v[1]} for k, v in results.items()},
                "human_score": round(overall, 1),
                "verdict": verdict,
            }
        )

    if args.json:
        print(json.dumps(payload if args.compare else payload[0], indent=2, ensure_ascii=False))
    else:
        for name, results, overall, verdict in computed:
            render(results, overall, verdict, label=os.path.basename(name) if args.compare else None)
        if args.compare:
            a, b = payload
            delta = b["human_score"] - a["human_score"]
            print(f"  {a['human_score']:.1f} {a['verdict']}  ->  {b['human_score']:.1f} {b['verdict']}   ({delta:+.1f})\n")

    if args.strict and payload[-1]["verdict"] != "PASS":
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
