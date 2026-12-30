"""Management command: run time-based operational priority reassessment.

Usage:
    cd backend
    .venv/Scripts/python scripts/reassess_priorities.py
    .venv/Scripts/python scripts/reassess_priorities.py --loop --interval-seconds 300

Scheduling (production, cron example):
    */5 * * * * cd /opt/carebridge/backend && .venv/bin/python scripts/reassess_priorities.py >> /var/log/carebridge/priority.log 2>&1

The --loop mode is used by the optional Docker Compose scheduler service.
"""

import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("ENVIRONMENT", "production")

from app.core.database import SessionLocal
from app.services.operational_priority_service import scheduled_reassessment


def run_once() -> dict:
    db = SessionLocal()
    try:
        return scheduled_reassessment(db)
    finally:
        db.close()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Reassess time-based operational priorities"
    )
    parser.add_argument(
        "--loop",
        action="store_true",
        help="Run repeatedly until stopped",
    )
    parser.add_argument(
        "--interval-seconds",
        type=int,
        default=300,
        help="Seconds between runs in loop mode (default 300)",
    )
    args = parser.parse_args()
    interval = max(10, args.interval_seconds)

    if not args.loop:
        result = run_once()
        print(
            "Reassessed operational priorities: "
            f"patients={result['patients_evaluated']} "
            f"created={result['assessments_created']} "
            f"unchanged={result['unchanged']} "
            f"failed={result['failed']}"
        )
        return 0

    while True:
        try:
            result = run_once()
            print(
                "Reassessed operational priorities: "
                f"patients={result['patients_evaluated']} "
                f"created={result['assessments_created']} "
                f"unchanged={result['unchanged']} "
                f"failed={result['failed']}",
                flush=True,
            )
        except Exception as exc:  # noqa: BLE001 - scheduler must keep running
            print(
                f"Scheduled priority reassessment failed: {type(exc).__name__}",
                flush=True,
            )
        time.sleep(interval)


if __name__ == "__main__":
    raise SystemExit(main())
