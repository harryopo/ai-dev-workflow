#!/usr/bin/env bash
# Cross-platform thin wrapper for tools/export.py (delegates to scripts/deploy_skill.py).
# Default is dry-run (no writes). Use --apply with --target-dir (or explicit --legacy-defaults).
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON:-python}"

exec "$PY" -B "$HERE/export.py" "$@"
