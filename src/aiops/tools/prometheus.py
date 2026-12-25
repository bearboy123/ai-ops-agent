"""Prometheus HTTP API query helpers."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import httpx


async def query(
    client: httpx.AsyncClient,
    base_url: str,
    promql: str,
) -> list[dict[str, Any]]:
    """Run an instant PromQL query and return compact metric/value dicts."""
    url = f"{base_url.rstrip('/')}/api/v1/query"
    response = await client.get(url, params={"query": promql})
    response.raise_for_status()
    payload = response.json()
    results = payload.get("data", {}).get("result", [])
    compact: list[dict[str, Any]] = []
    for item in results:
        value_pair = item.get("value", [None, None])
        compact.append(
            {
                "metric": item.get("metric", {}),
                "value": value_pair[1] if len(value_pair) > 1 else None,
            }
        )
    return compact


async def query_range(
    client: httpx.AsyncClient,
    base_url: str,
    promql: str,
    minutes: int = 30,
    step: str = "60s",
) -> list[dict[str, Any]]:
    """Run a range PromQL query over the last `minutes` and return compact series dicts."""
    now = datetime.now(UTC)
    start = now - timedelta(minutes=minutes)
    url = f"{base_url.rstrip('/')}/api/v1/query_range"
    response = await client.get(
        url,
        params={
            "query": promql,
            "start": start.isoformat(),
            "end": now.isoformat(),
            "step": step,
        },
    )
    response.raise_for_status()
    payload = response.json()
    results = payload.get("data", {}).get("result", [])
    compact: list[dict[str, Any]] = []
    for item in results:
        values = item.get("values", [])
        compact.append(
            {
                "metric": item.get("metric", {}),
                "values": [[ts, val] for ts, val in values],
            }
        )
    return compact
