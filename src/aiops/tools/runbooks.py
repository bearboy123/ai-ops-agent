"""Runbook search client calling project 07's POST /api/search endpoint."""

from __future__ import annotations

import logging

import httpx

logger = logging.getLogger(__name__)

MAX_RUNBOOK_CHARS = 600


async def search_runbooks(
    client: httpx.AsyncClient,
    base_url: str,
    query: str,
    top_k: int = 3,
) -> list[dict[str, str]]:
    """Search runbooks via AI Knowledge Copilot; return [] with a warning if unreachable."""
    url = f"{base_url.rstrip('/')}/api/search"
    try:
        response = await client.post(url, json={"query": query, "top_k": top_k})
        response.raise_for_status()
        payload = response.json()
    except httpx.HTTPError as exc:
        logger.warning("Runbook search unavailable at %s: %s", url, exc)
        return []
    hits = payload if isinstance(payload, list) else payload.get("results", [])
    return [
        {
            "title": str(hit.get("title", "")),
            "path": str(hit.get("path", "")),
            "text": str(hit.get("text", ""))[:MAX_RUNBOOK_CHARS],
        }
        for hit in hits
    ]
