#!/usr/bin/env bash
# Starts BOTH the backend and frontend with a single command.
# Press Ctrl+C once to stop both cleanly.
set -e

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

source venv/bin/activate

echo "Starting backend on http://127.0.0.1:8001 ..."
uvicorn backend.main:app --reload --port 8001 &
BACKEND_PID=$!

echo "Starting frontend on http://127.0.0.1:5501/updated.html ..."
(cd frontend && python3 -m http.server 5501) &
FRONTEND_PID=$!

cleanup() {
  echo ""
  echo "Stopping backend and frontend..."
  kill "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null
  wait "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null
  echo "Stopped."
}
trap cleanup INT TERM

echo ""
echo "Backend:  http://127.0.0.1:8001"
echo "Frontend: http://127.0.0.1:5501/updated.html"
echo "Press Ctrl+C to stop both."
echo ""

wait
