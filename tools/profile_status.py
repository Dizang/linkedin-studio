"""Read-only health check for LinkedIn Studio profiles and bundled assets."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .common import (
    HOOKS_JSON,
    PLUGIN_ROOT,
    SLOP_JSON,
    ConfigGetter,
    ToolError,
    error,
    ok,
    resolve_profiles_dir,
)

FILL_RE = re.compile(r"\[FILL:[^\]]*\]", re.IGNORECASE)
STRAY_EXTS = {".pdf", ".docx", ".doc", ".csv", ".xlsx", ".txt"}


def _inspect_profile(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {"exists": False, "path": str(path), "unfilled_markers": None, "ready": False}
    text = path.read_text(encoding="utf-8", errors="replace")
    markers = FILL_RE.findall(text)
    return {
        "exists": True,
        "path": str(path),
        "unfilled_markers": len(markers),
        "ready": len(markers) == 0,
    }


def check_profile_status(profiles_dir: Path | None = None) -> dict[str, Any]:
    pdir = profiles_dir or resolve_profiles_dir()
    voice = _inspect_profile(pdir / "voice.md")
    company = _inspect_profile(pdir / "company.md")

    lex_ok = False
    lex_counts: dict[str, int] = {}
    try:
        lex = json.loads(SLOP_JSON.read_text(encoding="utf-8"))
        lex_counts = {
            "words": len(lex.get("words", [])),
            "phrases": len(lex.get("phrases", [])),
            "watch": len(lex.get("watch", [])),
            "structures": len(lex.get("structures", [])),
        }
        lex_ok = True
    except Exception:  # noqa: BLE001
        lex_ok = False

    hooks_ok = False
    hook_count = 0
    try:
        hk = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))
        hook_count = len(hk.get("hooks", hk) if isinstance(hk, dict) else hk)
        hooks_ok = hook_count == 21
    except Exception:  # noqa: BLE001
        hooks_ok = False

    # Confirm no candidate CVs / CSVs / draft .txt files were accidentally dropped inside the plugin folder
    stray_files: list[str] = []
    for p in PLUGIN_ROOT.rglob("*"):
        if not p.is_file():
            continue
        if any(part in (".git", "__pycache__", ".pytest_cache", "tests") for part in p.parts):
            continue
        if p.suffix.lower() in STRAY_EXTS:
            stray_files.append(str(p.relative_to(PLUGIN_ROOT)))

    ready_for_prose = bool(voice["ready"] and lex_ok and hooks_ok)
    next_steps: list[str] = []
    if not voice["ready"]:
        next_steps.append("Paste 3 real writing samples (PII stripped) and populate voice.md before drafting prose.")
    if not company["ready"]:
        next_steps.append("Fill company.md locally (keep confidential fee terms outside shared/public folders).")
    if stray_files:
        next_steps.append(f"Remove transient/data files from plugin folder: {', '.join(stray_files[:5])}")

    return {
        "profiles_dir": str(pdir),
        "voice": voice,
        "company": company,
        "assets": {
            "slop_json_ok": lex_ok,
            "slop_counts": lex_counts,
            "hooks_json_ok": hooks_ok,
            "hook_count": hook_count,
        },
        "stray_data_files_in_plugin": stray_files,
        "ready_for_prose": ready_for_prose,
        "next_steps": next_steps or ["Ready — voice.md, company.md, and offline assets are healthy."],
    }


def profile_status_tool(args: dict[str, Any], *, config_getter: ConfigGetter | None = None, **kwargs: Any) -> str:
    del kwargs
    try:
        override = str((args or {}).get("profiles_dir", "") or "")
        pdir = resolve_profiles_dir(override, getter=config_getter)
        return ok(check_profile_status(pdir))
    except ToolError as exc:
        return error(exc.code, exc.message, exc.details)
    except Exception as exc:  # noqa: BLE001
        return error("profile_status_failed", f"Profile status check failed: {exc}")
