import httpx
import pytest
import respx

from aiops.tools.loki import MAX_LOG_LINE_CHARS, query_logs


@respx.mock
async def test_query_logs_truncates_and_formats() -> None:
    long_line = "x" * 500
    respx.get("http://loki:3100/loki/api/v1/query_range").mock(
        return_value=httpx.Response(
            200,
            json={
                "status": "success",
                "data": {
                    "result": [
                        {"stream": {"app": "api"}, "values": [["1700000000000", long_line]]}
                    ]
                },
            },
        )
    )
    async with httpx.AsyncClient() as client:
        rows = await query_logs(client, "http://loki:3100", '{app="api"}', minutes=10, limit=5)
    assert len(rows) == 1
    assert rows[0]["ts"] == "1700000000000"
    assert len(rows[0]["line"]) == MAX_LOG_LINE_CHARS


@respx.mock
async def test_query_logs_http_error_raises() -> None:
    respx.get("http://loki:3100/loki/api/v1/query_range").mock(
        return_value=httpx.Response(503, text="unavailable")
    )
    async with httpx.AsyncClient() as client:
        with pytest.raises(httpx.HTTPStatusError):
            await query_logs(client, "http://loki:3100", '{app="api"}')
