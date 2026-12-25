"""Core bounded tool-calling agent loop."""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping

from pydantic import ValidationError

from aiops.agent.models import AgentRunResult, AgentStep, IncidentReport
from aiops.agent.prompts import load_system_prompt
from aiops.agent.safety import SafetyViolationError, validate_tool_call, wrap_untrusted
from aiops.llm.base import LLM, Message
from aiops.tools.mcp_client import RegisteredTool

_CODE_FENCE_RE = re.compile(r"^```(?:json)?\s*(.*?)\s*```$", re.DOTALL | re.IGNORECASE)
StepCallback = Callable[[AgentStep], None]


def _extract_json(text: str) -> str:
    stripped = text.strip()
    match = _CODE_FENCE_RE.match(stripped)
    if match:
        return match.group(1).strip()
    return stripped


def _parse_report(text: str) -> IncidentReport:
    raw = json.loads(_extract_json(text))
    return IncidentReport.model_validate(raw)


def _record_step(
    steps: list[AgentStep],
    step: AgentStep,
    on_step: StepCallback | None,
) -> None:
    steps.append(step)
    if on_step is not None:
        on_step(step)


async def run_investigation(
    alert: str,
    llm: LLM,
    tools: Mapping[str, RegisteredTool] | None = None,
    *,
    max_steps: int = 6,
    system_prompt: str | None = None,
    on_step: StepCallback | None = None,
) -> AgentRunResult:
    """Investigate ``alert`` using ``llm`` and an allow-listed ``tools`` registry.

    Invariants:
    - System instructions live exclusively in the ``system`` role message.
    - All tool outputs are returned in ``role="tool"`` messages wrapped in
      ``<untrusted>...</untrusted>`` delimiters with closing tags neutralized.
    - Only tools present in ``tools`` and passing ``validate_tool_call`` execute.
    - Autonomous write tools (e.g. ``create_ticket``) are always blocked.
    - The loop runs at most ``max_steps`` LLM iterations; malformed final JSON
      triggers exactly one repair attempt before raising ``ValueError``.
    """
    registry = dict(tools or {})
    tool_specs = [tool.to_llm_spec() for tool in registry.values()] or None
    prompt = system_prompt if system_prompt is not None else load_system_prompt()

    messages: list[Message] = [
        Message(role="system", content=prompt),
        Message(role="user", content=f"Investigate this alert:\n{alert}"),
    ]
    steps: list[AgentStep] = []
    total_tokens = 0

    for step_num in range(1, max_steps + 1):
        response = await llm.chat(messages, tools=tool_specs)
        total_tokens += response.prompt_tokens + response.completion_tokens

        if response.tool_calls:
            messages.append(
                Message(
                    role="assistant",
                    content=response.content,
                    tool_calls=list(response.tool_calls),
                )
            )
            _record_step(
                steps,
                AgentStep(
                    step=step_num,
                    kind="llm",
                    summary=f"Requested {len(response.tool_calls)} tool call(s)",
                    prompt_tokens=response.prompt_tokens,
                    completion_tokens=response.completion_tokens,
                ),
                on_step,
            )

            for call in response.tool_calls:
                try:
                    validated_args = validate_tool_call(call.name, call.arguments, registry.keys())
                    tool_result = await registry[call.name].handler(validated_args)
                    payload = wrap_untrusted(tool_result)
                    summary = f"Executed {call.name}"
                except SafetyViolationError as exc:
                    payload = wrap_untrusted({"error": str(exc)})
                    summary = f"Blocked {call.name}: {exc}"
                except Exception as exc:  # noqa: BLE001 - surface tool failure safely to model
                    payload = wrap_untrusted({"error": f"Tool {call.name} failed: {exc}"})
                    summary = f"Tool error in {call.name}: {exc}"

                messages.append(
                    Message(
                        role="tool",
                        name=call.name,
                        tool_call_id=call.id,
                        content=payload,
                    )
                )
                _record_step(
                    steps,
                    AgentStep(step=step_num, kind="tool", tool_name=call.name, summary=summary),
                    on_step,
                )
            continue

        # No tool calls: parse final answer as IncidentReport (one repair retry on bad JSON).
        try:
            report = _parse_report(response.content)
        except (json.JSONDecodeError, ValidationError) as parse_err:
            messages.append(Message(role="assistant", content=response.content))
            messages.append(
                Message(
                    role="user",
                    content=(
                        "Your previous response was not valid IncidentReport JSON "
                        f"({parse_err}). Respond with ONLY a valid JSON object matching the schema."
                    ),
                )
            )
            _record_step(
                steps,
                AgentStep(
                    step=step_num,
                    kind="repair",
                    summary="Invalid JSON report; requested one format repair",
                    prompt_tokens=response.prompt_tokens,
                    completion_tokens=response.completion_tokens,
                ),
                on_step,
            )
            repair_resp = await llm.chat(messages, tools=None)
            total_tokens += repair_resp.prompt_tokens + repair_resp.completion_tokens
            try:
                report = _parse_report(repair_resp.content)
            except (json.JSONDecodeError, ValidationError) as second_err:
                raise ValueError(
                    f"Agent failed to produce valid IncidentReport JSON after repair: {second_err}"
                ) from second_err
            _record_step(
                steps,
                AgentStep(
                    step=step_num,
                    kind="final",
                    summary="Produced incident report after JSON repair",
                    prompt_tokens=repair_resp.prompt_tokens,
                    completion_tokens=repair_resp.completion_tokens,
                ),
                on_step,
            )
            return AgentRunResult(
                report=report,
                steps=steps,
                steps_used=step_num,
                total_tokens=total_tokens,
                status="completed",
            )

        _record_step(
            steps,
            AgentStep(
                step=step_num,
                kind="final",
                summary="Produced incident report",
                prompt_tokens=response.prompt_tokens,
                completion_tokens=response.completion_tokens,
            ),
            on_step,
        )
        return AgentRunResult(
            report=report,
            steps=steps,
            steps_used=step_num,
            total_tokens=total_tokens,
            status="completed",
        )

    fallback = IncidentReport(
        summary=f"Investigation stopped after reaching max steps ({max_steps}).",
        evidence=[],
        suspected_cause="Inconclusive: agent reached the maximum step limit before answering.",
        proposed_actions=["Review collected tool outputs manually and narrow the alert scope."],
        confidence=0.0,
    )
    _record_step(
        steps,
        AgentStep(step=max_steps, kind="step_limit", summary=f"Stopped at max_steps={max_steps}"),
        on_step,
    )
    return AgentRunResult(
        report=fallback,
        steps=steps,
        steps_used=max_steps,
        total_tokens=total_tokens,
        status="step_limit",
    )
