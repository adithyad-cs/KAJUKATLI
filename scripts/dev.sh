#!/usr/bin/env bash
# Local development: API (FastAPI, port 8000) + web (Vite, port 5173, proxies /api to the API).
# Uses DATABASE_URL when set (PostgreSQL); otherwise a local SQLite file in .kuan-local/ (ADR-023).
set -euo pipefail
cd "$(dirname "$0")/.."
uv sync --frozen
npm ci --no-audit --no-fund
uv run uvicorn kuan_api.main:app --app-dir services/api --host 127.0.0.1 --port 8000 &
API_PID=$!
trap 'kill $API_PID 2>/dev/null || true' EXIT
for _ in $(seq 1 60); do curl -fsS http://127.0.0.1:8000/api/v1/health/ready >/dev/null 2>&1 && break; sleep 1; done
echo "API ready on http://127.0.0.1:8000 — web on http://127.0.0.1:5173"
npm run dev -w apps/web -- --host 127.0.0.1
