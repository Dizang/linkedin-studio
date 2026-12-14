"""Deterministic LinkedIn & outreach copy pre-send QA gate."""

from __future__ import annotations

import re
from typing import Any

from .common import ConfigGetter, ToolError, error, get_setting, ok

URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
HASHTAG_RE = re.compile(r"(?<!\w)#\w+")
FILL_RE = re.compile(r"\[FILL:[^\]]*\]", re.IGNORECASE)
CONFIRM_RE = re.compile(r"\[confirm:[^\]]*\]", re.IGNORECASE)
WORD_RE = re.compile(r"\b[\w'-]+\b")

BANNED_OPENERS = (
    "i hope this finds you well",
    "i hope this message finds you well",
    "i came across your profile",
    "i was impressed by",
    "just checking in",
    "just bumping this",
    "circling back",
    "exciting opportunity",
    "partnership opportunity",
    "rockstar",
    "ninja",
    "great post!",
    "love this!",
    "so true!",
    "couldn't agree more",
    "this resonates",
)

ENGAGEMENT_BAIT_RE = re.compile(r"(?mi)^\s*(thoughts\?|agree\?|who else\?|am i wrong\?|drop a comment below\.?)\s*$")
FAKE_THREAD_RE = re.compile(r"(?mi)^\s*(re:|fwd:)\s+")
INVITE_ASK_RE = re.compile(
    r"\b(15[- ]?min|20[- ]?min|30[- ]?min|quick call|quick chat|hop on a call|book a time|calendly|"
    r"cal\.com|send your cv|send your resume|are you open to|would you be open|worth a chat|worth a call|"
    r"let's jump on|can we connect for a call)\b",
    re.IGNORECASE,
)
OPT_OUT_RE = re.compile(
    r"\b(stop|opt[- ]?out|unsubscribe|won't write again|will not write again|remove you|never hear from me|"
    r"no more messages|reply ['\"]?no['\"]?)\b",
    re.IGNORECASE,
)
PROTECTED_HOOK_PATTERNS = (
    (r"\b(graduated in|class of)\s+(19|20)\d{2}\b", "Graduation-year / age proxy reference"),
    (r"\b(digital native|young and energetic|recent grad only)\b", "Age-proxy wording"),
    (r"\b(unit\s*8200|8200\s*alumni|idf\s+unit|military unit)\b", "Military/service unit hook (prohibited)"),
    (r"\b(native english speaker|no accent)\b", "Nationality / accent proxy wording"),
    (r"\b(attractive|photogenic|looks young|friendly face)\b", "Appearance / photo scoring wording"),
)

CHANNEL_LIMITS: dict[str, dict[str, Any]] = {
    "invite": {"max_chars": 200, "zero_ask": True, "no_links": True},
    "first_dm": {"max_words": 110, "no_calendar_link": True},
    "followup_dm": {"max_words": 80},
    "inmail": {"min_chars": 120, "max_chars": 600},
    "post": {"recommended_min_chars": 400, "recommended_max_chars": 1500, "max_hashtags": 3, "no_body_links": True},
    "carousel_slide": {"max_words": 32},
    "comment": {"max_words": 100, "no_bait": True},
    "candidate_email": {"max_words": 120, "require_opt_out": True},
    "bd_email": {"max_words": 100, "require_opt_out": True},
    "mpc_email": {"max_words": 90, "require_opt_out": True},
    "sms": {"max_chars": 300, "require_opt_out": True},
}


