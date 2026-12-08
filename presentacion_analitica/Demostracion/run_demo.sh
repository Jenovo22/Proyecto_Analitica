#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
VENV_DIR="$SCRIPT_DIR/.venv"
REQ_FILE="$SCRIPT_DIR/requirements.txt"

cd "$REPO_ROOT"

if [ ! -x "$VENV_DIR/bin/python" ]; then
  if command -v uv >/dev/null 2>&1; then
    uv venv --python 3.12 "$VENV_DIR"
    uv pip install --python "$VENV_DIR/bin/python" -r "$REQ_FILE"
  elif command -v python3.12 >/dev/null 2>&1; then
    python3.12 -m venv "$VENV_DIR"
    "$VENV_DIR/bin/python" -m pip install -r "$REQ_FILE"
  else
    echo "No se encontró uv ni python3.12. Abre $SCRIPT_DIR/index.html directo en el navegador (funciona sin servidor)." >&2
    exit 1
  fi
fi

export HOST="${HOST:-127.0.0.1}"
export PORT="${PORT:-8765}"
exec "$VENV_DIR/bin/python" "$SCRIPT_DIR/server.py"
