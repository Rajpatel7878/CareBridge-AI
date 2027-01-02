# CareBridge AI — Final Bug Fix Report

**Date:** 2027-01-02

This report lists every code and configuration change made during the final audit. No commit, push or deployment was
performed.

## 1. Backend — PHI-aware logging

**Files:** `backend/app/utils/logging.py`, `backend/tests/test_phase20_security_privacy.py`

Root cause: previous `RedactFilter` only matched six simple patterns and did not cover structured fields, nested
payloads, exception tracebacks, auth tokens/cookies, names/addresses, MRN/DOB, or third-party loggers.

Changes:
- Added ordered redaction patterns: bearer/basic tokens, `key=value` and JSON secrets, `sk-`, `AIza`, GitHub, Slack,
  AWS keys, JWT, emails, US and Indian phone numbers, SSN, PAT/MRN/PID/UHID identifiers, DOB labels, 12+ digit IDs.
- Added recursive `redact_value` for dict/list/tuple/set/JSON strings and sensitive key matching.
- `RedactFilter` redacts `msg`, `args`, and extra record fields; `RedactingFormatter` redacts final text including
  tracebacks/stack traces.
- `configure_logging()` replaces handlers on root and uvicorn loggers and attaches redacting formatter/filter to
  existing third-party handlers (sqlalchemy, httpx, httpcore, google, redis).
- Added 12 logging tests including nested data, JSON, args/extra, exception traceback, and configured third-party
  logger output.

Verification: 37 new tests pass; full suites pass.

## 2. Patient export and deletion workflow

**Files added:**
- `backend/app/models/deletion_request.py`
- `backend/app/models/retention_hold.py`
- `backend/app/services/privacy_service.py`
- `backend/app/services/retention_service.py`
- `backend/alembic/versions/b8c9d0e1f2a3_phase_20_privacy_deletion_retention.py`
- `backend/scripts/run_retention.py`

**Files modified:**
- `backend/app/models/__init__.py`
- `backend/app/core/config.py` (retention settings)
- `backend/app/api/v1/endpoints/patients.py` (export + deletion request endpoints)
- `backend/app/api/v1/endpoints/admin.py` (admin deletion request list/approve/reject)

Behaviour:
- `GET /api/v1/patients/me/export?include_document_text=false`: patient-only; returns own account, profile, consents,
  report metadata, processing status, AI analyses, appointments, referrals, follow-ups, clinical notes, notifications,
  assignments, and own audit events. Stored binaries never exported. Extracted text excluded unless explicitly
  requested. Safe filename header, `nosniff`, `no-store`.
- `POST /api/v1/patients/me/deletion-requests`: patient-only, CSRF-protected; duplicate open requests return existing
  row (HTTP 200, `duplicate: true`).
- `GET /api/v1/patients/me/deletion-requests`: patient views own requests.
- `GET/POST /api/v1/admin/deletion-requests[...]`: admin-only, CSRF-protected; approve executes transactional
  deletion, rejects when active `RetentionHold` exists, removes stored files (failure rolls back DB, marks `failed`,
  writes `deletion.failed` audit), deletes clinical records, preserves audit events, preserves consent history
  (detached and marked withdrawn), deletes sessions, anonymises user account. Reject is terminal; re-review returns 409.
- Retention: dry-run by default; destructive pass requires `RETENTION_DRY_RUN=false` and
  `RETENTION_DELETION_APPROVED=true`; protects held patients/reports; AI analysis retention disabled when days = 0;
  failures recorded for retry; never deletes audit events or consent history; emits `retention.applied` audit event.

## 3. Backup and restore

**Files:** `backend/scripts/backup_db.py`, `backend/scripts/restore_db.py`,
`backend/app/services/backup_key_provider.py`, `backend/requirements.txt`

Changes:
- CBK1 payload is now `magic || nonce(12) || AES-256-GCM(gzip(pg_dump))`.
- Atomic backup write (`.partial` then replace), temp dump `0600`, backup dir `0700`, output `0600`, retention cleanup.
- Restore validates magic/length/authentication/decompression before calling `pg_restore --single-transaction --clean
  --if-exists`; requires `RESTORE_CONFIRM=yes`.
