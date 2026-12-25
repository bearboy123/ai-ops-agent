import httpx
import respx

from aiops.config import Settings
from aiops.mcp_servers.ops_server import build_server


async def test_list_tools_default_readonly() -> None:
    server = build_server(Settings(allow_write_tools=False))
    tools = await server.list_tools()
    names = {t.name for t in tools}
    assert {"prom_query", "prom_query_range", "loki_query", "search_runbooks"} <= names
    assert "create_ticket" not in names

    by_name = {t.name: t for t in tools}
    assert "promql" in by_name["prom_query"].input_schema.get("properties", {})
    assert "logql" in by_name["loki_query"].input_schema.get("properties", {})
    assert "query" in by_name["search_runbooks"].input_schema.get("properties", {})


async def test_create_ticket_registered_only_when_allowed() -> None:
    server = build_server(Settings(allow_write_tools=True), ticket_db_path=":memory:")
    tools = await server.list_tools()
    names = {t.name for t in tools}
    assert "create_ticket" in names


@respx.mock
async def test_call_tool_prom_query() -> None:
    respx.get("http://prometheus:9090/api/v1/query").mock(
        return_value=httpx.Response(
            200,
            json={
                "status": "success",
                "data": {
                    "result": [{"metric": {"job": "api"}, "value": [1700000000, "1"]}],
                },
            },
        )
    )
    server = build_server(Settings(prometheus_url="http://prometheus:9090"))
    result = await server.call_tool("prom_query", {"promql": "up"})
    assert "api" in str(result)
