# Progress

Update this file after EVERY task. Format: `- [x] P1-T1 short note (model used, date)`

See IMPLEMENTATION_PLAN.md for the task list.

## Done
- [x] P1-T1 Skeleton: setuptools `src/` package, Python >=3.12 dependencies and dev extras, environment-backed `Settings`, FastAPI `GET /health`, and TestClient health check. `scripts/build.ps1`, `scripts/test.ps1` (1 passed), and `scripts/lint.ps1` passed. Pylance syntax checks passed; its selected Python 3.15 interpreter lacks the package dependencies, while the project build used the portable Python 3.12 environment. (Copilot agent, 2026-11-11)

- [x] P1-T2 LLM interface (`Message`, `ToolCall`, `LLMResponse`, `LLM` protocol) and scripted `FakeLLM`; tests pass (Helium, 2026-12-25)
- [x] P1-T3 Stub API (`/api/health`, `/api/investigate`, `/api/reports/{id}`, `/api/reports/{id}/approve`); tests pass (Helium, 2026-12-25)
- [x] P2-T1 Prometheus tool (`query`, `query_range`) with respx tests (Helium, 2026-12-25)
- [x] P2-T2 Loki tool (`query_logs`, 300-char line cap) with respx tests (Helium, 2026-12-25)
- [x] P2-T3 Ticket tool (`TicketStore`, `SqliteTicketStore`, `TicketSeverity`) with `:memory:` tests (Helium, 2026-12-25)
- [x] P2-T5 Runbook search tool (`search_runbooks`, 600-char cap, empty-on-error) with respx tests (Helium, 2026-12-25)
- [x] P2-T4 MCP ops server (`src/aiops/mcp_servers/ops_server.py` using `mcp 2.4.1` `MCPServer`, exposing `prom_query`, `prom_query_range`, `loki_query`, `search_runbooks`, gated `create_ticket`); 3 tests (19 total), ruff clean (Helium, 2026-12-25)
- [x] P1-T4 React UI in `web/` (Investigate and Report pages against stub API, Vite proxy `/api` -> `http://localhost:8080`, 4 Vitest tests with mocked fetch) and `scripts/dev.sh` + `scripts/dev.ps1`. `scripts/build.sh`, `scripts/test.sh` (19 pytest + 4 vitest), `scripts/lint.sh` (ruff + eslint), `bash -n scripts/dev.sh`, and proxy smoke test (`/api/health` on `:8080` and `:5173`, `<title>AI Ops Agent</title>` on `:5173`) passed. (Helium, 2026-12-25)
- [x] P2-T6 Go Kubernetes MCP server (`go/k8s-mcp`, Go `1.23.12`, `github.com/modelcontextprotocol/go-sdk v1.1.0`, `k8s.io/client-go v0.30.13`, read-only `list_pods`/`pod_events`/`rollout_status`, Streamable HTTP on `:8090` + `/healthz`, `README.md`, CI bumped to `go-version: '1.23'`). Verified with fake-clientset unit tests and in-memory MCP protocol test (`go vet ./...`, `go build ./...`, `go test ./...` pass). (Helium, 2026-12-25)
- [x] P2-T7 Python MCP client wrapper (`src/aiops/tools/mcp_client.py`: `RegisteredTool`, `load_k8s_mcp_tools` prefixing remote tools with `k8s_`, default read-only allow-list `list_pods`/`pod_events`/`rollout_status`, empty-URL no-op, uses `mcp 2.4.1` `Client` + snake_case `input_schema`/`structured_content`/`is_error`). 3 in-process `MCPServer` tests, ruff clean. (Helium, 2026-12-25)
- [x] P3-T3 Versioned prompts (`src/aiops/agent/prompts/{system_v1.md,report_schema.md,__init__.py}`); 2 snapshot/validation tests. (Helium, 2026-12-25)
- [x] P3-T2 Safety and approval (`src/aiops/agent/safety.py` with `wrap_untrusted` tag neutralization + `validate_tool_call` allow-list/length/forbidden-write checks; `src/aiops/agent/approval.py` with single-use `ApprovalStore.approve(id)` gating `create_ticket`); 5 tests. (Helium, 2026-12-25)
- [x] P3-T1 Agent loop (`src/aiops/agent/models.py` with `EvidenceItem`, `IncidentReport`, `AgentStep`, `AgentRunResult`; `src/aiops/agent/runner.py` with bounded `max_steps`, `<untrusted>` tool role messages, allow-list enforcement, one JSON repair retry, `on_step` hook); 4 tests. (Helium, 2026-12-25)
- [x] P4-T1 API wired to real agent loop (`src/aiops/api/store.py` with `ReportStore`/`InMemoryReportStore`, `create_app()` with `POST /api/investigate`, `GET /api/reports`, `GET /api/reports/{id}`, `POST /api/reports/{id}/approve` via single-use `ApprovalStore.approve(id)` returning `ticket_id`, `FakeLLM`/tool dependency overrides, `check_same_thread=False` fix in `SqliteTicketStore`). 3 API/static/SSE tests (40 pytest total). (Helium, 2026-12-25)
- [x] P4-T2 Serve built `web/dist` at `/` only when present, preserving `/api/health` with and without `web/dist`. Verified in `tests/test_api_agent.py`. (Helium, 2026-12-25)
- [x] P4-T3 React UI extended with `History.tsx` (`GET /api/reports`), Approve confirmation dialog (`role="dialog"` with Cancel/Confirm), `ticket_id` display, and typed `api.ts`. (Helium, 2026-12-25)
- [x] P5-T1 OpenTelemetry tracing (`src/aiops/telemetry/{__init__.py,tracing.py}` with `trace_agent_step` and `trace_tool_call`, attributes `tool.name` and `llm.tokens`); in-memory span exporter test (`tests/test_tracing.py`). (Helium, 2026-12-25)
- [x] P5-T2 Eval harness (`evals/{__init__.py,run.py,scenarios/01..10.json}`, `docs/EVALS.md`, `tests/test_evals.py`); offline `FakeLLM` mode scores **10 / 10**, `--provider azure` supported for manual runs. (Helium, 2026-12-25)
- [x] P6-T1 Demo stack (`Dockerfile` multi-stage `node:20-alpine` + `python:3.12-slim` non-root UID 10001, `docker-compose.yml` with agent, `flaky-service`, `traffic-gen`, Prometheus, Loki, Promtail, Grafana, `demo/` configs & `demo/flaky_service/`). `docker compose config --quiet` passed. (Helium, 2026-12-25)
- [x] P6-T2 Demo docs: updated `README.md` with 5-step demo, safety invariants, and `docs/demo.gif` placeholder. (Helium, 2026-12-25)
- [x] P4-T4 Live progress SSE: `GET /api/reports/{id}/events` (`text/event-stream`, step events + `done`) and `web/src/hooks/useEventSource.ts` (closes on `done` and unmount) + step list on Report page; pytest + mocked `EventSource` Vitest tests (6 Vitest total). (Helium, 2026-12-25)
- [x] P3-T4 Azure OpenAI adapter (`src/aiops/http_retry.py` reusing project 07 retry policy + `src/aiops/llm/azure_openai.py` with tool-call serialization/parsing and 429/5xx backoff); 4 respx tests. (Helium, 2026-12-25)

