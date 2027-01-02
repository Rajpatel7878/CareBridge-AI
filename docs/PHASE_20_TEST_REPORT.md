# Phase 20 Test Report — CareBridge AI (Reconciled)

**Date:** 2027-01-02
**Evidence source:** This session's execution. Full commands and outputs: `FINAL_TEST_EVIDENCE_REPORT.md`.

## 1. Backend Tests

| Suite | Command | Result |
|---|---|---|
| SQLite in-memory | `cd backend && .venv/Scripts/python.exe -m pytest -q` | **301 passed, 4 skipped, 4 warnings** (171.50s), exit 0 |
| PostgreSQL 17 (isolated `carebridge_final_tests`, port 55432) | `TEST_DATABASE_URL="postgresql+psycopg://postgres@127.0.0.1:55432/carebridge_final_tests" ENVIRONMENT=testing .venv/Scripts/python.exe -m pytest -q` | **304 passed, 4 warnings** (360.46s), exit 0 |
| New Phase 20 tests | `pytest tests/test_phase20_security_privacy.py -q` | **37 passed** |
| Added logging test on PostgreSQL | targeted pytest with `TEST_DATABASE_URL` | **1 passed** |

### Skipped tests (4, SQLite only)
PostgreSQL-specific tests skipped without `TEST_DATABASE_URL`; all 4 executed and passed in the PostgreSQL run:
`test_postgres_multiple_analyses_and_relationships`, `test_postgres_consent_history_withdrawal_and_regrant`,
`test_postgres_constraints_indexes_and_cascade`, `test_postgres_rollback_and_persistence`.

### Warnings (4, pre-existing)
FastAPI `on_event` startup/shutdown deprecation warnings only.

## 2. Frontend Tests and Gates

| Check | Result |
|---|---|
| `npm run test -- --run` | 8 files, **77 passed** |
| `npm run lint` | **0 errors, 0 warnings** |
| `npx tsc --noEmit` | no errors |
| `npm run format` | all matched files formatted |
| `npm run build` | success |
| `npm audit` | 0 vulnerabilities |

## 3. Backend Lint / Format

- `ruff check .` → All checks passed.
- `ruff format --check .` → 116 files already formatted.

## 4. End-to-End (Playwright, isolated same-origin stack)

| Test | Result |
|---|---|
| Smoke (`npx playwright test`) | **1/1 passed** |
| Phase 12 browser script | **27/27 passed** (upload, extraction, AI consent/withdrawal, simulated label, doctor review, CSRF, cross-patient rejection, no key exposure) |
| Phase 14 population health script (fresh seeded DB) | **28/28 passed** |
| Phase 15 workflow script (fresh seeded DB) | **28/28 passed** |

Phase 14/15 require a fresh DB with only `seed_phase14.py`; adding data from other scripts changes expected counts.
Phase 13 visual capture was not rerun because its dedicated priority seed dataset is not present.

## 5. Migrations

- SQLite: existing clean upgrade test passes; new upgrade→downgrade→upgrade test passes.
- PostgreSQL 17: `alembic upgrade head` → `current` = `b8c9d0e1f2a3 (head)` → `downgrade a7b8c9d0e1f2` → `upgrade head`
  → `current` = `b8c9d0e1f2a3 (head)`; `deletion_requests` and `retention_holds` present. Exit 0.

## 6. Backup / Restore (real isolated PostgreSQL)

- Backup created: `carebridge_20270101_192636.dump.gz.enc` (CBK1, AES-256-GCM).
- Wrong key restore: `Restore failed: backup authentication failed: incorrect key or modified data`.
- Valid restore: `Restore completed successfully.`
- Comparison: 21 tables, 23 rows, indexes and constraints equal between source and restored DB. **PASS**.

## 7. Nginx / TLS

- `nginx -t` production config (ports/cert paths/hostnames remapped locally): successful, exit 0.
- `nginx -t` dev config: successful, exit 0.
- Local self-signed live test: HTTP 301 redirect; TLS 1.2 and TLS 1.3 handshakes succeeded; security headers present.
- Trusted production TLS: **not tested (BLOCKED EXTERNALLY)**.

## 8. Security Scans

- Gitleaks 8.30.1: no leaks in scanned source paths (`backend/app`, scripts, alembic, tests, `frontend/src`, `frontend/e2e`,
  `infrastructure`, `docs`, `.github`, Dockerfiles, requirements, compose files, `.env.example`).
- Trivy: `frontend/package-lock.json` 0 vulnerabilities; pinned backend pip freeze 0 vulnerabilities.
- Container image scans: not run (Docker unavailable).

## 9. Environment Limitations

- Docker is not installed: no `docker compose config`, image build, runtime container, or image scan.
- No trusted domain/certificate.
- No authorized live Gemini key.
- Phase 13 dedicated visual seed absent.

## 10. Conclusion

All executable automated checks pass. Infrastructure runtime items (Docker, trusted TLS, image scans) and live Gemini
remain externally blocked and are not claimed as verified.
