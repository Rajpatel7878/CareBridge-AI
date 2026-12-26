# PostgreSQL Authentication Validation - CareBridge AI

## Overview

This document describes the PostgreSQL authentication validation procedure for CareBridge AI. PostgreSQL is the canonical production database.

## Status

**BLOCKED** — PostgreSQL is not available in the current development environment. Compatibility is assumed based on standard SQLAlchemy usage.

## Code Compatibility Analysis

### SQLAlchemy Models

The following models use PostgreSQL-compatible types:

| Model | Primary Key | Timestamps | Notes |
|---|---|---|---|
| User | String(36) | DateTime(timezone=True) | Standard types |
| SessionRecord | Integer (autoincrement) | DateTime(timezone=True) | Standard types |
| DoctorProfile | String(36) | DateTime(timezone=True) | Standard types |
| PatientProfile | String(36) | DateTime(timezone=True) | Standard types |
| AuditEvent | String(36) | DateTime(timezone=True) | Uses JSON type |

### Migration Compatibility

- Initial migration: `38389878869f_initial_auth_schema.py`
- Uses standard SQL DDL (CREATE TABLE, constraints, indexes)
- No PostgreSQL-specific syntax in migration
- Foreign keys with `ON DELETE CASCADE` / `ON DELETE SET NULL`
- Unique constraints on email

### Potential PostgreSQL Considerations

1. **JSON type**: `AuditEvent.metadata_json` uses `sqlalchemy.types.JSON`. PostgreSQL has native JSON support; SQLAlchemy maps this correctly.
2. **UUID**: Currently using String(36) for UUIDs. Could use PostgreSQL UUID type but String works fine.
3. **Timezone-aware datetimes**: `DateTime(timezone=True)` maps to `TIMESTAMPTZ` in PostgreSQL. ✅
4. **Connection pooling**: Default pool settings should work with PostgreSQL.

## Validation Procedure (When PostgreSQL Is Available)

### Step 1: Fresh Database Creation

```bash
createdb carebridge
```

### Step 2: Migration Upgrade

```bash
cd backend
export DATABASE_URL="postgresql+psycopg://user:password@localhost:5432/carebridge"
.venv/Scripts/python -m alembic upgrade head
```

### Step 3: Existing Schema Upgrade

```bash
# If upgrading from a previous schema version
.venv/Scripts/python -m alembic upgrade head
```

### Step 4: Authentication Workflow

Run the full test suite against PostgreSQL:

```bash
ENVIRONMENT=testing DATABASE_URL="postgresql+psycopg://user:password@localhost:5432/carebridge" .venv/Scripts/python -m pytest
```

### Step 5: Session Creation and Revocation

Manual verification:
1. Register a new user
2. Verify session cookie is set
3. Call `/api/v1/auth/me` — should return user info
4. Call `/api/v1/auth/logout` — should revoke session
5. Call `/api/v1/auth/me` — should return 401

### Step 6: Constraint Enforcement

Verify:
- Duplicate email registration returns 409
- Invalid role returns 422
- Foreign key constraints enforced (delete user cascades to sessions, profiles)

## Exact Blocker

PostgreSQL server is not installed in the current development environment. No PostgreSQL client (`psql`) or server (`postgres`) binary is available. Cannot verify PostgreSQL compatibility without infrastructure.