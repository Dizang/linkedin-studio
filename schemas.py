"""JSON tool schemas for the LinkedIn Studio native Hermes plugin."""

from __future__ import annotations

HUMANIZE = {
    "name": "linkedin_studio_humanize",
    "description": (
        "Offline 3-pass text humanizer (invisible chars, typography, merged 209-term slop lexicon) "
        "plus structural tell and watch-term report. Runs 100% locally; never uploads text."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "text": {
                "type": "string",
                "minLength": 1,
                "description": "Draft text to clean and analyze.",
            }
        },
        "required": ["text"],
        "additionalProperties": False,
    },
}

DETECT = {
    "name": "linkedin_studio_detect",
    "description": (
        "Offline 5-signal AI-tell detection panel (BURSTINESS, SPECIFICITY, SLOP DENSITY, "
        "FINGERPRINT, VOICE). Optionally pass compare_text to score a before/after delta. "
        "Local heuristics only; never calls external APIs or claims third-party undetectability."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "text": {
                "type": "string",
                "minLength": 1,
                "description": "Primary draft text (or 'before' text when compare_text is set).",
            },
            "compare_text": {
                "type": "string",
                "description": "Optional revised ('after') draft to compute before/after score delta.",
            },
        },
        "required": ["text"],
        "additionalProperties": False,
    },
}

HOOKS = {
    "name": "linkedin_studio_hooks",
    "description": (
        "Search or list the 21 LinkedIn hook formulas (pattern, filled example, best_for, trap) "
        "from the bundled hooks.json catalog."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Optional keyword filter across hook name, best_for, and pattern.",
            },
            "ids": {
                "type": "array",
                "items": {"type": "integer", "minimum": 1, "maximum": 21},
                "description": "Optional list of specific hook IDs (1-21) to retrieve.",
            },
        },
        "additionalProperties": False,
    },
}

CHECK_COPY = {
    "name": "linkedin_studio_check_copy",
    "description": (
        "Deterministic pre-send QA gate for LinkedIn copy: validates exact char/word caps per channel, "
        "invite zero-ask rule, mobile truncation preview, hashtags/links, email opt-out line, "
        "unfilled [FILL:] / [confirm:] markers, banned openers, and protected-trait keyword leaks."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "text": {
                "type": "string",
                "minLength": 1,
                "description": "Copy-paste draft to validate.",
            },
            "channel": {
                "type": "string",
                "enum": [
                    "invite",
                    "first_dm",
                    "followup_dm",
                    "inmail",
                    "post",
                    "carousel_slide",
                    "comment",
                    "candidate_email",
                    "bd_email",
                    "mpc_email",
                    "sms",
                ],
                "description": "Target LinkedIn or outreach channel ruleset.",
            },
        },
        "required": ["text", "channel"],
        "additionalProperties": False,
    },
}

CHECK_BOOLEAN = {
    "name": "linkedin_studio_check_boolean",
    "description": (
        "Offline Boolean and Google X-ray search string validator: checks balanced quotes/parens, "
        "platform syntax (LinkedIn no-wildcard/500-char limit vs X-ray 32-word/-exclude rules), "
        "OR-group bloat (>8 terms), bare generic title traps, and protected-trait proxy terms."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "minLength": 1,
                "description": "Boolean or X-ray search string to validate.",
            },
            "platform": {
                "type": "string",
                "enum": ["linkedin", "xray", "ats", "job_board"],
                "default": "linkedin",
                "description": "Target search platform syntax rules.",
            },
        },
        "required": ["query"],
        "additionalProperties": False,
    },
}

PROFILE_STATUS = {
    "name": "linkedin_studio_profile_status",
    "description": (
        "Read-only health check for LinkedIn Studio: checks voice.md and company.md readiness "
        "(unfilled [FILL:] counts), validates bundled slop.json and hooks.json, and verifies "
        "no working drafts or candidate files were stored inside the plugin folder."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "profiles_dir": {
                "type": "string",
                "description": "Optional override path to a local profiles directory.",
            }
        },
        "additionalProperties": False,
    },
}
