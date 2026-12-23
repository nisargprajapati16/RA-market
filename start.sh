#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"

if [ ! -d ".venv" ]; then
  echo "Creating Python virtual environment..."
  python3 -m venv .venv
  .venv/bin/pip install -r requirements.txt
fi

if [ ! -d "frontend/dist" ]; then
  echo "Building frontend UI..."
  (cd frontend && npm install && npm run build)
fi

echo ""
echo "=========================================================="
echo "  RA-Market 8-Agent Pre-Market Options Desk"
echo "  Open in browser: http://127.0.0.1:8000"
echo "=========================================================="
echo ""
exec .venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port 8000
