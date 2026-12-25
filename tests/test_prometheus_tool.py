import httpx
import pytest
import respx

from aiops.tools.prometheus import query, query_range


@respx.mock
async def test_query_returns_compact_results() -> None:
    respx.get("http://prometheus:9090/api/v1/query").mock(
        return_value=httpx.Response(
            200,
            json={
                "status": "success",
                "data": {
                    "resultType": "vector",
                    "result": [
                        {"metric": {"job": "api"}, "value": [1700000000, "1"]},
                    ],
                },
            },
        )
    )
    async with httpx.AsyncClient() as client:
        rows = await query(client, "http://prometheus:9090", "up")
    assert rows == [{"metric": {"job": "api"}, "value": "1"}]


@respx.mock
async def test_query_empty_result() -> None:
    respx.get("http://prometheus:9090/api/v1/query").mock(
        return_value=httpx.Response(200, json={"status": "success", "data": {"result": []}})
    )
    async with httpx.AsyncClient() as client:
        rows = await query(client, "http://prometheus:9090", "missing_metric")
    assert rows == []


@respx.mock
async def test_query_http_error_raises() -> None:
    respx.get("http://prometheus:9090/api/v1/query").mock(
        return_value=httpx.Response(500, json={"error": "boom"})
    )
    async with httpx.AsyncClient() as client:
        with pytest.raises(httpx.HTTPStatusError):
            await query(client, "http://prometheus:9090", "up")


@respx.mock
async def test_query_range_returns_series() -> None:
    respx.get("http://prometheus:9090/api/v1/query_range").mock(
        return_value=httpx.Response(
            200,
            json={
                "status": "success",
                "data": {
                    "resultType": "matrix",
                    "result": [
                        {
                            "metric": {"service": "web"},
                            "values": [[1700000000, "0.2"], [1700000060, "0.5"]],
                        }
                    ],
                },
            },
        )
    )
    async with httpx.AsyncClient() as client:
        rows = await query_range(client, "http://prometheus:9090", "rate(err[5m])", minutes=15)
    assert rows == [
        {"metric": {"service": "web"}, "values": [[1700000000, "0.2"], [1700000060, "0.5"]]}
    ]
