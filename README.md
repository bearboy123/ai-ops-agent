# AI Ops Agent

An incident-assistant agent. It reads metrics (Prometheus), logs (Loki) and Kubernetes state through MCP tools, searches runbooks through the AI Knowledge Copilot (project 07), summarises what is wrong, proposes fixes, and, after human approval, creates a JIRA-style ticket. Traces its own reasoning with OpenTelemetry and is scored by an eval suite. Runs against the platform from project 04 or a bundled demo stack with fault injection.

## Stack (pinned)
Python 3.12, own small agent loop (default), MCP Python SDK (`mcp 2.4.1`), Go 1.23 + MCP Go SDK `v1.1.0` (read-only Kubernetes MCP server in `go/k8s-mcp`), FastAPI, httpx, pydantic 2, pytest, ruff, OpenTelemetry, Prometheus, Loki, Grafana. UI: React 18 + Vite 5 + TypeScript (`web/`). LLM: Azure OpenAI deployment (set in `.env`), with a deterministic `FakeLLM` used in all tests.

## Quick start (offline / tests)
```bash
cp .env.example .env
bash scripts/build.sh
bash scripts/lint.sh
bash scripts/test.sh          # no API key or cluster required
bash scripts/dev.sh           # UI at http://localhost:5173 (API proxy -> :8080)
```

## 5-step demo
1. **Start the demo stack:** run `bash scripts/up.sh` (or `scripts/up.ps1`) to launch the agent (`:8080`), flaky demo service (`:9000`), traffic generator, Prometheus (`:9090`), Loki (`:3100`), Promtail, and Grafana (`:3000`).
2. **Inject a fault:** trigger errors or latency on the demo service:
   ```bash
   curl -X POST "http://localhost:9000/inject/errors?enabled=true"
   curl -X POST "http://localhost:9000/inject/latency?ms=800"
   ```
3. **Investigate in the UI:** open http://localhost:8080, submit an alert (for example `"High 5xx error rate on demo service"`), and watch **Agent Steps** stream via SSE.
4. **Review & approve:** inspect the evidence queries, suspected cause, confidence bar, and proposed actions; click **Approve** → **Confirm Approve** to create a single-use follow-up ticket (`INC-...`), then view past runs under **History**.
5. **Reset the fault & run evals:**
   ```bash
   curl -X POST "http://localhost:9000/reset"
   python -m evals.run       # offline 10-scenario score table (see docs/EVALS.md)
   ```

> Demo GIF placeholder: place a recorded walkthrough at `docs/demo.gif` and embed it here once captured (`![AI Ops Agent demo](docs/demo.gif)`).

## Safety invariants
- Read-only by default; all tool outputs (metrics, logs, runbooks, Kubernetes state) are wrapped in `<untrusted>...</untrusted>` with closing tags neutralized.
- Autonomous write tools (`create_ticket`, `delete_pod`, `scale_deployment`) are unconditionally blocked in the agent loop.
- `ApprovalStore.approve(id)` is the sole, single-use path to `create_ticket`.

## Docs
[Architecture](docs/ARCHITECTURE.md) | [User guide](docs/USER_GUIDE.md) | [Evals](docs/EVALS.md) | [Working with the repo](docs/CONTRIBUTING.md) | [Plan](IMPLEMENTATION_PLAN.md) | [Progress](PROGRESS.md) | [Prompts](prompts/)
