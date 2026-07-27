#!/usr/bin/env bash
# Starts the FastAPI backend alone (venv + uvicorn on port 8001).
set -e
cd "$(dirname "$0")/.."
source venv/bin/activate
uvicorn backend.main:app --reload --port 8001
