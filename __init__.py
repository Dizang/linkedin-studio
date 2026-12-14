"""Native Hermes Agent plugin entry point for LinkedIn Studio.

Registers six offline, zero-dependency Python tools plus two bundled skills:
- `linkedin-studio`: 10-verb recruiter, sourcing, agency BD, profile, and content router
- `linkedin-studio-setup`: guided voice & company profile setup and health check

All processing is strictly local. No tool ever sends messages, publishes posts,
scrapes pages, logs into accounts, or uploads text.
"""

from __future__ import annotations

from functools import partial
from pathlib import Path

from . import schemas, tools

_SKILL_NAME = "linkedin-studio"
_SKILL_DESCRIPTION = "Recruiter LinkedIn studio: roles, sourcing, DMs, BD, posts"
_SETUP_SKILL_NAME = "linkedin-studio-setup"
_SETUP_SKILL_DESCRIPTION = (
    "Guided LinkedIn Studio setup: checks profile status, builds voice.md from 3 real samples, "
    "and configures company.md safely."
)

_TOOL_REGISTRY = (
    ("linkedin_studio_humanize", schemas.HUMANIZE, tools.humanize_tool),
    ("linkedin_studio_detect", schemas.DETECT, tools.detect_tool),
    ("linkedin_studio_hooks", schemas.HOOKS, tools.hooks_tool),
    ("linkedin_studio_check_copy", schemas.CHECK_COPY, tools.check_copy_tool),
    ("linkedin_studio_check_boolean", schemas.CHECK_BOOLEAN, tools.check_boolean_tool),
    ("linkedin_studio_profile_status", schemas.PROFILE_STATUS, tools.profile_status_tool),
)


def register(ctx) -> None:
    """Register LinkedIn Studio offline tools, host config binding, and bundled skills."""
    get_config = getattr(ctx, "get_config", None)
    config_getter = get_config if callable(get_config) else None
    tools.configure_host_config_getter(config_getter)

    on_unload = getattr(ctx, "on_unload", None)
    if callable(on_unload):
        on_unload(lambda: tools.configure_host_config_getter(None))

    for name, schema, handler in _TOOL_REGISTRY:
        bound_handler = partial(handler, config_getter=config_getter) if config_getter is not None else handler
        ctx.register_tool(
            name=name,
            toolset="linkedin_studio",
            schema=schema,
            handler=bound_handler,
            description=schema["description"],
        )

    skills_dir = Path(__file__).resolve().parent / "skills"
    ctx.register_skill(_SKILL_NAME, skills_dir / _SKILL_NAME / "SKILL.md", description=_SKILL_DESCRIPTION)
    ctx.register_skill(
        _SETUP_SKILL_NAME, skills_dir / _SETUP_SKILL_NAME / "SKILL.md", description=_SETUP_SKILL_DESCRIPTION
    )
