import httpx
import respx

from aiops.tools.runbooks import MAX_RUNBOOK_CHARS, search_runbooks


@respx.mock
async def test_search_runbooks_returns_truncated_hits() -> None:
    respx.post("http://localhost:8081/api/search").mock(
        return_value=httpx.Response(
            200,
            json=[
                {
                    "title": "Booking Conflicts",
                    "path": "booking-conflicts.md",
                    "text": "a" * 900,
                }
            ],
        )
    )
    async with httpx.AsyncClient() as client:
        hits = await search_runbooks(client, "http://localhost:8081", "409 conflict", top_k=2)
    assert len(hits) == 1
    assert hits[0]["title"] == "Booking Conflicts"
    assert hits[0]["path"] == "booking-conflicts.md"
    assert len(hits[0]["text"]) == MAX_RUNBOOK_CHARS


@respx.mock
async def test_search_runbooks_returns_empty_on_timeout() -> None:
    respx.post("http://localhost:8081/api/search").mock(
        side_effect=httpx.ReadTimeout("timed out")
    )
    async with httpx.AsyncClient() as client:
        hits = await search_runbooks(client, "http://localhost:8081", "timeout")
    assert hits == []
