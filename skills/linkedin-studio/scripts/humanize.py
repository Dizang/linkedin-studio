#!/usr/bin/env python3
"""
humanize.py - offline 3-pass humanizer using the merged LinkedIn Studio lexicon.

Adapted under the MIT License from Jakeschincariol/linkedin-agent-skill and
pedrambuilds/linkedin-agent-skill.

Passes:
  1. INVISIBLE   delete/normalize zero-width, bidi, tag, BOM, and hard spaces.
  2. TYPOGRAPHIC em dash -> comma, en dash -> hyphen, curly -> straight quotes,
                 ellipsis -> three dots, bullets -> hyphen.
  3. LEXICAL     replace 188 stock AI words/phrases with plain English while
                 preserving capitalization and protecting URLs/emails.

Watch terms and structural tells are reported for manual rewrite, never blindly
rewritten by regex.

Usage:
  python humanize.py draft.txt --report
  python humanize.py draft.txt -o clean.txt --report
  python humanize.py draft.txt --json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
LEX = os.path.join(HERE, "slop.json")

URL_RE = re.compile(r"https?://\S+|www\.\S+|\S+@\S+\.\S+")
SENT_RE = re.compile(r"[^.!?\n]+[.!?]*")


def load_lexicon(path: str = LEX) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _cp(spec: str):
    if "-" in spec:
        a, b = spec.split("-")
        return (int(a[2:], 16), int(b[2:], 16))
    return int(spec[2:], 16)


def protect_urls(text: str):
    found = []

    def stash(m):
        found.append(m.group(0))
        return f"\x00URL{len(found) - 1}\x00"

    return URL_RE.sub(stash, text), found


def restore_urls(text: str, found: list[str]) -> str:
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


def pass_invisible(text: str, lex: dict):
    hits = []
    for entry in lex.get("invisible", []):
        cp = _cp(entry["cp"])
        if isinstance(cp, tuple):
            pattern = "[" + re.escape(chr(cp[0])) + "-" + re.escape(chr(cp[1])) + "]"
        else:
            pattern = re.escape(chr(cp))
        n = len(re.findall(pattern, text))
        if n:
            hits.append({"name": entry["cp"] + " " + entry["name"], "count": n, "action": entry["action"]})
            text = re.sub(pattern, "" if entry["action"] == "delete" else " ", text)
    stray = [c for c in text if unicodedata.category(c) == "Cf"]
    if stray:
        hits.append({"name": "other invisible format chars", "count": len(stray), "action": "delete"})
        text = "".join(c for c in text if unicodedata.category(c) != "Cf")
    return text, hits


def pass_typographic(text: str, lex: dict):
    hits = []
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


def pass_lexical(text: str, lex: dict):
    hits = []
    entries = sorted(lex.get("phrases", []) + lex.get("words", []), key=lambda e: len(e["find"]), reverse=True)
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


def scan_watch(text: str, lex: dict):
    hits = []
    for term in lex.get("watch", []):
        pattern = re.compile(r"\b" + re.escape(term).replace(r"\ ", r"\s+") + r"\b", re.IGNORECASE)
        n = len(pattern.findall(text))
        if n:
            hits.append({"term": term, "count": n})
    return hits


def scan_structures(text: str, lex: dict):
    flags = []
    for s in lex.get("structures", []):
        try:
            pattern = re.compile(s["regex"], re.MULTILINE)
        except re.error:
            continue
        found = pattern.findall(text)
        if found:
            flags.append({"name": s["name"], "count": len(found), "fix": s["fix"]})
    lens = [len(s.split()) for s in SENT_RE.findall(text) if len(s.split()) > 2]
    if len(lens) >= 4:
        mean = sum(lens) / len(lens)
        var = sum((n - mean) ** 2 for n in lens) / len(lens)
        cv = (var**0.5) / mean if mean else 0
        if cv < 0.35:
            flags.append(
                {
                    "name": f"Uniform sentence length (variation {cv:.2f})",
                    "count": len(lens),
                    "fix": "Break one sentence in half. Let another run long. Machines write even.",
                }
            )
    return flags


def humanize(text: str, lex: dict):
    text, urls = protect_urls(text)
    text, inv = pass_invisible(text, lex)
    text, typo = pass_typographic(text, lex)
    text, lexi = pass_lexical(text, lex)
    text = restore_urls(text, urls)
    cleaned = text.strip() + "\n"
    return cleaned, {
        "invisible": inv,
        "typographic": typo,
        "lexical": lexi,
        "watch": scan_watch(cleaned, lex),
        "structures": scan_structures(cleaned, lex),
    }


def render_report(report: dict, out=sys.stderr) -> None:
    def head(title: str) -> None:
        print(f"\n{title}\n" + "-" * len(title), file=out)

    total = (
        sum(h["count"] for h in report["invisible"])
        + sum(h["count"] for h in report["typographic"])
        + sum(h["count"] for h in report["lexical"])
    )
    head("HUMANIZE REPORT")
    print(
        f"{total} machine artefacts removed, {len(report['structures'])} structural tells, "
        f"{len(report['watch'])} watch terms flagged",
        file=out,
    )
    if report["invisible"]:
        head("1. INVISIBLE CHARACTERS")
        for h in report["invisible"]:
            print(f"  {h['count']:>3}x  {h['name']}  -> {h['action']}", file=out)
    if report["typographic"]:
        head("2. TYPOGRAPHY")
        for h in report["typographic"]:
            print(f"  {h['count']:>3}x  {h['name']}  -> {h['to']}", file=out)
    if report["lexical"]:
        head("3. SLOP LEXICON")
        for h in report["lexical"]:
            print(f"  {h['count']:>3}x  {h['find']}  -> {h['replace']}   [{h['family']}]", file=out)
    if report["watch"]:
        head("4. WATCH TERMS  (review by hand)")
        for h in report["watch"]:
            print(f"  {h['count']:>3}x  {h['term']}", file=out)
    if report["structures"]:
        head("5. STRUCTURAL TELLS  (not auto-fixed - rewrite these yourself)")
        for h in report["structures"]:
            print(f"  {h['count']:>3}x  {h['name']}\n        {h['fix']}", file=out)
    if not any(report.values()):
        head("CLEAN")
        print("  Nothing to strip.", file=out)
    print("", file=out)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    ap = argparse.ArgumentParser(description="Strip the machine fingerprint out of a draft.")
    ap.add_argument("input", nargs="?", default="-", help="file, or - for stdin")
    ap.add_argument("-o", "--out", help="write cleaned text here instead of stdout")
    ap.add_argument("--report", action="store_true", help="print what changed, to stderr")
    ap.add_argument("--json", action="store_true", help="emit {text, report} as JSON")
    ap.add_argument("--lexicon", default=LEX, help="path to slop.json")
    args = ap.parse_args()

    raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    lex = load_lexicon(args.lexicon)
    clean, report = humanize(raw, lex)

    if args.json:
        print(json.dumps({"text": clean, "report": report}, indent=2, ensure_ascii=False))
        return
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(clean)
        print(f"wrote {args.out}", file=sys.stderr)
    else:
        sys.stdout.write(clean)
    if args.report:
        render_report(report)


if __name__ == "__main__":
    main()
