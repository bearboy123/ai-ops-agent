"""MCP server exposing observability, runbook, and gated ticket tools."""

from __future__ import annotations

from typing import Any

import httpx
from mcp.server.mcpserver import MCPServer

from aiops.config import Settings
from aiops.tools.loki import query_logs
from aiops.tools.prometheus import query as prom_query_fn
from aiops.tools.prometheus import query_range as prom_query_range_fn
from aiops.tools.runbooks import search_runbooks as search_runbooks_fn
from aiops.tools.tickets import SqliteTicketStore, TicketSeverity, create_ticket


def build_server(
    settings: Settings | None = None,
    *,
    client: httpx.AsyncClient | None = None,
    ticket_db_path: str = "tickets.db",
) -> MCPServer:
    """Build the aiops-ops MCP server configured from `settings`."""
    cfg = settings or Settings()
    mcp = MCPServer("aiops-ops")
    shared_client = client

    async def _with_client(fn: Any) -> Any:
        if shared_client is not None:
            return await fn(shared_client)
        async with httpx.AsyncClient(timeout=15.0) as tmp:
            return await fn(tmp)

    @mcp.tool()
    async def prom_query(promql: str) -> list[dict[str, Any]]:
        """Run an instant PromQL query against Prometheus."""
        return await _with_client(lambda c: prom_query_fn(c, cfg.prometheus_url, promql))

    @mcp.tool()
    async def prom_query_range(
        promql: str,
        minutes: int = 30,
        step: str = "60s",
    ) -> list[dict[str, Any]]:
        """Run a range PromQL query over the last `minutes`."""
        return await _with_client(
            lambda c: prom_query_range_fn(c, cfg.prometheus_url, promql, minutes=minutes, step=step)
        )

    @mcp.tool()
    async def loki_query(logql: str, minutes: int = 15) -> list[dict[str, str]]:
        """Query Loki logs over the last `minutes` (lines truncated to 300 chars)."""
        return await _with_client(lambda c: query_logs(c, cfg.loki_url, logql, minutes=minutes))

    @mcp.tool()
    async def search_runbooks(query: str, top_k: int = 3) -> list[dict[str, str]]:
        """Search operational runbooks via AI Knowledge Copilot."""
        return await _with_client(
            lambda c: search_runbooks_fn(c, cfg.copilot_url, query, top_k=top_k)
        )

    if cfg.allow_write_tools:

        def create_ticket_tool(title: str, body: str, severity: str = "SEV3") -> dict[str, Any]:
            """Create an incident ticket (enabled only when ALLOW_WRITE_TOOLS=true)."""
            store = SqliteTicketStore(ticket_db_path)
            try:
                return create_ticket(store, title=title, body=body, severity=TicketSeverity(severity))
            finally:
                store.close()

        mcp.tool(name="create_ticket")(create_ticket_tool)

    return mcp


mcp = build_server()

if __name__ == "__main__":
    mcp.run()
