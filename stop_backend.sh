#!/usr/bin/env bash
set -euo pipefail

pids=$(ss -ltnp "sport = :8000" | sed -n 's/.*pid=\([0-9]\+\).*/\1/p' | sort -u)
if [[ -z "${pids}" ]]; then
  echo "No backend process found on port 8000"
  exit 0
fi

kill ${pids} >/dev/null 2>&1 || true
sleep 0.5
for pid in ${pids}; do
  if ps -p "${pid}" >/dev/null 2>&1; then
    kill -9 "${pid}" >/dev/null 2>&1 || true
  fi
done

echo "Stopped backend process(es): ${pids}"
