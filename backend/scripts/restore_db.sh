#!/usr/bin/env bash
# Authenticated PostgreSQL restore wrapper for CareBridge AI.
set -euo pipefail
exec python3 "$(dirname "$0")/restore_db.py" "$@"