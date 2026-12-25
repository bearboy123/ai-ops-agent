# Task prompts (paste after the system prompt)

## P1-T1 Skeleton
Create `pyproject.toml` (project `aiops`, requires-python >=3.12, deps fastapi, uvicorn, pydantic-settings, httpx, mcp, opentelemetry-sdk; optional dev: pytest, pytest-asyncio, respx, ruff), `src/aiops/__init__.py`, `src/aiops/config.py` (Settings), `src/aiops/api/app.py` (`GET /health`), `tests/test_health.py`. Ruff config line-length 100. `scripts/build` and `scripts/test` pass.

## P1-T2 LLM interface and fake
Create `src/aiops/llm/base.py` (dataclasses `Message`, `ToolCall`, `LLMResponse`; Protocol `LLM` with `async chat(messages, tools)`), and `llm/fake.py` (`FakeLLM(script: list[LLMResponse])` returns responses in order, raises if exhausted). Tests.

## P1-T3 Stub API
In `src/aiops/api/app.py` add `POST /api/investigate` (body `{alert: str}`; stores a canned report dict `{id, alert, summary, evidence: [{source, query, snippet}], suspected_cause, proposed_actions: [str], confidence: float, status: "pending"}` in a module-level dict, returns `{id}`), `GET /api/reports/{id}` (404 if missing), `POST /api/reports/{id}/approve` (sets status `approved`). Keep `/health`, add `/api/health`. Pytest tests for all routes with TestClient. End with How to see it (curl).

## P1-T4 React UI on the stub
Scaffold with `npm create vite@5 web -- --template react-ts`; add scripts `test` = `vitest run`, `lint`; deps react-router-dom 6; dev deps vitest, @testing-library/react, @testing-library/jest-dom, jsdom. Add `src/test/setup.ts` (per pitfalls), `src/api.ts`, pages `Investigate.tsx` (textarea + submit, navigates to report) and `Report.tsx` (shows fields, Approve button). `vite.config.ts` proxies `/api` -> `http://localhost:8080`. Create `scripts/dev.sh` (start uvicorn in background with `&`, trap to kill it on exit, then `npm run dev` in `web/`) and `scripts/dev.ps1` (`Start-Process` uvicorn with `-PassThru`, run `npm run dev` in `web/`, stop the process in `finally`). Tests with mocked fetch. End with How to see it.

## P2-T1 Prometheus tool
Create `tools/prometheus.py` with `async query(client, base_url, promql)` and `query_range(...)`; return compact dicts (metric labels + value). Tests with respx for success, empty, HTTP error.

## P2-T2 Loki tool
Create `tools/loki.py` `query_logs(client, base_url, logql, minutes, limit=50)` returning list of `{ts, line}` truncated to 300 chars each. Tests.

## P2-T3 Ticket tool
Create `tools/tickets.py`: `TicketStore` protocol and `SqliteTicketStore` (sqlite3 stdlib), `create_ticket(title, body, severity)` with severity enum. Tests with `:memory:`.

## P2-T4 MCP server
Create `mcp_servers/ops_server.py`: `from mcp.server.fastmcp import FastMCP`; `mcp = FastMCP("aiops-ops")`; define async functions `prom_query(promql: str)`, `prom_query_range(promql: str, minutes: int = 30, step: str = "60s")`, `loki_query(logql: str, minutes: int = 15)` decorated with `@mcp.tool()`, each a one-line call into `aiops.tools` using a shared `httpx.AsyncClient` and URLs from Settings. Register `create_ticket` with `mcp.tool()(create_ticket_tool)` only when `ALLOW_WRITE_TOOLS=true`. Add `if __name__ == "__main__": mcp.run()`. Tests (no MCP transport): `tools = await mcp.list_tools()` contains the expected names and each has an `inputSchema` with the parameters above; `create_ticket` absent by default and present when the env flag is set (rebuild the server in a factory `build_server(settings)`); `await mcp.call_tool("prom_query", {"promql": "up"})` returns data with Prometheus mocked by respx.

## P2-T5 Runbook search tool
Create `tools/runbooks.py` with `async search_runbooks(client, base_url, query, top_k=3)` calling `POST {COPILOT_URL}/api/search` (project 07) and returning `[{title, path, text}]` with text truncated to 600 chars; return `[]` with a logged warning when the copilot is unreachable (the agent must still work). Register `search_runbooks` on the ops MCP server. respx tests: success, timeout returns [].

## P2-T6 [HIGH-MODEL] Go Kubernetes MCP server
Create `go/k8s-mcp` (Go 1.22 module `github.com/<user>/k8s-mcp`) using `k8s.io/client-go` and the official MCP Go SDK `github.com/modelcontextprotocol/go-sdk` (check its README for the current server API; if unsure, say so instead of guessing). Tools, all read-only: `list_pods(namespace)` (name, phase, restarts), `pod_events(namespace, pod, limit<=20)`, `rollout_status(namespace, deployment)`. Logic in a `k8s` package taking `kubernetes.Interface` so it is testable; tests use `k8s.io/client-go/kubernetes/fake`. Server runs over streamable HTTP on `:8090`, config from in-cluster or `KUBECONFIG`. `go vet` and `go test ./...` pass (the project scripts run them automatically).

