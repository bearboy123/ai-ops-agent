import httpx
import pytest
import respx

from aiops.llm.azure_openai import AzureOpenAILLM
from aiops.llm.base import Message, ToolCall

ENDPOINT = "https://example.openai.azure.com"
DEPLOYMENT = "gpt-4o"
API_VERSION = "2024-06-01"
CHAT_URL = f"{ENDPOINT}/openai/deployments/{DEPLOYMENT}/chat/completions"


@respx.mock
async def test_chat_returns_text_and_usage() -> None:
    route = respx.post(CHAT_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "choices": [{"message": {"role": "assistant", "content": '{"ok": true}'}}],
                "usage": {"prompt_tokens": 25, "completion_tokens": 12},
            },
        )
    )

    llm = AzureOpenAILLM(ENDPOINT, "test-key", DEPLOYMENT, API_VERSION)
    resp = await llm.chat([Message(role="user", content="Hello")])

    assert resp.content == '{"ok": true}'
    assert resp.tool_calls == []
    assert resp.prompt_tokens == 25
    assert resp.completion_tokens == 12
    assert route.calls[0].request.headers["api-key"] == "test-key"
    assert route.calls[0].request.url.params["api-version"] == API_VERSION


@respx.mock
async def test_chat_parses_and_serializes_tool_calls() -> None:
    route = respx.post(CHAT_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": None,
                            "tool_calls": [
                                {
                                    "id": "call_1",
                                    "type": "function",
                                    "function": {
                                        "name": "prom_query",
                                        "arguments": '{"promql": "up"}',
                                    },
                                }
                            ],
                        }
                    }
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5},
            },
        )
    )

    llm = AzureOpenAILLM(ENDPOINT, "test-key", DEPLOYMENT, API_VERSION)
    resp = await llm.chat(
        [
            Message(
                role="assistant",
                content="",
                tool_calls=[ToolCall(id="prev", name="loki_query", arguments={"logql": "{}"})],
            ),
            Message(role="tool", content="ok", tool_call_id="prev", name="loki_query"),
        ],
        tools=[{"type": "function", "function": {"name": "prom_query", "parameters": {}}}],
    )

    assert len(resp.tool_calls) == 1
    assert resp.tool_calls[0].name == "prom_query"
    assert resp.tool_calls[0].arguments == {"promql": "up"}
    assert b'"tool_call_id":"prev"' in route.calls[0].request.content


@respx.mock
async def test_chat_retries_on_429_and_5xx_with_backoff() -> None:
    sleeps: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        sleeps.append(seconds)

    route = respx.post(CHAT_URL).mock(
        side_effect=[
            httpx.Response(429, headers={"retry-after": "2"}),
            httpx.Response(503),
            httpx.Response(
                200,
                json={"choices": [{"message": {"content": "recovered"}}], "usage": {}},
            ),
        ]
    )

    llm = AzureOpenAILLM(ENDPOINT, "test-key", DEPLOYMENT, API_VERSION, sleep=fake_sleep)
    resp = await llm.chat([Message(role="user", content="Ping")])

    assert resp.content == "recovered"
    assert len(route.calls) == 3
    assert sleeps == [2.0, 2.0]


@respx.mock
async def test_chat_raises_after_exhausting_retries() -> None:
    sleeps: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        sleeps.append(seconds)

    route = respx.post(CHAT_URL).mock(return_value=httpx.Response(500))

    llm = AzureOpenAILLM(ENDPOINT, "test-key", DEPLOYMENT, API_VERSION, sleep=fake_sleep)
    with pytest.raises(httpx.HTTPStatusError):
        await llm.chat([Message(role="user", content="Ping")])

    assert len(route.calls) == 4
    assert sleeps == [1.0, 2.0, 4.0]