def check_copy(text: str, channel: str, *, daily_invite_cap: int = 20) -> dict[str, Any]:
    if channel not in CHANNEL_LIMITS:
        raise ToolError("invalid_channel", f"Unsupported channel: {channel}")

    rules = CHANNEL_LIMITS[channel]
    stripped = text.strip()
    chars = len(stripped)
    words = len(WORD_RE.findall(stripped))
    lines = [ln for ln in stripped.splitlines() if ln.strip()]
    first_line = lines[0] if lines else ""

    errors_found: list[str] = []
    warnings: list[str] = []

    if "max_chars" in rules and chars > rules["max_chars"]:
        errors_found.append(f"Exceeds {channel} character cap: {chars}/{rules['max_chars']} chars.")
    if "max_words" in rules and words > rules["max_words"]:
        errors_found.append(f"Exceeds {channel} word cap: {words}/{rules['max_words']} words.")
    if "min_chars" in rules and chars < rules["min_chars"]:
        warnings.append(f"Short for {channel}: {chars} chars (typical floor {rules['min_chars']}).")
    if "recommended_min_chars" in rules and chars < rules["recommended_min_chars"]:
        warnings.append(f"Post is under {rules['recommended_min_chars']} chars ({chars}) — reads more like a short thought.")
    if "recommended_max_chars" in rules and chars > 2000:
        warnings.append(f"Post is over 2,000 chars ({chars}) — make sure every line earns its place.")

    fill_markers = FILL_RE.findall(stripped)
    if fill_markers:
        errors_found.append(f"Contains {len(fill_markers)} unfilled [FILL: ...] template marker(s).")

    confirm_markers = CONFIRM_RE.findall(stripped)

    if "\u2014" in stripped:
        warnings.append("Contains em dash (—); run humanize before sending.")

    lower = stripped.lower()
    for phrase in BANNED_OPENERS:
        if phrase in lower:
            warnings.append(f"Contains banned/cliché phrase: '{phrase}'.")

    if FAKE_THREAD_RE.search(stripped):
        errors_found.append("Contains fake 'Re:' / 'Fwd:' thread prefix.")

    if rules.get("zero_ask"):
        if INVITE_ASK_RE.search(stripped) or "?" in stripped:
            errors_found.append("Connection invite must contain ZERO asks (no call ask, pitch, or question).")

    links = URL_RE.findall(stripped)
    if rules.get("no_links") and links:
        errors_found.append("Links are not allowed in connection invites.")
    if rules.get("no_body_links") and links:
        warnings.append("Outbound link detected in post body — move link to the first comment to avoid reach suppression.")
    if rules.get("no_calendar_link") and any(
        d in link.lower() for link in links for d in ("calendly.com", "cal.com", "hubspot.com/meetings", "tidycal")
    ):
        errors_found.append("Do not put a booking/calendar link in first DM.")

    hashtags = HASHTAG_RE.findall(stripped)
    if "max_hashtags" in rules and len(hashtags) > rules["max_hashtags"]:
        warnings.append(f"Too many hashtags ({len(hashtags)}); max {rules['max_hashtags']} at the bottom.")
    if channel in ("invite", "first_dm", "followup_dm", "inmail", "candidate_email", "bd_email", "mpc_email", "sms") and hashtags:
        warnings.append(f"Remove hashtags from {channel} copy ({len(hashtags)} found).")

    if channel == "post":
        if ENGAGEMENT_BAIT_RE.search(stripped):
            warnings.append("Reflex engagement-bait closer detected ('Thoughts?' / 'Agree?'). Ask one concrete question instead.")
        if len(first_line) > 140:
            warnings.append(
                f"Line 1 is {len(first_line)} chars — may truncate on mobile (~140 char fold; ~210 desktop)."
            )

    if rules.get("require_opt_out") and not OPT_OUT_RE.search(stripped):
        errors_found.append(f"Missing plain opt-out line required for {channel}.")

    for pat, label in PROTECTED_HOOK_PATTERNS:
        if re.search(pat, stripped, re.IGNORECASE):
            errors_found.append(f"Gate 4 violation: {label}.")

    status = "FAIL" if errors_found else ("WARN" if warnings else "PASS")
    result: dict[str, Any] = {
        "channel": channel,
        "status": status,
        "char_count": chars,
        "word_count": words,
        "first_line_chars": len(first_line),
        "hashtag_count": len(hashtags),
        "link_count": len(links),
        "confirm_placeholders": confirm_markers,
        "errors": errors_found,
        "warnings": warnings,
    }
    if channel == "invite":
        result["invite_cap_label"] = f"[{chars}/200]"
        result["manual_safety_reminder"] = (
            f"Manual sending only; advisory daily cap {daily_invite_cap}/day [verify current platform limit before use]."
        )
    return result


def check_copy_tool(args: dict[str, Any], *, config_getter: ConfigGetter | None = None, **kwargs: Any) -> str:
    del kwargs
    try:
        args = args or {}
        text = args.get("text", "")
        channel = args.get("channel", "")
        if not isinstance(text, str) or not text.strip():
            raise ToolError("invalid_args", "Non-empty 'text' string is required.")
        cap = int(get_setting("daily_invite_cap", 20, getter=config_getter) or 20)
        return ok(check_copy(text, str(channel), daily_invite_cap=cap))
    except ToolError as exc:
        return error(exc.code, exc.message, exc.details)
    except Exception as exc:  # noqa: BLE001
        return error("copy_qa_failed", f"Copy QA failed: {exc}")
