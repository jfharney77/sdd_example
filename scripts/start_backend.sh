#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
BACKEND_DIR="$PROJECT_ROOT/backend"

cd "$BACKEND_DIR"

# Create virtualenv if missing
if [ ! -d ".venv" ]; then
  echo "Creating virtual environment..."
  python3 -m venv .venv
fi

# Activate (cross-platform)
if [ -f ".venv/Scripts/activate" ]; then
  source .venv/Scripts/activate
else
  source .venv/bin/activate
fi

# Install dependencies
if [ -f "requirements.txt" ]; then
  echo "Installing requirements..."
  pip install -r requirements.txt -q
elif [ -f "pyproject.toml" ]; then
  echo "Installing package..."
  pip install -e . -q
fi

# Bootstrap .env
if [ ! -f ".env" ] && [ -f ".env.example" ]; then
  cp .env.example .env
  echo "⚠  Created backend/.env from .env.example — review it before continuing."
fi

echo "Starting FastAPI on http://localhost:8000"
uvicorn main:app --reload --host 0.0.0.0 --port 8000
