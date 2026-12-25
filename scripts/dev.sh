#!/usr/bin/env bash
set -euo pipefail
[ -f "$(dirname "$0")/../../tools/env.sh" ] && . "$(dirname "$0")/../../tools/env.sh" || true
cd "$(dirname "$0")/.."

python -m uvicorn aiops.api.app:app --host 127.0.0.1 --port 8080 --reload &
API_PID=$!

cleanup() {
  kill "$API_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

cd web
npm run dev -- --port 5173
