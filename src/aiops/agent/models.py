"""Pydantic models for incident reports and agent execution traces."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class EvidenceItem(BaseModel):
    """A single piece of factual evidence collected during an investigation."""

    source: str = Field(min_length=1, max_length=64)
    query: str = Field(min_length=1, max_length=1000)
    snippet: str = Field(min_length=1, max_length=2000)


class IncidentReport(BaseModel):
    """Structured final output produced by the investigation agent."""

    summary: str = Field(min_length=1, max_length=1000)
    evidence: list[EvidenceItem] = Field(default_factory=list)
    suspected_cause: str = Field(min_length=1, max_length=1000)
    proposed_actions: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)


class AgentStep(BaseModel):
    """One recorded step in an agent run, used for streaming and tracing."""

    step: int = Field(ge=1)
    kind: Literal["llm", "tool", "repair", "final", "step_limit"]
    summary: str
    tool_name: str | None = None
    prompt_tokens: int = 0
    completion_tokens: int = 0


class AgentRunResult(BaseModel):
    """Complete result returned by ``run_investigation``."""

    report: IncidentReport
    steps: list[AgentStep] = Field(default_factory=list)
    steps_used: int = Field(ge=0)
    total_tokens: int = Field(ge=0)
    status: Literal["completed", "step_limit"] = "completed"
