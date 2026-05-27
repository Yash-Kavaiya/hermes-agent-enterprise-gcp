#!/usr/bin/env bash
# setup-local.sh — bootstrap a working local dev environment
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"

echo "=== Installing API dependencies ==="
cd "$ROOT/apps/api"
pip install uv --quiet
uv venv
source .venv/bin/activate
uv pip install -e ".[dev]" aiosqlite

echo "=== Installing web dependencies ==="
cd "$ROOT/apps/web"
npm install

echo "=== Local .env ==="
if [ ! -f "$ROOT/.env" ]; then
  cp "$ROOT/.env.example" "$ROOT/.env"
  echo "Created .env from .env.example — edit it before running."
fi

echo ""
echo "=== Ready! Start services: ==="
echo "  API:    cd apps/api && source .venv/bin/activate && uvicorn app.main:app --reload --port 8080"
echo "  Worker: cd apps/api && source .venv/bin/activate && python -m app.worker"
echo "  Web:    cd apps/web && npm run dev"
