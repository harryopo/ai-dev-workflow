#!/usr/bin/env bash
# Thin wrapper for release_clean.py (cross-platform Python core, never edits source in place).
# All arguments are forwarded to release_clean.py so new flags (--source, --keep-evals, etc.) work directly.
# Usage:
#   release-clean.sh <skill_dir> --check
#   release-clean.sh --source <skill_dir> --export DIR [--force]
#   release-clean.sh --source <skill_dir> --archive OUT.skill [--force]
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON:-python}"

args=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --apply)
      echo "[WARN] --apply is accepted for compatibility only; release-clean never edits source in place. Use --export or --archive." >&2
      shift ;;
    --keep-memory)
      echo "[INFO] Source is never modified in place; .dev-memory.md is kept in source and excluded from release exports." >&2
      shift ;;
    *)
      args+=("$1")
      shift ;;
  esac
done

exec "$PY" -B "$HERE/release_clean.py" "${args[@]}"
