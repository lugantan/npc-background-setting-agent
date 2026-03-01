#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${SCRIPT_DIR}"

existing_pids=$(ss -ltnp "sport = :8000" | sed -n 's/.*pid=\([0-9]\+\).*/\1/p' | sort -u)
if [[ -n "${existing_pids}" ]]; then
  echo "Port 8000 is already in use. Stopping existing process(es): ${existing_pids}"
  kill ${existing_pids} >/dev/null 2>&1 || true
  sleep 0.5
  for pid in ${existing_pids}; do
    if ps -p "${pid}" >/dev/null 2>&1; then
      kill -9 "${pid}" >/dev/null 2>&1 || true
    fi
  done
fi

if [[ "${BACKEND_RELOAD:-0}" == "1" ]]; then
  exec "${SCRIPT_DIR}/.venv/bin/uvicorn" backend.app.main:app --host 0.0.0.0 --port 8000 --reload
fi
exec "${SCRIPT_DIR}/.venv/bin/uvicorn" backend.app.main:app --host 0.0.0.0 --port 8000
