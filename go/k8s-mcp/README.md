# k8s-mcp

Read-only Kubernetes MCP server built with Go 1.23, `k8s.io/client-go` (`v0.30.13`), and the official MCP Go SDK (`github.com/modelcontextprotocol/go-sdk v1.1.0`).

## Exposed tools (all read-only)

- `list_pods(namespace)`: returns pod `name`, `phase`, and total container `restarts`.
- `pod_events(namespace, pod, limit<=20)`: returns recent Events for a pod, newest first.
- `rollout_status(namespace, deployment)`: returns Deployment replica counts, generation status, and `complete` flag.

## Configuration

| Env var | Default | Purpose |
|---------|---------|---------|
| `LISTEN_ADDR` | `:8090` | HTTP listen address for Streamable HTTP MCP endpoint (`/mcp`) and `/healthz` |
| `KUBECONFIG` | `~/.kube/config` (if out-of-cluster) | Path to kubeconfig when not running in-cluster |

## Development

```bash
go vet ./...
go test ./...
go build ./...
go run .
```

The project root scripts (`scripts/build.sh`, `scripts/lint.sh`, `scripts/test.sh`) run these checks automatically.
