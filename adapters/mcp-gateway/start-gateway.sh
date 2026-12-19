#!/usr/bin/env bash
set -euo pipefail

PORT="${MCPJUNGLE_PORT:-8089}"
BACKGROUND=0
if [[ "${1:-}" == "--background" ]]; then
  BACKGROUND=1
fi

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN="${MCPJUNGLE_BIN:-$ROOT/bin/mcpjungle}"
DATA_DIR="${MCPJUNGLE_DATA_DIR:-$ROOT/data}"

if [[ ! -x "$BIN" ]]; then
  echo "MCPJungle binary not found or not executable at '$BIN'." >&2
  echo "Download an official release from https://github.com/mcpjungle/MCPJungle/releases or set MCPJUNGLE_BIN." >&2
  exit 1
fi

mkdir -p "$DATA_DIR"
DB_PATH="$DATA_DIR/mcpjungle.db"

if [[ "$BACKGROUND" -eq 1 ]]; then
  nohup "$BIN" start --host 127.0.0.1 --port "$PORT" --sqlite-db-path "$DB_PATH" \
    >"$DATA_DIR/mcpjungle.out.log" 2>"$DATA_DIR/mcpjungle.err.log" &
  echo "MCPJungle started in background (PID=$!, URL=http://127.0.0.1:$PORT/mcp)"
else
  exec "$BIN" start --host 127.0.0.1 --port "$PORT" --sqlite-db-path "$DB_PATH"
fi