## P2-T7 Connect the Go server
Create `src/aiops/tools/mcp_client.py`: when `K8S_MCP_URL` is set, list the remote MCP tools and add them to the agent's allow-listed registry (names prefixed `k8s_`); when unset, register nothing. Use the MCP Python SDK client. Tests with a stub transport; no network.

## P3-T1 [HIGH-MODEL] Agent loop
Create `agent/runner.py` and `agent/models.py` (`IncidentReport`). Loop: send messages + tool specs; if tool calls, execute via allow-listed registry, append results as `tool` role messages wrapped in `<untrusted>` delimiters; stop at final answer or MAX_AGENT_STEPS. Parse final JSON into `IncidentReport`; on parse failure ask once to fix. Tests with FakeLLM: (a) one tool call then answer, (b) step limit, (c) bad JSON then fixed.

## P3-T2 Safety and approval
Create `agent/safety.py` (argument validators: max lengths, allowed tool names) and `agent/approval.py` (pending ticket store; `approve(id)` is the only path to `create_ticket`). Tests prove the agent cannot create a ticket without approval and that injected text in a log line cannot add tools.

## P3-T3 Prompts
Create `agent/prompts/system_v1.md` and `agent/prompts/report_schema.md`; loader `agent/prompts/__init__.py` with version selection. Snapshot test of the rendered system prompt.

## P3-T4 Azure OpenAI adapter
Create `llm/azure_openai.py` implementing `LLM` with httpx to the chat completions REST endpoint (api-version from env), retry 3x on 429/5xx with backoff. Tests with respx; no real calls.

## P4-T1 API
In `api/app.py` add `POST /api/investigate`, `GET /api/reports`, `GET /api/reports/{id}`, `POST /api/reports/{id}/approve` (move health to `/api/health`) using in-memory report store (interface for later DB). Tests with FakeLLM injected by dependency override.

## P4-T2 Serve the built UI
In FastAPI, mount `web/dist` as static at `/` only if the folder exists (API routes under `/api`). Test: pytest that `/api/health` still works with and without `web/dist`.

## P4-T3 React pages
Extend the existing `web/src/pages/Investigate.tsx`, `Report.tsx` and add `History.tsx`. Report shows (summary, evidence with the query shown, suspected cause, confidence bar, actions, Approve button with confirm dialog), `History.tsx`. Typed API client `web/src/api.ts`. Tests with mocked fetch, including approve flow.

## P4-T4 Live progress
Add `GET /api/reports/{id}/events` (SSE via `StreamingResponse`, event per agent step) and `web/src/hooks/useEventSource.ts` (closes on unmount and on `done` event). Show a step list on the Report page while running. Tests both sides.

## P5-T1 Tracing
Add `telemetry/tracing.py`; wrap each agent step and tool call in spans with attributes `tool.name`, `llm.tokens`. Test with the in-memory span exporter.

## P5-T2 Eval harness
Create `evals/scenarios/01.json` ... `10.json`, each `{ "alert": str, "tool_outputs": {"prom_query": [...], "loki_query": [...]}, "expected_cause_keywords": [str, ...], "fake_script": [<LLMResponse dicts>] }`. Cover: high 5xx from a bad deploy, latency from DB pool exhaustion, OOMKilled pod, crash loop from missing env var, disk full, certificate expiry, upstream timeout, noisy neighbour CPU, rate limiting, and one with no real problem (expected keyword `no issue`). Create `evals/run.py`: for each scenario build the agent with `FakeLLM(fake_script)` and tools that return `tool_outputs` (no network), run it, score 1 if any expected keyword appears (case-insensitive) in `suspected_cause`, else 0; also record steps used. Print a table (scenario, score, steps) and the total. Flag `--provider azure` uses the real LLM when env is set (manual only). `tests/test_evals.py` runs fake mode and asserts total score == 10. Write the fake-mode table to `docs/EVALS.md`.

## P6-T1 Demo stack
Create root `Dockerfile` (stage 1 node:20 builds `web/`, stage 2 python:3.12-slim installs the package and copies `web/dist`), root `docker-compose.yml` with the agent (port 8080), Prometheus, Loki, Promtail, Grafana, and `demo/flaky_service/` (FastAPI exposing `/metrics`, endpoints `/work`, `/inject/latency`, `/inject/errors`, `/reset`, port 9000) plus a traffic generator container. Config files in `demo/`. `docker compose config` must succeed.

## P6-T2 Demo docs
Update README with a 5-step demo and where to put a GIF.

## P6-T3 [HIGH-MODEL] Final review
Run `prompts/review-prompt.md` with emphasis on prompt injection and approval flow.

## P6-T4 [HIGH-MODEL] Optional Azure AI Foundry backend
Add `agent/foundry_runner.py` implementing the same runner interface with the Azure AI Foundry Agent Service (package `azure-ai-projects`, allowed for this task only; use only methods shown in the official SDK samples and say so if unsure). Register the existing Python tools as function tools; keep approval and allow-list rules in our code. Select with `AGENT_BACKEND=foundry`. Unit tests mock the SDK client; no real calls. Extend `evals/run.py` with `--backend` and add both columns to `docs/EVALS.md` (fake mode in CI, Foundry run manually).
