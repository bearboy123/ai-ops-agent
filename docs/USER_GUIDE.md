# User Guide

## Run the demo
1. `cp .env.example .env`; set `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_KEY`, `AZURE_OPENAI_DEPLOYMENT`. Leave empty and set `LLM_PROVIDER=fake` to try without a key.
2. `scripts/up.ps1`.
3. Inject a fault: `curl -X POST http://localhost:9000/inject/errors`.
4. Open http://localhost:8080, paste the alert "High 5xx rate on sample-service", press Investigate.
5. Read the report; press Approve to create a ticket.

## API
- `POST /api/investigate` `{ "alert": "..." }` -> `{ "id": "..." }`
- `GET /api/reports`, `GET /api/reports/{id}`, `GET /api/reports/{id}/events` (live steps)
- `POST /api/reports/{id}/approve`

## Configuration
| Variable | Meaning |
|----------|---------|
| LLM_PROVIDER | `azure` or `fake` |
| PROMETHEUS_URL, LOKI_URL | Data sources |
| MAX_AGENT_STEPS | Default 6 |
| OTEL_EXPORTER_OTLP_ENDPOINT | Optional tracing |

## Troubleshooting
- Empty evidence: check data source URLs and that the demo service is receiving traffic.
- 401 from Azure: verify key and deployment name.
