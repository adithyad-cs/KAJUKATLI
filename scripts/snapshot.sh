#!/usr/bin/env bash
# Offline demo fallback: export real engine runs and build the read-only snapshot site (no backend needed).
set -euo pipefail
cd "$(dirname "$0")/.."
uv run python scripts/export_snapshot.py
npm run build:snapshot -w apps/web
echo "Serve with: npm run preview -w apps/web -- --mode snapshot --outDir dist-snapshot   (SPA fallback included)"
