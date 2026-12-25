"""Lightweight OpenTelemetry span helpers for agent steps and tool calls."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from opentelemetry import trace
from opentelemetry.trace import Span, Tracer

DEFAULT_TRACER_NAME = "aiops.agent"


def get_tracer(name: str = DEFAULT_TRACER_NAME) -> Tracer:
    """Return an OpenTelemetry tracer for the AI Ops agent."""
    return trace.get_tracer(name)


@contextmanager
def trace_agent_step(
    step: int,
    kind: str,
    *,
    tool_name: str | None = None,
    llm_tokens: int | None = None,
    tracer: Tracer | None = None,
) -> Iterator[Span]:
    """Open a span for a single agent step with optional tool and token attributes."""
    active_tracer = tracer or get_tracer()
    attributes: dict[str, Any] = {
        "agent.step": step,
        "agent.step.kind": kind,
    }
    if tool_name is not None:
        attributes["tool.name"] = tool_name
    if llm_tokens is not None:
        attributes["llm.tokens"] = llm_tokens

    with active_tracer.start_as_current_span(f"agent.step.{kind}", attributes=attributes) as span:
        yield span


@contextmanager
def trace_tool_call(
    tool_name: str,
    *,
    tracer: Tracer | None = None,
) -> Iterator[Span]:
    """Open a span around a single tool invocation."""
    active_tracer = tracer or get_tracer()
    with active_tracer.start_as_current_span(
        f"tool.{tool_name}",
        attributes={"tool.name": tool_name},
    ) as span:
        yield span
