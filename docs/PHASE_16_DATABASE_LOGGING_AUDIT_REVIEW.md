# Phase 16 — Database, Logging and Audit Security Review

## Database

### Least-privilege database access

- **Config**: `DATABASE_URL` env var; default `sqlite:///./carebridge.db` (development). Production target: PostgreSQL via Docker compose.
- **Credentials**: Single database user (`postgres`/`postgres` in compose); no separate read-only or application-specific user. No least-privilege separation observed.
- **Risk**: Medium. Production deployment should use a dedicated application user with limited grants (SELECT/INSERT/UPDATE/DELETE on application tables only, no DDL or admin rights).

### Safe SQLAlchemy query construction

- **ORM usage**: All queries use SQLAlchemy ORM (`db.query(Model).filter(...)`) with parameterized filters. No raw SQL string interpolation observed in application code.
- **Raw execute**: `session_cleanup.py` uses `delete(SessionRecord).where(...)` (ORM-based); `database.py` executes `PRAGMA foreign_keys=ON` (SQLite-specific, no user input).
- **Risk**: Low. No SQL injection vector observed.

### Foreign-key constraints

- **SQLite**: Foreign keys enabled via `PRAGMA foreign_keys=ON` on connect (`database.py`).
- **PostgreSQL**: Constraints enforced by DB engine (verified in Phase 9/12).
- **Models**: All FKs declared with `ondelete="CASCADE"` or `ondelete="SET NULL"` (e.g., `MedicalReport.patient_id` → `patient_profiles.id` ON DELETE CASCADE; `uploaded_by` → `users.id` ON DELETE SET NULL).
- **Risk**: Low.

### Transaction integrity

- **Pattern**: `db.add()`, `db.flush()`, `db.commit()`, `db.rollback()` on exception. Used consistently in auth_service, document_processing, AI service.
- **Session management**: `get_db` dependency yields session and closes in `finally`. Test override uses `TestingSessionLocal` with `expire_on_commit=False`.
- **Risk**: Low.

### Migration safety

- **Tool**: Alembic with versioned migration files in `backend/alembic/versions/`.
- **Pattern**: `alembic upgrade head` run before app start in Docker compose. Migrations use `op.add_column`, `op.create_table`, etc.
- **Risk**: Low. No destructive migrations observed.

### Sensitive data exposure

- **Passwords**: Only `password_hash` (Argon2id) stored; never plaintext. Not returned in API responses (`user_to_response` excludes it).
- **Session tokens**: Only `token_hash` (SHA-256) stored; raw token never persisted.
- **CSRF tokens**: Only `csrf_token_hash` stored; raw token in cookie only.
- **AI API key**: Not stored in DB; env-only.
- **Medical reports**: Stored as files + metadata; extracted text in DB.
- **Risk**: Low for credentials; Medium for medical content (PHI) stored in DB without encryption at rest.

### Database connection configuration

- **SQLite (dev/test)**: `sqlite:///./carebridge.db` or `sqlite:///:memory:` (tests). `check_same_thread=False` for test engine.
- **PostgreSQL (prod)**: `postgresql+psycopg://postgres:postgres@postgres:5432/carebridge_test` (compose).
- **Echo**: `database_echo` env var (default false); if true, SQL queries logged to stdout (may include parameters in debug).
- **Risk**: Low. Production should disable echo and use SSL (`sslmode=require`).

### Database credentials

- **Compose**: Hardcoded `POSTGRES_PASSWORD: postgres` and `POSTGRES_USER: postgres`. Not suitable for production.
- **Risk**: High (deployment config). Requires secrets management.

### Production PostgreSQL configuration

- **Target**: PostgreSQL 17 (compose image `postgres:17-alpine`).
- **Not verified**: Docker runtime not available in this environment; PostgreSQL tests run only if `TEST_DATABASE_URL` is set.
- **Risk**: Medium (unverified).

### SQLite development limitations

- **Concurrency**: SQLite does not support concurrent writes well; single-writer lock.
- **Foreign keys**: Enabled via PRAGMA but not enforced by default in raw SQLite.
- **No encryption at rest**: SQLite file is plaintext.
- **Suitable for**: Development and testing only.

## Logging

