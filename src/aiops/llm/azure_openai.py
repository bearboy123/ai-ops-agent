"""Azure OpenAI chat completions adapter over REST with retry."""

from __future__ import annotations

import asyncio
import json
from typing import Any

import httpx

from aiops.http_retry import DEFAULT_TIMEOUT_SECONDS, Sleep, send_with_retry
from aiops.llm.base import LLMResponse, Message, ToolCall


def _serialize_message(message: Message) -> dict[str, Any]:
    payload: dict[str, Any] = {"role": message.role, "content": message.content}
    if message.tool_calls:
        payload["tool_calls"] = [
            {
                "id": call.id,
                "type": "function",
                "function": {
                    "name": call.name,
                    "arguments": json.dumps(call.arguments),
                },
            }
            for call in message.tool_calls
        ]
    if message.tool_call_id is not None:
        payload["tool_call_id"] = message.tool_call_id
    if message.name is not None:
        payload["name"] = message.name
    return payload


def _parse_tool_calls(raw_calls: list[dict[str, Any]] | None) -> list[ToolCall]:
    parsed: list[ToolCall] = []
    for raw in raw_calls or []:
        fn = raw.get("function") or {}
        raw_args = fn.get("arguments") or "{}"
        if isinstance(raw_args, str):
            arguments = json.loads(raw_args) if raw_args.strip() else {}
        else:
            arguments = dict(raw_args)
        parsed.append(
            ToolCall(
                id=str(raw.get("id", "")),
                name=str(fn.get("name", "")),
                arguments=arguments,
            )
        )
    return parsed


class AzureOpenAILLM:
    """Implements ``LLM`` using Azure OpenAI chat completions REST API."""

    def __init__(
        self,
        endpoint: str,
        api_key: str,
        deployment: str,
        api_version: str = "2024-06-01",
        max_tokens: int = 800,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        sleep: Sleep = asyncio.sleep,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._url = f"{endpoint.rstrip('/')}/openai/deployments/{deployment}/chat/completions"
        self._params = {"api-version": api_version}
        self._headers = {"api-key": api_key}
        self._max_tokens = max_tokens
        self._timeout = timeout
        self._sleep = sleep
        self._client = client

    async def chat(
        self,
        messages: list[Message],
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:
        body: dict[str, Any] = {
            "messages": [_serialize_message(m) for m in messages],
            "max_tokens": self._max_tokens,
        }
        if tools:
            body["tools"] = tools

        if self._client is not None:
            response = await send_with_retry(
                lambda: self._client.post(
                    self._url, params=self._params, headers=self._headers, json=body
                ),
                self._sleep,
            )
        else:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await send_with_retry(
                    lambda: client.post(
                        self._url, params=self._params, headers=self._headers, json=body
                    ),
                    self._sleep,
                )

        response.raise_for_status()
        data = response.json()
        choice = data["choices"][0]["message"]
        usage = data.get("usage") or {}
        return LLMResponse(
            content=choice.get("content") or "",
            tool_calls=_parse_tool_calls(choice.get("tool_calls")),
            prompt_tokens=int(usage.get("prompt_tokens", 0)),
            completion_tokens=int(usage.get("completion_tokens", 0)),
        )
