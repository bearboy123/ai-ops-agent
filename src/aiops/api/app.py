"""FastAPI entry point for the AI Ops Agent."""

import json
from collections.abc import AsyncIterator, Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Any
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from aiops.agent.approval import ApprovalStore
from aiops.agent.runner import run_investigation
from aiops.api.store import InMemoryReportStore, ReportStore
from aiops.config import Settings
from aiops.llm.azure_openai import AzureOpenAILLM
from aiops.llm.base import LLM, LLMResponse
from aiops.llm.fake import FakeLLM
from aiops.tools.mcp_client import RegisteredTool
from aiops.tools.tickets import SqliteTicketStore, TicketSeverity

WEB_DIST_DIR = Path(__file__).resolve().parents[3] / "web" / "dist"


class InvestigateRequest(BaseModel):
    """Input payload for starting an incident investigation."""

    alert: str = Field(min_length=1, max_length=2000)


def _default_fake_llm(alert: str) -> FakeLLM:
    canned = {
        "summary": f"Simulated investigation for alert: {alert}",
        "evidence": [
            {
                "source": "prometheus",
                "query": 'rate(http_requests_total{status=~"5.."}[5m])',
                "snippet": "Simulated 5xx error spike (0.18 req/s) over the last 5 minutes.",
            },
            {
                "source": "loki",
                "query": '{app="demo"} |= "error"',
                "snippet": "Simulated log line: upstream timeout contacting payment-api.",
            },
        ],
        "suspected_cause": "Simulated upstream dependency timeout (fake LLM).",
        "proposed_actions": [
            "Check recent deployments for the affected service.",
            "Open a follow-up ticket if the error rate remains above threshold.",
        ],
        "confidence": 0.65,
    }
    return FakeLLM([LLMResponse(content=json.dumps(canned), prompt_tokens=120, completion_tokens=80)])


def create_app(
    *,
    settings: Settings | None = None,
    web_dist: Path | None = None,
    report_store: ReportStore | None = None,
    ticket_db_path: str = ":memory:",
) -> FastAPI:
    """Create and configure the AI Ops Agent FastAPI application."""
    cfg = settings or Settings()
    reports: ReportStore = report_store or InMemoryReportStore()
    ticket_store = SqliteTicketStore(ticket_db_path)
    approvals = ApprovalStore(ticket_store)

    application = FastAPI(title="AI Ops Agent")
    application.state.settings = cfg
    application.state.report_store = reports
    application.state.ticket_store = ticket_store
    application.state.approval_store = approvals

    def get_report_store() -> ReportStore:
        return application.state.report_store

    def get_approval_store() -> ApprovalStore:
        return application.state.approval_store

    def get_tools() -> Mapping[str, RegisteredTool]:
        return {}

    def get_llm() -> LLM | None:
        if cfg.llm_provider == "azure" and cfg.azure_openai_endpoint and cfg.azure_openai_deployment:
            return AzureOpenAILLM(
                endpoint=cfg.azure_openai_endpoint,
                api_key=cfg.azure_openai_key.get_secret_value(),
                deployment=cfg.azure_openai_deployment,
                api_version=cfg.azure_openai_api_version,
            )
        return None

    @application.get("/health")
    @application.get("/api/health")
    def health() -> dict[str, str]:
        """Return the service health status."""
        return {"status": "ok"}

    @application.post("/api/investigate")
    async def investigate(
        payload: InvestigateRequest,
        store: Annotated[ReportStore, Depends(get_report_store)],
        approval_store: Annotated[ApprovalStore, Depends(get_approval_store)],
        llm: Annotated[LLM | None, Depends(get_llm)],
        tools: Annotated[Mapping[str, RegisteredTool], Depends(get_tools)],
    ) -> dict[str, str]:
        """Run the agent loop against the submitted alert and store the report."""
        active_llm = llm if llm is not None else _default_fake_llm(payload.alert)
        result = await run_investigation(
            payload.alert,
            active_llm,
            tools,
            max_steps=cfg.max_agent_steps,
        )
        report_id = str(uuid4())
        pending = approval_store.propose(
            title=f"Incident: {payload.alert[:80]}",
            body=f"{result.report.summary}\n\nSuspected cause: {result.report.suspected_cause}",
            severity=TicketSeverity.SEV3,
        )
        record: dict[str, Any] = {
            "id": report_id,
            "alert": payload.alert,
            "summary": result.report.summary,
            "evidence": [item.model_dump() for item in result.report.evidence],
            "suspected_cause": result.report.suspected_cause,
            "proposed_actions": list(result.report.proposed_actions),
            "confidence": result.report.confidence,
            "status": "pending",
            "run_status": result.status,
            "steps": [step.model_dump() for step in result.steps],
            "steps_used": result.steps_used,
            "total_tokens": result.total_tokens,
            "approval_id": pending.id,
            "ticket_id": None,
            "created_at": datetime.now(UTC).isoformat(),
        }
        store.save(record)
        return {"id": report_id}

    @application.get("/api/reports")
    def list_reports(
        store: Annotated[ReportStore, Depends(get_report_store)],
    ) -> list[dict[str, Any]]:
        """Return stored investigation reports, newest first."""
        return store.list_all()

    @application.get("/api/reports/{report_id}")
    def get_report(
        report_id: str,
        store: Annotated[ReportStore, Depends(get_report_store)],
    ) -> dict[str, Any]:
        """Return a stored investigation report or 404 if unknown."""
        report = store.get(report_id)
        if report is None:
            raise HTTPException(status_code=404, detail="Report not found")
        return report

    @application.get("/api/reports/{report_id}/events")
    async def report_events(
        report_id: str,
        store: Annotated[ReportStore, Depends(get_report_store)],
    ) -> StreamingResponse:
        """Stream agent step events for a report as Server-Sent Events."""
        report = store.get(report_id)
        if report is None:
            raise HTTPException(status_code=404, detail="Report not found")

        async def _event_stream() -> AsyncIterator[str]:
            for step in report.get("steps", []):
                payload = {"type": "step", "step": step}
                yield f"data: {json.dumps(payload)}\n\n"
            done_payload = {
                "type": "done",
                "status": report.get("run_status", "completed"),
                "report_id": report_id,
            }
            yield f"data: {json.dumps(done_payload)}\n\n"

        return StreamingResponse(_event_stream(), media_type="text/event-stream")

    @application.post("/api/reports/{report_id}/approve")
    def approve_report(
        report_id: str,
        store: Annotated[ReportStore, Depends(get_report_store)],
        approval_store: Annotated[ApprovalStore, Depends(get_approval_store)],
    ) -> dict[str, Any]:
        """Approve a report and create its follow-up ticket via ApprovalStore."""
        report = store.get(report_id)
        if report is None:
            raise HTTPException(status_code=404, detail="Report not found")
        if report["status"] == "approved":
            return report

        approval_id = report.get("approval_id")
        if approval_id:
            ticket = approval_store.approve(approval_id)
            report["ticket_id"] = ticket["id"]
        report["status"] = "approved"
        store.save(report)
        return report

    # Expose dependency hooks for tests using app.dependency_overrides.
    application.get_llm = get_llm  # type: ignore[attr-defined]
    application.get_tools = get_tools  # type: ignore[attr-defined]
    application.get_report_store = get_report_store  # type: ignore[attr-defined]
    application.get_approval_store = get_approval_store  # type: ignore[attr-defined]

    dist_dir = web_dist if web_dist is not None else WEB_DIST_DIR
    if dist_dir.is_dir():
        application.mount("/", StaticFiles(directory=str(dist_dir), html=True), name="web")

    return application


app = create_app()