- Key provider interface: default `BACKUP_ENCRYPTION_KEY` (base64 32 bytes); Vault/AWS KMS/Azure Key Vault boundary
  classes fail closed (no invented credentials, no silent fallback).
- Added `cryptography` explicitly to `backend/requirements.txt`.

Verification: unit tests plus real isolated PostgreSQL backup/restore.

## 4. Frontend

**Files:** `frontend/eslint.config.js`, `frontend/.prettierignore`, `frontend/src/context/AuthContext.tsx`,
`frontend/src/pages/admin/AdminAssignmentsPage.tsx`, `frontend/src/pages/admin/AdminVerificationsPage.tsx`,
`frontend/package.json`, `frontend/package-lock.json`

- Added `@playwright/test@1.66.1`; smoke test now runs and passes (1/1).
- Resolved all project-owned ESLint warnings (0 errors, 0 warnings); ignored generated coverage/dist/test-results and
  e2e artifacts.
- No functional UI behaviour changed apart from `useCallback` stabilisation of load functions.

## 5. Infrastructure

**Files:** `infrastructure/nginx/production.conf`, `infrastructure/nginx/docker.conf`, `backend/Dockerfile`,
`frontend/Dockerfile`, `docker-compose.yml`, `docker-compose.prod.yml`, `.gitignore`

- Nginx unprivileged ports corrected (8080/8443 in production, 8080 dev); added `server_tokens off`, TLS session
  hardening, CSP/HSTS/Permissions-Policy, X-Forwarded-Host/Port, `/health` proxy, ACME challenge path.
- Compose: added one-shot `migrate` service; backend waits for migration completion; prod requires secrets; Redis auth;
  only 80/443 exposed via Nginx; non-root users; resource limits; `no-new-privileges`; `cap_drop: ALL`; tmpfs `/tmp`;
  retention destructive flags kept disabled.
- Dockerfiles: backend healthcheck + proxy headers; frontend builds and runs as non-root `node` user.
- `.gitignore`: ignore `/certs/`, `*.pem`, `*.key`.

## 6. Regression Coverage Added

`backend/tests/test_phase20_security_privacy.py` — **37 tests**:
- 14 log redaction category parameter cases (12 categories + 2 non-sensitive controls)
- structured nested redaction
- record arg/extra redaction
- configured root/third-party logger redaction
- exception traceback redaction
- key provider env validation; external providers fail closed
- backup roundtrip, nonce uniqueness, wrong key, corruption, bad magic, truncation
- real backup file write + retention + permissions (POSIX mode assertion)
- backup requires env/key
- restore confirmation/key/integrity/failure-before-restore/temp cleanup
- retention dry-run, approval block, apply + preservation, holds, AI opt-in, failure retry
- export auth/ownership/headers/isolation/text opt-in
- deletion request auth/CSRF/dedupe/list
- admin authorisation/CSRF/approval/anonymisation/audit/consent preservation/re-approval 409
- reject flow and legal-hold block
- storage failure recovery
- migration upgrade→downgrade→upgrade on SQLite
- non-patient export rejection

## 7. Before / After Status

| Area | Before | After |
|---|---|---|
| PHI logging | Regex-only, partial coverage | Layered, recursive, traceback-safe, tested |
| Export / deletion | Not implemented | Implemented, authorised, tested |
| Retention | Proposed only | Implemented, dry-run default, holds, retry, tested |
| Backup format | Docs said CBC; no gzip; no real test | AES-256-GCM CBK1; real isolated PG test passed |
| Key management | Env read inline | Provider interface with fail-closed external boundaries |
| Playwright smoke | Broken (`@playwright/test` missing) | Passes |
| ESLint warnings | 9 warnings (incl. generated files) | 0 errors, 0 warnings |
| Phase 20 docs | Stale/inaccurate | Reconciled to implementation and evidence |

## 8. Remaining Limitations

- Docker runtime and container behaviour not tested (Docker unavailable).
- Trusted production TLS/domain not tested; only local self-signed.
- Live Gemini not tested; mocked tests only.
- External secret managers not implemented beyond fail-closed interfaces.
- Legal/regulatory approvals outstanding; destructive production retention remains disabled.
- POSIX file permission assertions were skipped on Windows (no-op chmod semantics); ownership relies on container
  `user` configuration and POSIX deployment.
