# Architecture: AI Ops Agent

```mermaid
flowchart LR
  User[React UI] -->|alert text| API[FastAPI]
  API --> AG[Agent runner]
  AG <--> LLM[Azure OpenAI / FakeLLM]
  AG -->|MCP tool calls| MCP[Ops MCP server - Python]
  AG -->|MCP tool calls| K8S[Kubernetes MCP server - Go, read-only]
  MCP --> PR[Prometheus]
  MCP --> LK[Loki]
  MCP --> RB[Runbook search - project 07 /api/search]
  MCP --> TK[(Ticket store)]
  K8S --> API2[Kubernetes API]
  AG -.spans.-> OT[OpenTelemetry]
  User -->|approve| API
```

## Flow
1. Alert received -> agent plans -> calls `query`/`query_logs` -> reasons -> returns `IncidentReport`.
2. Proposed ticket is stored as pending. A human approves via `/reports/{id}/approve`; only then `create_ticket` runs.

## Design decisions
- **ADR-1 LLM behind an interface + FakeLLM:** deterministic tests, zero cost in CI.
- **ADR-2 Tools via MCP:** portable to any MCP-capable client.
- **ADR-3 Read-only by default, human approval for writes.**
- **ADR-4 Step limit and structured output** to prevent loops and enable evals.
- **ADR-5 Treat log content as untrusted input:** wrapped in delimiters, instructions inside logs ignored by prompt and by tool allow-list.
- **ADR-6 Polyglot MCP:** the Kubernetes tools are a separate Go MCP server with read-only RBAC; the agent only sees it through the MCP allow-list.
- **ADR-7 Pluggable backend:** our own loop by default (cheap, testable); Azure AI Foundry Agent Service as an optional backend scored by the same evals.

## Failure handling
LLM error: retry with backoff then return partial report. Tool error: report it to the model once, then continue or abort. Step limit hit: return what is known with low confidence.

## Security
Secrets in env only; tool arguments validated; PromQL/LogQL length limits; no shell execution tool.
