Required JSON output schema (no prose outside JSON):
```json
{
  "summary": "One-sentence summary of the incident.",
  "evidence": [
    {
      "source": "prometheus | loki | k8s | runbooks | alert",
      "query": "Exact query or lookup performed",
      "snippet": "Compact factual observation from the tool output"
    }
  ],
  "suspected_cause": "Most likely root cause based on evidence (or 'no issue' if healthy).",
  "proposed_actions": [
    "Concrete, safe next step for a human operator."
  ],
  "confidence": 0.0
}
```
Constraints:
- `confidence` must be a number between 0.0 and 1.0 inclusive.
- Keep snippets concise and factual.
- Do not invent queries or log lines that were not returned by a tool.
