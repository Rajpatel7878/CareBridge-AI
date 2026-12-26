# Session Cleanup Guide - CareBridge AI

## Overview

This document describes the session cleanup mechanism for CareBridge AI. Expired sessions are not automatically purged in the current implementation.

## Current State

### Session Expiration Logic

The `SessionRecord` model provides:

- `is_expired(now)` — checks if session exceeded absolute timeout
- `is_idle_expired(idle_minutes, now)` — checks if session exceeded idle timeout
- `revoke()` — marks session as revoked
- `refresh_activity()` — updates last activity timestamp

### Validation (Already Implemented)

`validate_session()` in `auth_service.py`:
- Checks if session is revoked → returns None
- Checks if session is expired → returns None
- Checks if session is idle-expired → returns None
- Refreshes activity on valid session

### Missing: Cleanup Mechanism

Expired sessions remain in the database indefinitely. A cleanup mechanism is needed to:
1. Delete expired sessions (where `expires_at < now`)
2. Delete revoked sessions older than a retention period
3. Not delete valid sessions

## Recommended Implementation

### Option 1: Management Command (Recommended for simplicity)

Create a script that can be run manually or via cron:

```python
# scripts/cleanup_sessions.py
from datetime import datetime, timezone, timedelta
from app.core.database import SessionLocal
from app.models.session import SessionRecord

def cleanup_expired_sessions(db, retention_days=7):
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=retention_days)
    
    # Delete sessions that are expired and older than retention period
    deleted = db.query(SessionRecord).filter(
        SessionRecord.expires_at < now,
        SessionRecord.created_at < cutoff,
    ).delete()
    db.commit()
    return deleted
```

### Option 2: Scheduled Job (Production)

For production, use a task scheduler (e.g., cron, APScheduler) to run cleanup periodically.

### Requirements

- **Cleanup must not delete valid sessions**: Only sessions where `expires_at < now` are eligible
- **Cleanup must be safe to run repeatedly**: Idempotent operation; running multiple times has no additional effect
- **Cleanup failures must be observable**: Log errors; return count of deleted sessions
- **Document scheduling and operational requirements**: See below

### Scheduling (Production)

Recommended: Run daily at low-traffic hours (e.g., 03:00 UTC).

```bash
# Cron example
0 3 * * * cd /app && python scripts/cleanup_sessions.py
```

### Operational Requirements

- Monitor cleanup job execution (logs, metrics)
- Alert if cleanup fails or takes too long
- Retention period configurable (default: 7 days after expiration)
- Backup database before running cleanup in production

### Tests (To Add)

- Verify cleanup deletes expired sessions
- Verify cleanup does not delete valid sessions
- Verify cleanup is idempotent (safe to run repeatedly)
- Verify cleanup handles empty database gracefully
- Verify cleanup handles database errors gracefully (rollback)