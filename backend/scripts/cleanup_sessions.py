"""Management command: purge expired and revoked sessions.

Usage:
    cd backend
    .venv/Scripts/python scripts/cleanup_sessions.py [--retention-days 7]

Scheduling (production, cron example):
    0 * * * * cd /opt/carebridge/backend && .venv/bin/python scripts/cleanup_sessions.py >> /var/log/carebridge/cleanup.log 2>&1
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("ENVIRONMENT", "production")

from app.core.database import SessionLocal
from app.services.session_cleanup import cleanup_expired_sessions


def main():
    parser = argparse.ArgumentParser(description="Purge expired/revoked sessions")
    parser.add_argument(
        "--retention-days",
        type=int,
        default=7,
        help="Retention days for revoked sessions",
    )
    args = parser.parse_args()

    db = SessionLocal()
    try:
        deleted = cleanup_expired_sessions(db, retention_days=args.retention_days)
        print(f"Deleted {deleted} expired/revoked sessions.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
