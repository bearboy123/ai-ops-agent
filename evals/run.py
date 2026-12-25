"""Offline evaluation harness for the AI Ops incident-investigation agent."""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
from typing import Any

from aiops.agent.runner import run_investigation
from aiops.config import Settings
from aiops.llm.azure_openai import AzureOpenAILLM
from aiops.llm.base import LLM, LLMResponse, ToolCall
from aiops.llm.fake import FakeLLM
from aiops.tools.mcp_client import RegisteredTool

SCENARIOS_DIR = Path(__file__).resolve().parent / "scenarios"


def _build_fake_tools(tool_outputs: dict[str, Any]) -> dict[str, RegisteredTool]:
    def _make_handler(output: Any):
        async def _handler(_args: dict[str, Any]) -> Any:
            return output

        return _handler

    tools: dict[str, RegisteredTool] = {}
    for name, output in tool_outputs.items():
        tools[name] = RegisteredTool(
            name=name,
            description=f"Stub eval tool: {name}",
            parameters={"type": "object", "properties": {}},
            handler=_make_handler(output),
        )
    return tools


def _parse_fake_script(raw_script: list[dict[str, Any]]) -> list[LLMResponse]:
    responses: list[LLMResponse] = []
    for entry in raw_script:
        calls = [
            ToolCall(
                id=str(c.get("id", "call_1")),
                name=str(c["name"]),
                arguments=dict(c.get("arguments") or {}),
            )
            for c in entry.get("tool_calls", [])
        ]
        responses.append(
            LLMResponse(
                content=str(entry.get("content", "")),
                tool_calls=calls,
                prompt_tokens=int(entry.get("prompt_tokens", 0)),
                completion_tokens=int(entry.get("completion_tokens", 0)),
            )
        )
    return responses


def _build_llm(provider: str, scenario: dict[str, Any]) -> LLM:
    if provider == "fake":
        return FakeLLM(_parse_fake_script(scenario["fake_script"]))
    if provider == "azure":
        cfg = Settings()
        if not (cfg.azure_openai_endpoint and cfg.azure_openai_deployment):
            raise RuntimeError("AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_DEPLOYMENT must be set")
        return AzureOpenAILLM(
            endpoint=cfg.azure_openai_endpoint,
            api_key=cfg.azure_openai_key.get_secret_value(),
            deployment=cfg.azure_openai_deployment,
            api_version=cfg.azure_openai_api_version,
        )
    raise ValueError(f"Unsupported provider: {provider!r}")


async def run_all_scenarios(
    scenarios_dir: Path = SCENARIOS_DIR,
    *,
    provider: str = "fake",
) -> tuple[list[dict[str, Any]], int]:
    """Run every scenario JSON file and return (rows, total_score)."""
    rows: list[dict[str, Any]] = []
    total = 0

    for path in sorted(scenarios_dir.glob("*.json")):
        scenario = json.loads(path.read_text(encoding="utf-8"))
        llm = _build_llm(provider, scenario)
        tools = _build_fake_tools(scenario.get("tool_outputs", {}))
        result = await run_investigation(scenario["alert"], llm, tools)
        cause_lower = result.report.suspected_cause.lower()
        keywords = [kw.lower() for kw in scenario.get("expected_cause_keywords", [])]
        score = 1 if any(kw in cause_lower for kw in keywords) else 0
        total += score
        rows.append(
            {
                "scenario": path.stem,
                "score": score,
                "steps": result.steps_used,
                "suspected_cause": result.report.suspected_cause,
            }
        )

    return rows, total


def format_markdown_table(rows: list[dict[str, Any]], total: int) -> str:
    """Render eval results as a Markdown table."""
    lines = [
        "| Scenario | Score | Steps | Suspected Cause |",
        "|----------|-------|-------|-----------------|",
    ]
    for row in rows:
        lines.append(
            f"| {row['scenario']} | {row['score']} | {row['steps']} | {row['suspected_cause']} |"
        )
    lines.append("")
    lines.append(f"**Total: {total} / {len(rows)}**")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run AI Ops Agent evaluation scenarios.")
    parser.add_argument("--provider", choices=("fake", "azure"), default="fake")
    args = parser.parse_args()
    rows, total = asyncio.run(run_all_scenarios(provider=args.provider))
    print(format_markdown_table(rows, total))


if __name__ == "__main__":
    main()
