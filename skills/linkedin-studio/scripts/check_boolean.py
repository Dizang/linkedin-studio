#!/usr/bin/env python3
"""
check_boolean.py - standalone CLI for LinkedIn Studio's Boolean & X-ray validator.

Usage:
  python check_boolean.py linkedin '("Backend Engineer" OR "Platform Engineer") AND Python'
  python check_boolean.py xray 'site:linkedin.com/in/ "Staff Engineer" Go -recruiter' --json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[3]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from tools.boolean_qa import validate_boolean  # noqa: E402


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    ap = argparse.ArgumentParser(description="Validate a Boolean or Google X-ray search string.")
    ap.add_argument("platform", choices=("linkedin", "xray", "ats", "job_board"))
    ap.add_argument("query", help="Search string, or - for stdin")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true", help="exit 1 on FAIL")
    args = ap.parse_args()

    q = sys.stdin.read() if args.query == "-" else args.query
    res = validate_boolean(q, args.platform)
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"BOOLEAN QA [{res['platform']}] -> {res['status']} ({res['char_count']} chars, {res['word_count']} words)")
        for e in res["errors"]:
            print(f"  ERROR: {e}")
        for w in res["warnings"]:
            print(f"  WARN:  {w}")
    if args.strict and res["status"] == "FAIL":
        sys.exit(1)


if __name__ == "__main__":
    main()
