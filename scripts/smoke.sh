#!/usr/bin/env bash
# Smoke suite S1–S10 (docs/RENDER_DEPLOYMENT_RUNBOOK.md §5) against a running stack.
# Usage: scripts/smoke.sh [--api http://127.0.0.1:8000] [--web http://127.0.0.1:5173]
set -euo pipefail
cd "$(dirname "$0")/.."
uv run python scripts/smoke.py "$@"
