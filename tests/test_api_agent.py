import json
from pathlib import Path

from fastapi.testclient import TestClient

from aiops.api.app import create_app
from aiops.llm.base import LLMResponse, ToolCall
from aiops.tools.mcp_client import RegisteredTool


def test_investigate_runs_injected_fake_llm_lists_and_approves_ticket() -> None:
    application = create_app(web_dist=Path("/does-not-exist"))

    async def prom_handler(args: dict[str, object]) -> list[dict[str, str]]:
        return [{"metric": {"svc": "checkout"}, "value": "0.31", "q": str(args["promql"])}]

    fake_llm = FakeLLMWrapper(
        [
            LLMResponse(
                tool_calls=[ToolCall(id="c1", name="prom_query", arguments={"promql": "up"})],
                prompt_tokens=50,
                completion_tokens=15,
            ),
            LLMResponse(
                content=json.dumps(
                    {
                        "summary": "Checkout error spike after deploy.",
                        "evidence": [
                            {
                                "source": "prometheus",
                                "query": "up",
                                "snippet": "Value 0.31 on checkout",
                            }
                        ],
                        "suspected_cause": "Bad rollout on checkout",
                        "proposed_actions": ["Roll back deployment checkout"],
                        "confidence": 0.88,
                    }
                ),
                prompt_tokens=70,
                completion_tokens=40,
            ),
        ]
    )

    application.dependency_overrides[application.get_llm] = lambda: fake_llm
    application.dependency_overrides[application.get_tools] = lambda: {
        "prom_query": RegisteredTool(
            name="prom_query",
            description="Instant PromQL",
            parameters={"type": "object", "properties": {"promql": {"type": "string"}}},
            handler=prom_handler,
        )
    }

    client = TestClient(application)
    create_resp = client.post("/api/investigate", json={"alert": "Checkout 5xx"})
    assert create_resp.status_code == 200
    report_id = create_resp.json()["id"]

    # History lists the report.
    list_resp = client.get("/api/reports")
    assert list_resp.status_code == 200
    items = list_resp.json()
    assert len(items) == 1
    assert items[0]["id"] == report_id
    assert items[0]["suspected_cause"] == "Bad rollout on checkout"
    assert items[0]["ticket_id"] is None

    # No ticket exists before human approval.
    assert application.state.ticket_store.list_tickets() == []

    # Approve creates exactly one ticket and records ticket_id.
    approve_resp = client.post(f"/api/reports/{report_id}/approve")
    assert approve_resp.status_code == 200
    approved = approve_resp.json()
    assert approved["status"] == "approved"
    assert approved["ticket_id"].startswith("INC-")
    assert len(application.state.ticket_store.list_tickets()) == 1

    # Re-approving is idempotent and does not duplicate tickets.
    second = client.post(f"/api/reports/{report_id}/approve")
    assert second.status_code == 200
    assert second.json()["ticket_id"] == approved["ticket_id"]
    assert len(application.state.ticket_store.list_tickets()) == 1


def test_sse_events_stream_steps_and_done() -> None:
    application = create_app(web_dist=Path("/does-not-exist"))
    client = TestClient(application)

    report_id = client.post("/api/investigate", json={"alert": "Latency spike"}).json()["id"]
    resp = client.get(f"/api/reports/{report_id}/events")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/event-stream")

    events = [
        json.loads(line[len("data: ") :])
        for line in resp.text.splitlines()
        if line.startswith("data: ")
    ]
    assert len(events) >= 2
    assert events[0]["type"] == "step"
    assert events[-1]["type"] == "done"
    assert events[-1]["report_id"] == report_id

    assert client.get("/api/reports/missing/events").status_code == 404


def test_static_web_dist_mount_preserves_api_health(tmp_path: Path) -> None:
    # Without web/dist
    app_no_ui = create_app(web_dist=tmp_path / "missing")
    client_no_ui = TestClient(app_no_ui)
    assert client_no_ui.get("/api/health").json() == {"status": "ok"}

    # With web/dist
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<html><body>AI Ops UI</body></html>", encoding="utf-8")
    app_with_ui = create_app(web_dist=dist)
    client_with_ui = TestClient(app_with_ui)
    assert client_with_ui.get("/api/health").json() == {"status": "ok"}
    index = client_with_ui.get("/")
    assert index.status_code == 200
    assert "AI Ops UI" in index.text


class FakeLLMWrapper:
    def __init__(self, responses: list[LLMResponse]) -> None:
        from aiops.llm.fake import FakeLLM

        self._inner = FakeLLM(responses)

    async def chat(self, messages, tools=None):  # type: ignore[no-untyped-def]
        return await self._inner.chat(messages, tools)
