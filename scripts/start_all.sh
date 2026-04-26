#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
LOGS_DIR="$PROJECT_ROOT/logs"

mkdir -p "$LOGS_DIR"

PID_FILE="$LOGS_DIR/pids"
BACKEND_PID=""
FRONTEND_PID=""

cleanup() {
  echo ""
  echo "Stopping..."
  if [ -n "$BACKEND_PID" ] && kill -0 "$BACKEND_PID" 2>/dev/null; then
    kill "$BACKEND_PID"
  fi
  if [ -n "$FRONTEND_PID" ] && kill -0 "$FRONTEND_PID" 2>/dev/null; then
    kill "$FRONTEND_PID"
  fi
  rm -f "$PID_FILE"
  exit 0
}

trap cleanup SIGINT SIGTERM

echo "Starting backend (logs → logs/backend.log)..."
bash "$SCRIPT_DIR/start_backend.sh" > "$LOGS_DIR/backend.log" 2>&1 &
BACKEND_PID=$!

sleep 2

if ! kill -0 "$BACKEND_PID" 2>/dev/null; then
  echo "Backend failed to start. Check logs/backend.log for details."
  exit 1
fi

echo "Starting frontend (logs → logs/frontend.log)..."
bash "$SCRIPT_DIR/start_frontend.sh" > "$LOGS_DIR/frontend.log" 2>&1 &
FRONTEND_PID=$!

echo "$BACKEND_PID" > "$PID_FILE"
echo "$FRONTEND_PID" >> "$PID_FILE"

echo "Backend  running (PID $BACKEND_PID)"
echo "Frontend running (PID $FRONTEND_PID)"
echo ""
echo "Logs: logs/backend.log  |  logs/frontend.log"
echo "Stop: ./scripts/stop_all.sh  or  Ctrl-C"
echo ""

# Wait for both — exit when either dies
wait