## Current
Next: Gate A + Gate B (`gitleaks dir` + `gitleaks git` — requires installing `gitleaks` in WSL2), then ask user before creating/publishing `bearboy123/ai-ops-agent` public. Optional: `P6-T3` final security review and `P6-T4` Azure AI Foundry backend.

Verified 2026-12-25 in Ubuntu WSL2 (Python 3.12.16, Node 20.20.2, Go 1.23.12):
- `bash scripts/build.sh`: passed (pip editable + `go build ./...` + `npm ci` + `tsc -b && vite build`).
- `bash scripts/lint.sh`: passed (`ruff check .`, `go vet ./...`, `eslint .`).
- `bash scripts/test.sh`: passed (42 pytest, 2 Go packages `go/k8s-mcp` & `go/k8s-mcp/k8s`, 6 Vitest).
- `docker compose config --quiet`: passed.
- `python -m evals.run`: **10 / 10** (`docs/EVALS.md`).

## Hand-back invariants (P3-T1)
- System prompt is strictly in `role="system"`.
- Tool output (logs, metrics, runbooks, Kubernetes state) is ALWAYS placed in `role="tool"` wrapped in `<untrusted>...</untrusted>` with any embedded `</untrusted` / `</UNTRUSTED` closing tags neutralized.
- Only tools in the caller-supplied allow-listed registry passing `validate_tool_call` execute; `FORBIDDEN_AUTONOMOUS_TOOLS` (`create_ticket`, `delete_pod`, `scale_deployment`) are unconditionally blocked in the loop.
- `ApprovalStore.approve(id)` is the sole path to `create_ticket`, and it is single-use.
- Max step budget (`max_steps=6`) always terminates and returns a structured `step_limit` fallback report; malformed final JSON gets exactly one repair attempt before raising `ValueError`.

## Notes
- 2026-12-25 (P1-T4): Added `web/` (React 18 + Vite 5 + TypeScript + Vitest 2 + jsdom 25 + jest-dom 6 matching project 07 pins for Node 20) and `scripts/dev.sh` / `scripts/dev.ps1`. Files: `web/{package.json,package-lock.json,index.html,vite.config.ts,eslint.config.js,tsconfig*.json,src/{api.ts,App.tsx,App.test.tsx,index.css,main.tsx,vite-env.d.ts,pages/{Investigate,Report}.tsx,test/setup.ts}}`, `scripts/dev.{sh,ps1}`. Demo URL: http://localhost:5173 (proxying `/api` to http://localhost:8080).
- 2026-12-25 (P2-T7): Added `src/aiops/tools/mcp_client.py` and `tests/test_mcp_client.py`. Uses `mcp 2.4.1` `Client` (`Tool.input_schema`, `CallToolResult.structured_content`, `is_error`). Extracts result outside `async with Client(...)` so `anyio` does not wrap `RuntimeError` in an `ExceptionGroup`.
- 2026-12-25 (P2-T6): User approved upgrading Go to 1.23.x. Upgraded `.tools/go` to `go1.23.12` and `.github/workflows/ci.yml` to `go-version: '1.23'`. Added `go/k8s-mcp/{go.mod,go.sum,main.go,server.go,server_test.go,README.md,k8s/reader.go,k8s/reader_test.go}` using `github.com/modelcontextprotocol/go-sdk v1.1.0` and `k8s.io/client-go v0.30.13`. Verified `scripts/{build,lint,test}.sh` all pass.
- 2026-12-25 (Phase 3): Added `src/aiops/agent/{__init__.py,models.py,safety.py,approval.py,runner.py,prompts/{__init__.py,system_v1.md,report_schema.md}}`, `src/aiops/http_retry.py`, `src/aiops/llm/azure_openai.py`, and `tests/{test_prompts.py,test_safety_and_approval.py,test_agent_runner.py,test_azure_openai.py}`. Reused `07-ai-knowledge-copilot` retry policy and Azure REST pattern. Verified 37 pytest + 4 vitest passed, ruff + eslint clean.

## Blockers
(none)
