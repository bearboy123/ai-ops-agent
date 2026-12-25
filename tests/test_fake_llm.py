import pytest

from aiops.llm import LLM, FakeLLM, LLMResponse, Message, ToolCall


async def test_fake_llm_returns_responses_in_order() -> None:
    first = LLMResponse(
        content="Calling Prometheus",
        tool_calls=[ToolCall(id="call-1", name="prom_query", arguments={"promql": "up"})],
        prompt_tokens=12,
        completion_tokens=6,
    )
    second = LLMResponse(content="Investigation complete", prompt_tokens=20, completion_tokens=4)
    llm = FakeLLM([first, second])

    assert isinstance(llm, LLM)
    messages = [Message(role="user", content="Alert: high error rate")]
    tools = [{"name": "prom_query", "description": "Run a PromQL query"}]

    r1 = await llm.chat(messages, tools)
    r2 = await llm.chat(messages, tools)

    assert r1 == first
    assert r2 == second
    assert len(llm.calls) == 2
    assert llm.calls[0] == (messages, tools)


async def test_fake_llm_raises_when_exhausted() -> None:
    llm = FakeLLM([LLMResponse(content="only one")])

    await llm.chat([Message(role="user", content="hello")])

    with pytest.raises(RuntimeError, match="exhausted"):
        await llm.chat([Message(role="user", content="again")])
