#!/usr/bin/env bash
# Thin wrapper for source_cleanup.py (single cross-platform implementation).
# Supports legacy syntax: source-cleanup.sh stage name --root DIR --yes
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON:-python}"

if [[ $# -lt 1 ]]; then
  "$PY" -B "$HERE/source_cleanup.py" --help
  exit 0
fi

exec "$PY" -B "$HERE/source_cleanup.py" "$@"