### Log configuration

- **Module**: `backend/app/utils/logging.py` — `configure_logging()` uses `logging.basicConfig` with format `%(asctime)s %(levelname)s %(name)s %(message)s`, stream `sys.stdout`.
- **Level**: `LOG_LEVEL` env var (default `INFO`).
- **Access logs**: `uvicorn.access` set to same level.

### Sensitive data in logs

| Data | Status | Evidence |
|------|--------|----------|
| Passwords | Not logged | No password logging observed |
| Session tokens | Not logged | Tokens stored as hash; raw not logged |
| CSRF tokens | Not logged | Hashed in DB; raw in cookie only |
| API keys | Not logged | `logger` calls in provider do not include key |
| Full medical reports | Not logged | Document processing logs status, not content |
| Unnecessary patient identifiers | Partially | Failed login audit metadata includes email (F-04) |
| AI provider request payloads | Not logged | Provider calls do not log extracted text or response |

### Log redaction

- **Status**: No log redaction or filtering middleware observed. Logs are written to stdout in plain text.
- **Risk**: Medium. In production, logs should be shipped to a secure log aggregator with PII redaction.

### Log retention

- **Status**: No log rotation or retention policy observed. Container stdout logs persist as long as container runs.
- **Risk**: Medium.

## Audit

### Auditable sensitive operations

| Operation | Audited? | Evidence |
|-----------|----------|----------|
| Login success | Yes | `auth.login_success` |
| Login failure | Yes | `auth.login_failed` (includes email in metadata) |
| Logout | Yes | `auth.logout` |
| Registration | Yes | `auth.register` |
| Report upload | Yes | `report.processing_completed` / `report.processing_failed` |
| Document extraction | Yes | `report.extraction_requested` |
| AI analysis completed | Yes | `ai.analysis.completed` |
| AI analysis failed | Yes | `ai.analysis.failed` |
| Consent granted | Yes | `consent.granted` |
| Consent withdrawn | Yes | `consent.withdrawn` |
| Doctor verification | Yes | Admin endpoints (verify/reject) record audit |
| Patient assignment | Yes | Admin assignment endpoints record audit |
| Priority override | Yes | `operational_priorities` override endpoint records audit |
| Administrative actions | Yes | Admin endpoints record audit |

### Audit history protection

- **Storage**: `AuditEvent` model in `audit_events` table.
- **Access**: No public endpoint observed for reading audit events; admin-only via internal service.
- **Mutability**: No update/delete endpoints for audit events observed. `record_audit` only inserts.
- **Risk**: Low. Audit history appears append-only in application code. Database-level protection (read-only user, append-only table) not configured.

### Audit metadata PII

- **Issue**: `auth.login_failed` audit event includes `metadata={"email": payload.email}`. This stores the attempted email in audit history.
- **Risk**: Low/Medium. Email is PII; failed login attempts could be used to enumerate accounts. Audit logs may be broadly accessible to admins.
- **Recommendation**: Consider omitting or hashing the email in failed-login audit metadata. Requires product decision.

## Summary

| Area | Status | Risk |
|------|--------|------|
| SQL injection | Not observed | Low |
| Foreign keys | Enabled | Low |
| Transaction integrity | Implemented | Low |
| Migration safety | Alembic-based | Low |
| Credential exposure in DB | None (hashed) | Low |
| PHI in DB | Yes (reports, extractions) | Medium |
| Encryption at rest | Not configured | Medium |
| Least-privilege DB user | Not configured | Medium |
| Log PII | Partial (email on failed login) | Low/Medium |
| Log retention | Not configured | Medium |
| Audit coverage | Comprehensive | Low |
| Audit mutability | Append-only (app level) | Low |
| Audit history access | Admin only | Low |

## Recommendations

1. **Immediate**: Keep audit logging; do not remove events. ✅
2. **Short-term**: Add PII redaction to audit metadata (omit email on failed login) or hash it. Evaluate log retention policy.
3. **Medium-term**: Configure a dedicated application DB user with least privilege; enable SSL for PostgreSQL connections (`sslmode=require`).
4. **Long-term**: Implement encryption at rest for PHI (PostgreSQL TDE or application-level encryption); define log retention and rotation.