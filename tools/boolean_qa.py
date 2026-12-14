"""Offline Boolean and Google X-ray search string validator."""

from __future__ import annotations

import re
from typing import Any

from .common import ConfigGetter, ToolError, error, ok

BARE_GENERIC_TITLES = ("engineer", "developer", "manager", "lead", "analyst", "consultant", "specialist", "architect")

PROTECTED_QUERY_PATTERNS = (
    (r"\b(19[5-9]\d|20[0-2]\d)\b.*\b(grad|class of|born|alumni)\b", "Graduation year / age proxy filter"),
    (r"\b(grad|class of|born)\b.*\b(19[5-9]\d|20[0-2]\d)\b", "Graduation year / age proxy filter"),
    (r"\b(male|female|women only|men only|he/him|she/her)\b", "Gender targeting/exclusion"),
    (r"\b(young|recent grad|digital native|overqualified)\b", "Age proxy term"),
    (r"\b(veteran|military|idf|8200|national service)\b", "Military / veteran status filter"),
    (r"\b(citizen|citizenship|nationality|native speaker)\b", "Nationality / citizenship filter"),
    (r"\b(christian|muslim|jewish|hindu|catholic|religion)\b", "Religion filter"),
)


def _check_balanced_parens(q: str) -> bool:
    depth = 0
    in_quote = False
    for ch in q:
        if ch == '"':
            in_quote = not in_quote
        elif not in_quote:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth < 0:
                    return False
    return depth == 0


def _or_group_sizes(q: str) -> list[int]:
    sizes: list[int] = []
    for grp in re.findall(r"\(([^()]+)\)", q):
        parts = re.split(r"\bOR\b", grp)
        if len(parts) > 1:
            sizes.append(len(parts))
    return sizes


def validate_boolean(query: str, platform: str = "linkedin") -> dict[str, Any]:
    if platform not in ("linkedin", "xray", "ats", "job_board"):
        raise ToolError("invalid_platform", f"Unsupported platform: {platform}")

    q = query.strip()
    errors_found: list[str] = []
    warnings: list[str] = []

    if q.count('"') % 2 != 0:
        errors_found.append("Unbalanced double quotes.")
    if not _check_balanced_parens(q):
        errors_found.append("Unbalanced parentheses.")

    # Detect lowercase boolean operators outside quotes
    unquoted = re.sub(r'"[^"]*"', " ", q)
    if re.search(r"\b(and|or|not)\b", unquoted):
        errors_found.append("Lowercase boolean operator detected (and/or/not) — must be uppercase AND / OR / NOT.")

    # Check OR group bloat
    or_sizes = _or_group_sizes(q)
    bloated = [n for n in or_sizes if n > 8]
    if bloated:
        warnings.append(
            f"OR group has {max(bloated)} terms (limit 8) — split into two searches instead of overloading one string."
        )

    # Check bare generic quoted titles
    quoted_phrases = [m.strip().lower() for m in re.findall(r'"([^"]+)"', q)]
    bare_hits = [p for p in quoted_phrases if p in BARE_GENERIC_TITLES]
    if bare_hits:
        warnings.append(
            f"Bare generic title phrase(s) {sorted(set(bare_hits))} will pull noisy matches — use specific 2-4 word titles."
        )

    # Platform-specific checks
    words = q.split()
    if platform == "linkedin":
        if "*" in unquoted:
            errors_found.append("LinkedIn Boolean does not support '*' wildcards — list explicit variants instead.")
        if re.search(r"\b(site|inurl|intitle):", unquoted, re.IGNORECASE):
            errors_found.append("LinkedIn search does not support Google operators (site:, inurl:, intitle:).")
        if len(q) > 500:
            warnings.append(f"String is {len(q)} chars (>500) — split into two searches or separate Title vs Keyword fields.")
    elif platform == "xray":
        if not re.search(r"\bsite:", unquoted, re.IGNORECASE):
            warnings.append("Google X-ray strings normally start with site: (e.g. site:linkedin.com/in/ or site:github.com).")
        if re.search(r"\bNOT\b", unquoted):
            errors_found.append("Google X-ray uses '-' for exclusions (-recruiter -jobs), not Boolean NOT.")
        if len(words) > 32:
            warnings.append(f"Google X-ray query is {len(words)} words (>32 Google limit) — split into two strings.")

    # Gate 4: protected-trait / proxy scan
    for pat, label in PROTECTED_QUERY_PATTERNS:
        if re.search(pat, q, re.IGNORECASE):
            errors_found.append(f"Gate 4 violation: {label}. Remove protected-trait or proxy terms.")

    status = "FAIL" if errors_found else ("WARN" if warnings else "PASS")
    return {
        "platform": platform,
        "status": status,
        "char_count": len(q),
        "word_count": len(words),
        "max_or_group_size": max(or_sizes) if or_sizes else 0,
        "errors": errors_found,
        "warnings": warnings,
        "reminder": "Manual search only — copy-paste into your own tool. Never scrape or automate.",
    }


def check_boolean_tool(args: dict[str, Any], *, config_getter: ConfigGetter | None = None, **kwargs: Any) -> str:
    del config_getter, kwargs
    try:
        args = args or {}
        query = args.get("query", "")
        platform = args.get("platform", "linkedin")
        if not isinstance(query, str) or not query.strip():
            raise ToolError("invalid_args", "Non-empty 'query' string is required.")
        return ok(validate_boolean(query, str(platform or "linkedin")))
    except ToolError as exc:
        return error(exc.code, exc.message, exc.details)
    except Exception as exc:  # noqa: BLE001
        return error("boolean_qa_failed", f"Boolean validator failed: {exc}")
