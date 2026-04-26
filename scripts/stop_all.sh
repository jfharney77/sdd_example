#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
PID_FILE="$PROJECT_ROOT/logs/pids"

stopped=0

# Kill from PID file if it exists
if [ -f "$PID_FILE" ]; then
  while IFS= read -r pid; do
    if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
      echo "Stopping PID $pid..."
      kill "$pid"
      stopped=$((stopped + 1))
    fi
  done < "$PID_FILE"
  rm -f "$PID_FILE"
fi

# Fall back to port-based killing if PID file was missing or stale
if lsof -ti:8000 > /dev/null 2>&1; then
  echo "Stopping process on port 8000 (FastAPI)..."
  kill $(lsof -ti:8000)
  stopped=$((stopped + 1))
fi

if lsof -ti:5173 > /dev/null 2>&1; then
  echo "Stopping process on port 5173 (Vite)..."
  kill $(lsof -ti:5173)
  stopped=$((stopped + 1))
fi

if [ "$stopped" -eq 0 ]; then
  echo "No running processes found."
else
  echo "Done."
fi
