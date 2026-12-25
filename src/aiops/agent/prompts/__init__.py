"""Versioned system prompt loader for the AI Ops agent."""

from __future__ import annotations

from importlib import resources

DEFAULT_PROMPT_VERSION = "v1"
SUPPORTED_PROMPT_VERSIONS = frozenset({"v1"})


def load_report_schema() -> str:
    """Return the incident report JSON schema prompt fragment."""
    return (
        resources.files(__package__)
        .joinpath("report_schema.md")
        .read_text(encoding="utf-8")
        .strip()
    )


def load_system_prompt(version: str = DEFAULT_PROMPT_VERSION) -> str:
    """Render the system prompt for ``version`` with the report schema embedded."""
    if version not in SUPPORTED_PROMPT_VERSIONS:
        raise ValueError(f"Unsupported prompt version: {version!r}")
    template = (
        resources.files(__package__)
        .joinpath(f"system_{version}.md")
        .read_text(encoding="utf-8")
        .strip()
    )
    return template.replace("{report_schema}", load_report_schema())
