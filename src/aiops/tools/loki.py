"""Loki HTTP API log query helper."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import httpx

MAX_LOG_LINE_CHARS = 300


async def query_logs(
    client: httpx.AsyncClient,
    base_url: str,
    logql: str,
    minutes: int = 15,
    limit: int = 50,
) -> list[dict[str, str]]:
    """Query Loki logs over the last `minutes`, truncating each line to 300 chars."""
    now = datetime.now(UTC)
    start = now - timedelta(minutes=minutes)
    url = f"{base_url.rstrip('/')}/loki/api/v1/query_range"
    response = await client.get(
        url,
        params={
            "query": logql,
            "start": str(int(start.timestamp() * 1_000_000_000)),
            "end": str(int(now.timestamp() * 1_000_000_000)),
            "limit": limit,
        },
    )
    response.raise_for_status()
    payload = response.json()
    streams = payload.get("data", {}).get("result", [])
    rows: list[dict[str, str]] = []
    for stream in streams:
        for ts, line in stream.get("values", []):
            rows.append({"ts": str(ts), "line": str(line)[:MAX_LOG_LINE_CHARS]})
    return rows[:limit]
