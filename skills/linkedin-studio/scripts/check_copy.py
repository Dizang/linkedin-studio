#!/usr/bin/env python3
"""
check_copy.py - standalone CLI for LinkedIn Studio's pre-send copy QA gate.

Usage:
  python check_copy.py invite draft.txt
  python check_copy.py post draft.txt --json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[3]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from tools.copy_qa import CHANNEL_LIMITS, check_copy  # noqa: E402


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    ap = argparse.ArgumentParser(description="Validate LinkedIn or outreach copy against channel rules.")
    ap.add_argument("channel", choices=sorted(CHANNEL_LIMITS.keys()))
    ap.add_argument("input", nargs="?", default="-", help="file path, or - for stdin")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true", help="exit 1 on FAIL")
    args = ap.parse_args()

    text = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8")
    res = check_copy(text, args.channel)
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"COPY QA [{res['channel']}] -> {res['status']} ({res['char_count']} chars, {res['word_count']} words)")
        for e in res["errors"]:
            print(f"  ERROR: {e}")
        for w in res["warnings"]:
            print(f"  WARN:  {w}")
        if res["confirm_placeholders"]:
            print(f"  CONFIRM: {', '.join(res['confirm_placeholders'])}")
    if args.strict and res["status"] == "FAIL":
        sys.exit(1)


if __name__ == "__main__":
    main()
