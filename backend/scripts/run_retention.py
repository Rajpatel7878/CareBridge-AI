#!/usr/bin/env python3
"""Run one data-retention pass.

Dry-run is the default. Destructive mode requires:
  RETENTION_DRY_RUN=false
  RETENTION_DELETION_APPROVED=true
plus an explicit ``--apply`` flag. Without approval nothing is deleted.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.database import SessionLocal
from app.services.retention_service import run_retention


def main() -> int:
    parser = argparse.ArgumentParser(description="CareBridge data retention pass")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply deletions. Requires RETENTION_DRY_RUN=false and "
        "RETENTION_DELETION_APPROVED=true.",
    )
    args = parser.parse_args()

    db = SessionLocal()
    try:
        summary = run_retention(db, dry_run=not args.apply)
    finally:
        db.close()
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
