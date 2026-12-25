"""Deterministic scripted LLM for offline development and tests."""

from __future__ import annotations

from typing import Any

from aiops.llm.base import LLMResponse, Message


class FakeLLM:
    """Returns scripted responses in order and raises when exhausted."""

    def __init__(self, script: list[LLMResponse]) -> None:
        self._script = list(script)
        self._index = 0
        self.calls: list[tuple[list[Message], list[dict[str, Any]] | None]] = []

    async def chat(
        self,
        messages: list[Message],
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:
        self.calls.append((list(messages), list(tools) if tools is not None else None))
        if self._index >= len(self._script):
            raise RuntimeError("FakeLLM script exhausted")
        response = self._script[self._index]
        self._index += 1
        return response
