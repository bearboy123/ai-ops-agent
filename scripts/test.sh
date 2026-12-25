#!/usr/bin/env bash
set -euo pipefail
[ -f "$(dirname "$0")/../../tools/env.sh" ] && . "$(dirname "$0")/../../tools/env.sh" || true
cd "$(dirname "$0")/.."
python -m pytest && if [ -d go/k8s-mcp ]; then (cd go/k8s-mcp && go test ./...); fi && if [ -d web ]; then (cd web && npm test); fi
