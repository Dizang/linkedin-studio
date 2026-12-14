"""Shared helpers, path constants, and host-config plumbing for LinkedIn Studio."""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path
from typing import Any, Callable

ConfigGetter = Callable[..., Any]
_LOCK = threading.Lock()
_HOST_CONFIG_GETTER: ConfigGetter | None = None

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = PLUGIN_ROOT / "skills" / "linkedin-studio"
SCRIPTS_DIR = SKILL_DIR / "scripts"
DEFAULT_PROFILES_DIR = SKILL_DIR / "profiles"
SLOP_JSON = SCRIPTS_DIR / "slop.json"
HOOKS_JSON = SCRIPTS_DIR / "hooks.json"


class ToolError(Exception):
    """Structured validation or configuration error."""

    def __init__(self, code: str, message: str, *, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}


def configure_host_config_getter(getter: ConfigGetter | None) -> None:
    """Bind or clear the host plugin config reader supplied by PluginContext."""
    global _HOST_CONFIG_GETTER
    with _LOCK:
        _HOST_CONFIG_GETTER = getter


def get_setting(key: str, default: Any = None, *, getter: ConfigGetter | None = None) -> Any:
    active = getter
    if active is None:
        with _LOCK:
            active = _HOST_CONFIG_GETTER
    if active is not None:
        try:
            value = active(key, default)
            if value is not None:
                return value
        except Exception:  # noqa: BLE001 - host config is untrusted
            return default
    return default


def resolve_profiles_dir(override: str = "", *, getter: ConfigGetter | None = None) -> Path:
    raw = (override or str(get_setting("profiles_dir", "", getter=getter) or "")).strip()
    if raw:
        candidate = Path(os.path.expandvars(raw)).expanduser()
        return candidate
    return DEFAULT_PROFILES_DIR


def ok(payload: dict[str, Any]) -> str:
    return json.dumps({"ok": True, **payload}, ensure_ascii=False)


def error(code: str, message: str, details: dict[str, Any] | None = None) -> str:
    return json.dumps(
        {"ok": False, "error": {"code": code, "message": message, "details": details or {}}},
        ensure_ascii=False,
    )
