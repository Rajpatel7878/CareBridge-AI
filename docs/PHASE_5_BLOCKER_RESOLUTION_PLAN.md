# Phase 5 Blocker Resolution Plan - CareBridge AI

## Overview
This document lists all remaining technically actionable Phase 5 blockers, their root causes, implementation plans, and verification methods.

---

## 1. Redis-Backed Rate Limiting
- **Root Cause**: Current in-memory per-process rate limiter in `backend/app/api/auth.py` uses `_login_attempts: dict[str, deque]` — not shared across backend workers
- **Implementation Plan**:
  1. Install `redis` Python client: `.venv/Scripts/pip install redis`
  2. Create reusable rate-limiting abstraction in new file `backend/app/core/rate_limiter.py`
  3. Implement Redis-backed counter with exponential backoff and TTL
  4. Keep existing login limit of 5 attempts per 300 seconds (configurable via `AUTH_RATE_LIMIT_ATTEMPTS`, `AUTH_RATE_LIMIT_WINDOW_SECONDS`)
  5. Return HTTP 429 when limit exceeded with generic error message
  6. Add connection timeout and failure handling — production must fail safely
  7. Use atomic Redis INCR with PX for TTL to prevent race conditions
  8. Add dependency injection for clean testability (mock Redis for unit tests)
  9. Add configurable environment variables for Redis URL and rate limit settings
  10. Preserve existing per-IP rate limit behavior
- **Verification Method**:
  - Unit tests: Test with mocked Redis (allowed attempts, limit exceeded, window expiration, reset behavior, concurrent attempts, shared state across instances, Redis unavailable, production fail-safe)
  - Integration: Run pytest against actual Redis instance if available
- **Status**: NOT STARTED

## 2. Automatic Session Cleanup
- **Root Cause**: No background job or management command exists to purge expired sessions. `SessionRecord` model has `is_expired()` and `is_idle_expired()` but no cleanup mechanism
- **Implementation Plan**:
  1. Create management command `scripts/cleanup_sessions.py` that deletes expired sessions and revoked sessions older than retention period
  2. Make cleanup idempotent — can execute repeatedly without side effects
  3. Use efficient database query: `SessionRecord.expires_at < now AND SessionRecord.created_at < cutoff`
  4. Add structured logging: count of deleted sessions, no session tokens exposed
  5. Add error handling: database errors caught and logged, not propagated
  6. Support execution as scheduled command (cron compatible)
  7. Document production scheduling (e.g., via cron: `0 * * * * cd /opt/carebridge && venv/bin/python scripts/cleanup_sessions.py`)
- **Verification Method**:
  - Expired sessions removed/invalidated
  - Active sessions remain valid
  - Cleanup executes repeatedly (idempotent)
  - Database errors handled gracefully
  - Does not affect unrelated records
- **Status**: NOT STARTED

## 3. PostgreSQL Validation
- **Root Cause**: PostgreSQL not installed in development environment. Code uses standard SQLAlchemy types assumed compatible
- **Implementation Plan**:
  1. Check if Docker is available for isolated PostgreSQL test
  2. If Docker available: start PostgreSQL container, run `alembic upgrade head`, execute full auth workflow
  3. If Docker not available: document exact error, mark BLOCKED
  4. Verify: fresh database init, Alembic upgrade, registration, login, session creation, session restoration, logout, CSRF, RBAC, constraints, session cleanup
  5. Document PostgreSQL-specific differences from SQLite (JSON type, UUID type, TIMESTAMPTZ behavior)
- **Verification Method**:
  - Fresh database initialization
  - Alembic upgrade to head
  - Registration, login, session creation, session restoration
  - Logout and revocation
  - CSRF validation
  - RBAC enforcement
  - Unique and foreign-key constraints
  - Session cleanup verification
- **Status**: NOT STARTED (check Docker availability)

## 4. Nginx Validation
- **Root Cause**: Nginx not installed. Architecture documented as Browser → Nginx → React frontend / FastAPI backend
- **Implementation Plan**:
  1. Check if Nginx is available or can be installed
  2. If available: validate configuration, test proxy behavior, verify cookie forwarding, HttpOnly session cookie behavior, CSRF cookie behavior
  3. If not available: document blocker with exact configuration checks needed
  4. Preserve same-origin architecture — do not weaken cookie security or CSRF requirements
- **Verification Method**:
  - Frontend static file delivery
  - SPA fallback routing
  - API reverse proxy
  - Cookie forwarding
  - HttpOnly session cookie behavior
  - CSRF cookie behavior
  - Required request headers
  - API error forwarding
  - HTTPS configuration expectations
  - No exposure of backend secrets
  - No accidental caching of sensitive authenticated responses
- **Status**: NOT STARTED (check availability)

## 5. Browser E2E Testing
- **Root Cause**: No browser automation framework available. Playwright not installed.
- **Implementation Plan**:
  1. Install Playwright if compatible: `.venv/Scripts/pip install playwright` then `playwright install`
  2. Add real browser tests for: patient registration, doctor registration, successful login, failed login, page refresh and session restoration, patient/doctor dashboard access, unauthorized role navigation, logout, session expiration, CSRF failure, API unavailable
  3. Test through actual frontend and same-origin proxy where infrastructure permits
- **Verification Method**:
  - Patient registration through browser
  - Doctor registration per backend policy
  - Successful login
  - Failed login
  - Page refresh and session restoration
  - Patient dashboard access
  - Doctor dashboard access
  - Unauthorized role navigation
  - Logout
  - Session expiration
  - CSRF failure behavior
  - API unavailable behavior
- **Status**: NOT STARTED

## 6. Ruff Error Resolution
- **Root Cause**: 54 existing ruff errors across backend app code (B008: 22, F821: 6, I001: 5, F401: 2, F811: 1, etc.)
- **Implementation Plan**:
  1. Run `ruff check app/ --fix` to auto-fix 25 fixable errors
  2. Review remaining errors individually
  3. Fix genuine issues safely (organize imports, fix undefined names, remove unused imports)
  4. Do not disable rules globally or add broad noqa comments
  5. Re-run ruff to verify resolution
- **Verification Method**:
  - `ruff check app/` passes with 0 errors
  - Document any exceptions with justification
- **Status**: NOT STARTED

## 7. Missing Dependencies
- **Root Cause**: Redis client, PostgreSQL driver, Playwright not installed
- **Implementation Plan**:
  1. Install `redis` package for rate limiting
  2. Install `psycopg` or `asyncpg` for PostgreSQL if validation attempted
  3. Install `playwright` for E2E testing if attempted
- **Verification Method**:
  - `import redis` succeeds
  - `import psycopg` succeeds (or document alternative)
  - `playwright install` succeeds (or document alternative)
- **Status**: NOT STARTED

---
## Overall Plan Status
- **Redis-Backed Rate Limiting**: NOT STARTED
- **Session Cleanup**: NOT STARTED  
- **PostgreSQL Validation**: NOT STARTED (check Docker)
- **Nginx Validation**: NOT STARTED (check availability)
- **Browser E2E**: NOT STARTED
- **Ruff Errors**: NOT STARTED
- **Dependencies**: NOT STARTED

### Priority Order
1. Redis-backed rate limiting (production-critical shared state)
2. Session cleanup (database hygiene)
3. Ruff errors (code quality gate)
4. PostgreSQL validation (production database compatibility)
5. Nginx validation (production proxy)
6. Browser E2E (end-to-end confidence)