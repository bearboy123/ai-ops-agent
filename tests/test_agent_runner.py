import json

from aiops.agent.runner import run_investigation
from aiops.llm.base import LLMResponse, ToolCall
from aiops.llm.fake import FakeLLM
from aiops.tools.mcp_client import RegisteredTool


def _prom_tool() -> RegisteredTool:
    async def handler(args: dict[str, object]) -> list[dict[str, object]]:
        return [{"metric": {"service": "checkout"}, "value": "0.24", "query": args["promql"]}]

    return RegisteredTool(
        name="prom_query",
        description="Run instant PromQL query",
        parameters={"type": "object", "properties": {"promql": {"type": "string"}}},
        handler=handler,
    )


async def test_agent_one_tool_call_then_answer() -> None:
    valid_report = {
        "summary": "Elevated 5xx error rate on checkout.",
        "evidence": [
            {
                "source": "prometheus",
                "query": 'rate(http_requests_total{status=~"5.."}[5m])',
                "snippet": "Value 0.24 on service=checkout",
            }
        ],
        "suspected_cause": "Bad deploy on checkout",
        "proposed_actions": ["Roll back checkout deployment"],
        "confidence": 0.82,
    }
    llm = FakeLLM(
        [
            LLMResponse(
                tool_calls=[
                    ToolCall(
                        id="call_1",
                        name="prom_query",
                        arguments={"promql": 'rate(http_requests_total{status=~"5.."}[5m])'},
                    )
                ],
                prompt_tokens=100,
                completion_tokens=20,
            ),
            LLMResponse(
                content=json.dumps(valid_report),
                prompt_tokens=150,
                completion_tokens=60,
            ),
        ]
    )

    recorded_steps: list[str] = []
    result = await run_investigation(
        "High 5xx on checkout",
        llm,
        {"prom_query": _prom_tool()},
        on_step=lambda step: recorded_steps.append(step.kind),
    )

    assert result.status == "completed"
    assert result.steps_used == 2
    assert result.total_tokens == 330
    assert result.report.suspected_cause == "Bad deploy on checkout"
    assert result.report.confidence == 0.82
    assert recorded_steps == ["llm", "tool", "final"]

    # Tool result must be sent in the tool role wrapped in <untrusted>, never system.
    second_messages = llm.calls[1][0]
    assert second_messages[0].role == "system"
    assert "<untrusted>" in second_messages[-1].content
    assert second_messages[-1].role == "tool"
    assert "0.24" in second_messages[-1].content


async def test_agent_stops_at_step_limit() -> None:
    infinite_tool_calls = [
        LLMResponse(
            tool_calls=[ToolCall(id=f"c{i}", name="prom_query", arguments={"promql": "up"})],
            prompt_tokens=10,
            completion_tokens=5,
        )
        for i in range(5)
    ]
    llm = FakeLLM(infinite_tool_calls)

    result = await run_investigation(
        "Stuck alert",
        llm,
        {"prom_query": _prom_tool()},
        max_steps=3,
    )

    assert result.status == "step_limit"
    assert result.steps_used == 3
    assert len(llm.calls) == 3
    assert result.report.confidence == 0.0
    assert "step limit" in result.report.suspected_cause.lower()


async def test_agent_repairs_bad_json_once() -> None:
    fixed_json = json.dumps(
        {
            "summary": "Recovered report after JSON repair.",
            "evidence": [],
            "suspected_cause": "no issue",
            "proposed_actions": ["No action needed."],
            "confidence": 0.9,
        }
    )
    llm = FakeLLM(
        [
            LLMResponse(content="Sorry, not JSON at all!", prompt_tokens=40, completion_tokens=10),
            LLMResponse(content=f"```json\n{fixed_json}\n```", prompt_tokens=50, completion_tokens=30),
        ]
    )

    result = await run_investigation("Transient alert", llm, {})

    assert result.status == "completed"
    assert result.steps_used == 1
    assert result.total_tokens == 130
    assert result.report.suspected_cause == "no issue"
    assert [s.kind for s in result.steps] == ["repair", "final"]


async def test_agent_surfaces_tool_exception_safely() -> None:
    async def broken_handler(_args: dict[str, object]) -> object:
        raise TimeoutError("prometheus timed out")

    broken_tool = RegisteredTool(
        name="prom_query",
        description="Broken PromQL tool",
        parameters={"type": "object", "properties": {"promql": {"type": "string"}}},
        handler=broken_handler,
    )
    llm = FakeLLM(
        [
            LLMResponse(tool_calls=[ToolCall(id="c1", name="prom_query", arguments={"promql": "up"})]),
            LLMResponse(
                content=json.dumps(
                    {
                        "summary": "Unable to fetch metrics.",
                        "evidence": [],
                        "suspected_cause": "Prometheus timeout prevented verification.",
                        "proposed_actions": ["Check Prometheus availability."],
                        "confidence": 0.1,
                    }
                )
            ),
        ]
    )

    result = await run_investigation("Alert", llm, {"prom_query": broken_tool})
    assert result.status == "completed"
    assert "prometheus timed out" in llm.calls[1][0][-1].content
    assert llm.calls[1][0][-1].content.startswith("<untrusted>\n")
