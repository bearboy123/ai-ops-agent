# Implementation Plan: AI Ops Agent

Layout: `pyproject.toml`, `src/aiops/{agent,tools,mcp_servers,llm,api,telemetry}`, `go/k8s-mcp/` (Go MCP server), `tests/`, `demo/` (compose stack with a flaky service), `evals/`, `web/`.

Depends on: project 04 (monitoring stack and cluster for the full demo) and project 07 (`/api/search` for runbooks). Both are optional for development: tests use fakes, and the bundled demo stack covers Prometheus and Loki.
Model rule: untagged tasks are written for a low-cost model. Only tasks tagged `[HIGH-MODEL]` need a strong model.

## Demo checkpoints
| After | Run | You should see |
|-------|-----|----------------|
| Phase 1 | `scripts/dev.ps1` -> http://localhost:5173 | React UI: submit an alert, see a canned report (FakeLLM), approve button |
| Phase 2 | `python -m aiops.mcp_servers.ops_server` + MCP Inspector | Tools listed and callable |
| Phase 3 | UI with `LLM_PROVIDER=fake` via API | Report built by the real agent loop with scripted LLM |
| Phase 4 | same, or `LLM_PROVIDER=azure` | Live steps streaming, history page, approve creates ticket |
| Phase 5 | `python evals/run.py` | Score table |
| Phase 6 | `scripts/up.ps1`, inject a fault | End-to-end investigation of a real fault |

## Phase 1: Skeleton
- P1-T1 `pyproject.toml` (package `aiops`, dev extras: pytest, ruff, httpx, respx, pytest-asyncio), `src/aiops/__init__.py`, FastAPI `/health`, config via pydantic-settings, one test. `scripts/build` and `scripts/test` pass.
- P1-T2 `llm/base.py` interface `LLM.chat(messages, tools) -> LLMResponse` and `llm/fake.py` scripted FakeLLM; tests.
- P1-T3 Stub API: `/api/investigate`, `/api/reports/{id}`, `/api/reports/{id}/approve` returning a canned report; tests.
- P1-T4 React UI in `web/` (Investigate and Report pages) against the stub, `scripts/dev.ps1|sh` starting API and UI.

## Phase 2: Tools (plain functions, then MCP)
- P2-T1 `tools/prometheus.py`: `query(promql)`, `query_range(...)` via httpx; respx tests.
- P2-T2 `tools/loki.py`: `query_logs(logql, minutes)`; tests.
- P2-T3 `tools/tickets.py`: `create_ticket(title, body, severity)` writing to a local SQLite store (JIRA adapter interface for later); tests.
- P2-T4 `mcp_servers/ops_server.py`: expose the three tools through the MCP Python SDK with JSON-schema'd inputs; contract tests listing tools and calling them.
- P2-T5 `tools/runbooks.py`: `search_runbooks(query)` calling project 07 `POST /api/search`; exposed on the ops MCP server. respx tests.
- P2-T6 [HIGH-MODEL] `go/k8s-mcp`: read-only Kubernetes MCP server in Go (`list_pods`, `pod_events`, `rollout_status`) using client-go; tests with the fake clientset.
- P2-T7 Python MCP client wrapper that connects the agent's tool registry to `go/k8s-mcp` when `K8S_MCP_URL` is set. Tests with a stub server.

## Phase 3: Agent
- P3-T1 [HIGH-MODEL] Agent loop `agent/runner.py`: system prompt, tool-calling loop, max 6 steps, structured final `IncidentReport` (summary, evidence[], suspected_cause, proposed_actions[], confidence). Tests with FakeLLM scripts for 3 scenarios.
- P3-T2 Safety: tool allow-list, argument validation, read-only by default; `create_ticket` requires an approval flag set by a human endpoint. Tests.
- P3-T3 Prompt files in `src/aiops/agent/prompts/*.md` with versioning; snapshot tests of rendered prompts.
- P3-T4 Real LLM adapter `llm/azure_openai.py` (env-configured) with retry; unit tests mock httpx.

## Phase 4: API and UI
- P4-T1 `POST /investigate` (input: alert text), `GET /reports/{id}`, `POST /reports/{id}/approve`. Tests.
- P4-T2 FastAPI serves `web/dist` at `/` when present; production build wiring.
- P4-T3 React pages: Investigate (alert form), Report view (summary, evidence list with PromQL/LogQL shown, suspected cause, confidence bar, proposed actions), Approve button with confirm dialog, Reports history. Tests with mocked fetch.
- P4-T4 Live progress: `GET /reports/{id}/events` (Server-Sent Events) streaming agent steps; React hook `useEventSource` with cleanup; tests.

## Phase 5: Observability and evals
- P5-T1 OpenTelemetry spans for each agent step and tool call; token counts as attributes; console exporter in tests.
- P5-T2 Eval harness `evals/run.py`: 10 labelled scenarios (JSON) scoring whether the suspected cause matches; works with FakeLLM (CI) and real LLM (manual). Report in `docs/EVALS.md`.

## Phase 6: Demo and release
- P6-T1 Root `Dockerfile` (multi-stage: node builds `web/`, python runtime serves API + static) and root `docker-compose.yml` (so `scripts/up` works): agent, Prometheus, Loki, Promtail, Grafana, and `demo/flaky_service` with fault injection endpoints (`/inject/latency`, `/inject/errors`).
- P6-T2 Demo script and GIF instructions in README.
- P6-T3 [HIGH-MODEL] Final review: prompt-injection risks from logs, secrets, approval flow.
- P6-T4 [HIGH-MODEL] Optional backend: run the same tools on Azure AI Foundry Agent Service (`AGENT_BACKEND=foundry`) behind the existing runner interface; compare both backends in the eval table.
