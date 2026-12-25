from typing import Any

import pytest
from mcp.client import Client
from mcp.server.mcpserver import MCPServer

from aiops.tools.mcp_client import load_k8s_mcp_tools


def _build_stub_k8s_server() -> MCPServer:
    server = MCPServer("stub-k8s-mcp")

    @server.tool()
    async def list_pods(namespace: str) -> list[dict[str, Any]]:
        """List pods in a namespace."""
        return [{"name": "api-0", "phase": "Running", "restarts": 1, "namespace": namespace}]

    @server.tool()
    async def pod_events(namespace: str, pod: str, limit: int = 20) -> list[dict[str, str]]:
        """Return recent events for a pod."""
        return [{"reason": "BackOff", "message": f"{namespace}/{pod} limit={limit}"}]

    @server.tool()
    async def delete_pod(namespace: str, pod: str) -> str:
        """Mutating tool that must never be registered."""
        return f"deleted {namespace}/{pod}"

    return server


async def test_unset_url_registers_nothing() -> None:
    called = False

    def factory(url: str) -> Client:
        nonlocal called
        called = True
        raise AssertionError(f"Should not connect when URL is empty, got {url!r}")

    assert await load_k8s_mcp_tools("", client_factory=factory) == {}
    assert await load_k8s_mcp_tools("   ", client_factory=factory) == {}
    assert called is False


async def test_registers_prefixed_allowlisted_tools_and_calls_them() -> None:
    stub_server = _build_stub_k8s_server()
    tools = await load_k8s_mcp_tools(
        "http://stub-k8s-mcp:8090/mcp",
        client_factory=lambda _url: Client(stub_server),
    )

    assert set(tools.keys()) == {"k8s_list_pods", "k8s_pod_events"}
    assert "k8s_delete_pod" not in tools

    spec = tools["k8s_list_pods"].to_llm_spec()
    assert spec["type"] == "function"
    assert spec["function"]["name"] == "k8s_list_pods"
    assert "namespace" in spec["function"]["parameters"].get("properties", {})

    pods = await tools["k8s_list_pods"].handler({"namespace": "prod"})
    assert "api-0" in str(pods)
    assert "prod" in str(pods)


async def test_remote_error_raises_runtime_error() -> None:
    server = MCPServer("err-k8s-mcp")

    @server.tool()
    async def list_pods(namespace: str) -> str:
        raise ValueError(f"forbidden in {namespace}")

    tools = await load_k8s_mcp_tools(
        "http://err-k8s-mcp:8090/mcp",
        client_factory=lambda _url: Client(server),
    )

    with pytest.raises(RuntimeError, match="Error executing tool list_pods"):
        await tools["k8s_list_pods"].handler({"namespace": "secret-ns"})
