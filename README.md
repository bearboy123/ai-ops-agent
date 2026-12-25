# AI Ops Agent

An incident-assistant agent. It reads metrics (Prometheus), logs (Loki) and Kubernetes state through MCP tools, searches runbooks through the AI Knowledge Copilot (project 07), summarises what is wrong, proposes fixes, and, after human approval, creates a JIRA-style ticket. Traces its own reasoning with OpenTelemetry and is scored by an eval suite. Runs against the platform from project 04 or a bundled demo stack with fault injection.

## Stack (pinned)
Python 3.12, own small agent loop (default) or Azure AI Foundry Agent Service (optional backend), MCP Python SDK, Go 1.22 + MCP Go SDK (read-only Kubernetes MCP server in `go/k8s-mcp`), FastAPI, httpx, pydantic 2, pytest, ruff, OpenTelemetry, Prometheus, Loki, Grafana. UI: React 18 + Vite 5 + TypeScript (`web/`). LLM: Azure OpenAI deployment (set in `.env`), with a deterministic `FakeLLM` used in all tests.

## Quick start
```
cp .env.example .env
scripts/build.ps1 ; scripts/test.ps1     # tests need no API key
scripts/up.ps1                           # demo stack + agent on http://localhost:8080
```

## Docs
[Architecture](docs/ARCHITECTURE.md) | [User guide](docs/USER_GUIDE.md) | [Working with the repo](docs/CONTRIBUTING.md) | [Plan](IMPLEMENTATION_PLAN.md) | [Progress](PROGRESS.md) | [Prompts](prompts/)
