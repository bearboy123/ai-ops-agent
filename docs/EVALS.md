# Evaluation Results

Generated offline with `python -m evals.run` (FakeLLM, no network).

| Scenario | Score | Steps | Suspected Cause |
|----------|-------|-------|-----------------|
| 01 | 1 | 2 | Recent bad deploy v2.4.0 causing 5xx errors on checkout-service. |
| 02 | 1 | 2 | Database connection pool exhaustion driving p95 latency. |
| 03 | 1 | 2 | Pod OOMKilled due to exceeding container memory limit. |
| 04 | 1 | 2 | Crash loop caused by missing JWT_SECRET env var. |
| 05 | 1 | 2 | Disk full (/var/lib/data at 99%) causing write failures. |
| 06 | 1 | 2 | TLS certificate expiry on public ingress. |
| 07 | 1 | 2 | Upstream timeout contacting billing-svc. |
| 08 | 1 | 2 | Noisy neighbour CPU contention from batch-indexer on worker-7. |
| 09 | 1 | 2 | External API rate limiting returning HTTP 429 responses. |
| 10 | 1 | 2 | No issue found; service metrics and logs are healthy. |

**Total: 10 / 10**

To run manually against Azure OpenAI, set Azure env vars in `.env` and run `python -m evals.run --provider azure`.
