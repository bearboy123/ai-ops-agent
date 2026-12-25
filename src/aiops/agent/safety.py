"""Safety guards for tool execution and untrusted data delimiting."""

from __future__ import annotations

import json
from collections.abc import Collection
from typing import Any

MAX_ARG_STR_LENGTH = 1000
MAX_ARG_COUNT = 16
MAX_TOOL_OUTPUT_CHARS = 8000

# Write tools are never permitted inside the autonomous agent loop.
FORBIDDEN_AUTONOMOUS_TOOLS = frozenset({"create_ticket", "delete_pod", "scale_deployment"})


class SafetyViolationError(ValueError):
    """Raised when a tool call violates allow-list or argument validation rules."""


def wrap_untrusted(payload: Any, *, max_chars: int = MAX_TOOL_OUTPUT_CHARS) -> str:
    """Serialize untrusted tool output inside ``<untrusted>`` delimiters.

    Any literal closing ``</untrusted>`` tag in the payload is neutralized so
    injected log or runbook text cannot break out of the data boundary.
    """
    text = payload if isinstance(payload, str) else json.dumps(payload, default=str)
    sanitized = text.replace("</untrusted", "<\\/untrusted").replace("</UNTRUSTED", "<\\/UNTRUSTED")
    if len(sanitized) > max_chars:
        sanitized = sanitized[:max_chars] + "... [truncated]"
    return f"<untrusted>\n{sanitized}\n</untrusted>"


def validate_tool_call(
    name: str,
    arguments: dict[str, Any],
    allowed_tools: Collection[str],
    *,
    max_str_length: int = MAX_ARG_STR_LENGTH,
    max_args: int = MAX_ARG_COUNT,
) -> dict[str, Any]:
    """Validate a model-requested tool call against allow-list and size caps."""
    if not isinstance(name, str) or not name.strip():
        raise SafetyViolationError("Tool name must be a non-empty string")
    if name in FORBIDDEN_AUTONOMOUS_TOOLS:
        raise SafetyViolationError(f"Tool {name!r} requires explicit human approval")
    if name not in allowed_tools:
        raise SafetyViolationError(f"Tool {name!r} is not in the allow-list")
    if not isinstance(arguments, dict):
        raise SafetyViolationError(f"Tool {name!r} arguments must be a JSON object")
    if len(arguments) > max_args:
        raise SafetyViolationError(f"Tool {name!r} received too many arguments ({len(arguments)})")

    validated: dict[str, Any] = {}
    for key, value in arguments.items():
        if not isinstance(key, str) or not key or len(key) > 64:
            raise SafetyViolationError(f"Invalid argument name: {key!r}")
        if isinstance(value, str) and len(value) > max_str_length:
            raise SafetyViolationError(
                f"Argument {key!r} exceeds max length of {max_str_length} characters"
            )
        if isinstance(value, (list, dict)) and len(json.dumps(value, default=str)) > max_str_length:
            raise SafetyViolationError(
                f"Argument {key!r} serialized size exceeds {max_str_length} characters"
            )
        validated[key] = value
    return validated
