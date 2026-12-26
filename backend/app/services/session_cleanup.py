"""Session cleanup service for CareBridge AI.

Provides a reusable, idempotent mechanism to purge expired and revoked sessions
from the database. Designed to be invoked from a management command or scheduled
job (cron) without introducing a task queue.
"""

import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models.session import SessionRecord

logger = logging.getLogger(__name__)


def cleanup_expired_sessions(
    db: Session,
    now: datetime | None = None,
    retention_days: int = 7,
) -> int:
    """Delete expired and old revoked sessions.

    - Deletes sessions whose absolute expiry is in the past (expires_at < now).
    - Deletes revoked sessions older than *retention_days* (revoked_at < now - retention_days).
    - Preserves all active (non-expired, non-revoked) sessions.
    - Idempotent: running repeatedly yields the same end state.
    - Returns the number of deleted rows.
    """
    if now is None:
        now = datetime.now(UTC)
    cutoff = now - timedelta(days=retention_days)

    try:
        # Delete expired sessions (absolute timeout exceeded)
        expired_stmt = delete(SessionRecord).where(
            SessionRecord.expires_at < now,
        )
        expired_result = db.execute(expired_stmt)

        # Delete old revoked sessions beyond retention period
        revoked_stmt = delete(SessionRecord).where(
            SessionRecord.revoked_at.isnot(None),
            SessionRecord.revoked_at < cutoff,
        )
        revoked_result = db.execute(revoked_stmt)

        db.commit()
        deleted = (expired_result.rowcount or 0) + (revoked_result.rowcount or 0)
        logger.info(
            "session_cleanup completed: deleted=%d expired+revoked (retention_days=%d)",
            deleted,
            retention_days,
        )
        return deleted
    except Exception as exc:
        db.rollback()
        logger.error("session_cleanup failed: %s", exc)
        raise
