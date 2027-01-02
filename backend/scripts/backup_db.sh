#!/usr/bin/env bash
# Authenticated PostgreSQL backup wrapper for CareBridge AI.
set -euo pipefail
exec python3 "$(dirname "$0")/backup_db.py" "$@"