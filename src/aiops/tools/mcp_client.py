"""MCP client wrapper for connecting the read-only Kubernetes MCP server."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from mcp.client import Client
from mcp.types import TextContent

K8S_TOOL_PREFIX = "k8s_"
DEFAULT_K8S_ALLOWLIST = frozenset({"list_pods", "pod_events", "rollout_status"})

ToolHandler = Callable[[dict[str, Any]], Awaitable[Any]]
ClientFactory = Callable[[str], Client]


@dataclass(frozen=True)
class RegisteredTool:
    """A tool registered for agent execution."""

    name: str
    description: str
    parameters: dict[str, Any]
    handler: ToolHandler

    def to_llm_spec(self) -> dict[str, Any]:
        """Serialize as an OpenAI-compatible function tool specification."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


def _extract_result(result: Any) -> Any:
    """Extract structured content or text blocks from an MCP CallToolResult."""
    if getattr(result, "is_error", False):
        message = _extract_text(result) or "Remote MCP tool returned an error"
        raise RuntimeError(message)
    structured = getattr(result, "structured_content", None)
    if structured is not None:
        return structured
    return _extract_text(result)


def _extract_text(result: Any) -> str:
    content = getattr(result, "content", None) or []
    parts: list[str] = []
    for block in content:
        if isinstance(block, TextContent) or (
            hasattr(block, "text") and isinstance(block.text, str)
        ):
            parts.append(block.text)
    return "\n".join(parts)


def _make_remote_handler(
    url: str,
    remote_name: str,
    client_factory: ClientFactory,
) -> ToolHandler:
    async def _handler(arguments: dict[str, Any]) -> Any:
        async with client_factory(url) as client:
            result = await client.call_tool(remote_name, arguments)
        return _extract_result(result)

    return _handler


async def load_k8s_mcp_tools(
    k8s_mcp_url: str,
    *,
    client_factory: ClientFactory | None = None,
    allowlist: frozenset[str] = DEFAULT_K8S_ALLOWLIST,
) -> dict[str, RegisteredTool]:
    """List remote read-only k8s MCP tools and register them prefixed with ``k8s_``.

    When ``k8s_mcp_url`` is empty or whitespace, no connection is made and an
    empty dict is returned.
    """
    url = k8s_mcp_url.strip()
    if not url:
        return {}

    factory = client_factory or (lambda target_url: Client(target_url))
    registered: dict[str, RegisteredTool] = {}

    async with factory(url) as client:
        listed = await client.list_tools()

    for tool in listed.tools:
        if tool.name not in allowlist:
            continue
        prefixed_name = f"{K8S_TOOL_PREFIX}{tool.name}"
        registered[prefixed_name] = RegisteredTool(
            name=prefixed_name,
            description=tool.description or f"Kubernetes MCP tool: {tool.name}",
            parameters=dict(tool.input_schema or {"type": "object", "properties": {}}),
            handler=_make_remote_handler(url, tool.name, factory),
        )

    return registered
