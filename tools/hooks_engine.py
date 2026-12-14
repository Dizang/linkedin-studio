"""21 LinkedIn hook formula catalog lookup engine."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .common import HOOKS_JSON, ConfigGetter, ToolError, error, ok


def load_hooks(path: Path | str = HOOKS_JSON) -> list[dict[str, Any]]:
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    return list(data.get("hooks", data) if isinstance(data, dict) else data)


def list_hooks(
    *,
    query: str = "",
    ids: list[int] | None = None,
    path: Path | str = HOOKS_JSON,
) -> list[dict[str, Any]]:
    hooks = load_hooks(path)
    if ids:
        id_set = set(ids)
        hooks = [h for h in hooks if h.get("id") in id_set]
    q = (query or "").strip().lower()
    if q:
        tokens = [t for t in q.split() if t]
        matched = []
        for h in hooks:
            hay = " ".join(
                str(h.get(k, "")) for k in ("name", "pattern", "example", "best_for", "use_when", "trap", "goes_wrong")
            ).lower()
            if all(t in hay for t in tokens):
                matched.append(h)
        hooks = matched
    return hooks


def hooks_tool(args: dict[str, Any], *, config_getter: ConfigGetter | None = None, **kwargs: Any) -> str:
    del config_getter, kwargs
    try:
        args = args or {}
        query = args.get("query", "")
        ids = args.get("ids")
        if ids is not None and not isinstance(ids, list):
            raise ToolError("invalid_args", "'ids' must be an array of integers (1-21).")
        items = list_hooks(query=str(query or ""), ids=ids)
        return ok({"count": len(items), "hooks": items})
    except ToolError as exc:
        return error(exc.code, exc.message, exc.details)
    except Exception as exc:  # noqa: BLE001
        return error("hooks_failed", f"Hook lookup failed: {exc}")
