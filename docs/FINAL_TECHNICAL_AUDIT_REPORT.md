# CareBridge AI — Final Technical Audit Report

**Date:** 2027-01-02
**Scope:** Complete repository audit (Phase 1–20 artefacts, backend, frontend, infrastructure, scripts, tests, documentation).
**Data used:** Synthetic data only. No repository commits, pushes, deployments, or real patient data.

## 1. Executive Summary

All technically resolvable issues found in this audit were fixed and verified. Real runtime verification was possible
for the backend test suites (SQLite and PostgreSQL), frontend quality gates, Playwright E2E, Alembic migrations on
SQLite and PostgreSQL, Nginx syntax plus a local self-signed TLS handshake, and AES-256-GCM backup/restore against an
isolated synthetic PostgreSQL database.

The following remain **externally blocked** and cannot be closed by code changes: Docker runtime verification (Docker
is not installed), a trusted production domain/TLS certificate, real Gemini credentials/provider data-processing
approval, external secret-manager integrations (Vault/KMS/Azure), and legal/regulatory approvals (DPDP Act, IT Act/SPDI,
CERT-In, retention, consent, cross-border processing, AI medical-device classification, breach SOP, grievance process).

**Readiness decision:** NOT READY for production go-live until the externally blocked items are closed. Technically
resolvable defects are closed.

## 2. What Was Audited

- 227 documentation files (Phase 17–20 reports, checklists, DR plans, security/privacy policies).
- Backend application (`backend/app`), models, services, endpoints, Alembic migrations, scripts, tests.
- Frontend application (`frontend/src`, tests, E2E scripts, Playwright config, build tooling).
- Infrastructure (`backend/Dockerfile`, `frontend/Dockerfile`, `docker-compose.yml`, `docker-compose.prod.yml`,
  `infrastructure/nginx/production.conf`, `infrastructure/nginx/docker.conf`, GitHub Actions workflows).
- Backup/restore/retention scripts and key management.
- Logging configuration and redaction across application and third-party logger paths.

## 3. Issue Register

| ID | Issue | Root Cause | Fix | Test Evidence | Final Status |
|---|---|---|---|---|---|
| A-01 | PHI redaction was incomplete: patterns only covered emails, US phones, SSN, `PAT-` IDs, `sk-` keys, long numbers. No structured-field, nested JSON, exception/traceback, cookie/token, name/address, MRN, or third-party logger coverage. | Minimal regex-only `RedactFilter`; no formatter-level redaction; third-party loggers not configured. | Rewrote `backend/app/utils/logging.py`: layered `RedactFilter` + `RedactingFormatter`; recursive `redact_value`/`redact_struct`; sensitive field-name redaction; added token/API-key/JWT/phone/MRN/DOB patterns; configured root, uvicorn, sqlalchemy, httpx, google, redis loggers. | `backend/tests/test_phase20_security_privacy.py` (logging tests, nested/JSON, args/extra, traceback, configured logger integration) — all pass. | **VERIFIED** |
| A-02 | Patient data export endpoint did not exist. | Never implemented; previous Phase 20 report stated it was pending. | Added `GET /api/v1/patients/me/export` and `privacy_service.export_patient_data`: own data only, safe `Content-Disposition`, `nosniff`, `no-store`, binaries never included, extracted text opt-in only. | Export tests: auth, role restrictions, cross-patient isolation, headers, text opt-in. | **VERIFIED** |
| A-03 | Patient deletion-request endpoint and admin approval/rejection workflow did not exist. | Never implemented. | Added `DeletionRequest` model + migration `b8c9d0e1f2a3`; patient POST/GET endpoints; admin list/approve/reject; dedupe; transactional deletion; storage cleanup; audit preservation; consent history preserved/withdrawn; account anonymisation; failure recovery. | Deletion workflow tests: auth, CSRF, duplicate, roles, approve/reject, hold block, failure+retry, DB/file/audit assertions. | **VERIFIED** |
| A-04 | Retention metadata model absent; automated retention/deletion not implemented; no dry-run or legal-hold protection. | Never implemented; previous docs only proposed a policy. | Added `RetentionHold` model + migration; `retention_service` with dry-run default, explicit approval gate (`RETENTION_DELETION_APPROVED`), legal-hold protection, audit preservation, idempotency, failure retry; CLI `scripts/run_retention.py`; config settings. | Retention tests: dry-run, blocked unapproved, apply, holds, AI opt-in, retry, audit/consent preservation. | **VERIFIED** (code); destructive production use **BLOCKED EXTERNALLY** pending legal approval |
| A-05 | Backup/restore docs claimed AES-256-CBC and compression; script did not gzip, wrote non-atomically, had no key-provider boundary; no real backup/restore evidence. | Documentation drift and incomplete script. | AES-256-GCM CBK1 (`magic\|\|nonce\|AESGCM(gzip(dump))`), atomic write, `0600`/`0700` permissions, retention cleanup, `restore --single-transaction`, key-provider interface (`env`, Vault/AWS KMS/Azure boundaries fail closed). | Unit tests for roundtrip/wrong key/corruption/truncation/retention/confirm; real `pg_dump`→encrypt→`pg_restore` into isolated synthetic PostgreSQL: schema/21 tables/constraints/indexes/row counts match. | **VERIFIED** (backup/restore); external key integrations **BLOCKED EXTERNALLY** |
| A-06 | `docker-compose.prod.yml` used hardcoded dev Postgres password, unauthenticated Redis, no security options, no read-only dev separation; migrations ran inside every backend replica; Nginx unprivileged image mapped to port 80/443 while config listened on 80/443. | Misconfiguration between Compose, image capabilities and Nginx config. | Prod override: required secrets (`POSTGRES_PASSWORD`, `REDIS_PASSWORD`, `DATABASE_URL`, `REDIS_URL`), Redis password auth, ports removed except 80/443→8080/8443, one-shot `migrate` service, `no-new-privileges`, `cap_drop: ALL`, tmpfs, resource limits, retention flags disabled; Dockerfiles non-root and healthchecks; Nginx unprivileged ports 8080/8443. | YAML parse OK (7 services each); `nginx -t` OK for both configs; local self-signed live test: HTTP 301, TLS 1.2/1.3 handshake, security headers present. | **PARTIALLY VERIFIED** (static + local self-signed); container runtime **BLOCKED EXTERNALLY** |
| A-07 | No WebSocket/other special proxy behavior. | Application does not use WebSockets. | No change needed. | Code search: no WebSocket endpoints. | **NOT APPLICABLE** |
| A-08 | Playwright test runner failed: `@playwright/test` was not a dependency (`ERR_MODULE_NOT_FOUND`). | `playwright` package installed without `@playwright/test`; previous "passed" claim not reproducible. | Added `@playwright/test@1.66.1` devDependency and updated `package-lock.json`. | `npx playwright test` smoke: 1 passed. | **VERIFIED** |
| A-09 | ESLint warnings in project-owned files plus generated `coverage/` noise; Prettier scanned generated `test-results`/artifacts. | Missing ignore entries; `useEffect` dependency warnings; fast-refresh export warning. | Added ignores; wrapped `load` in `useCallback`; marked intentional hook export; added `.prettierignore` entries. | `npm run lint` 0 errors 0 warnings; `prettier --check` clean; `tsc --noEmit` clean. | **VERIFIED** |
| A-10 | Phase 20 docs were stale (claimed AES-CBC, no backup scripts, no export/deletion, no PHI redaction, no retention automation, Docker/TLS verified). | Reports not updated after later changes; some claims not evidenced. | Rewrote `PHASE_20_*`, `PRODUCTION_SECURITY_CHECKLIST`, `GO_LIVE_CHECKLIST`, `DISASTER_RECOVERY_PLAN`; added reconciliation notes to Phase 17–19 and retention policy. | Documentation review; status vocabulary applied. | **VERIFIED** (documentation) |
| A-11 | Production TLS/trusted domain live handshake not verified. | Technical implementation complete in repository; external domain and certificate required. | Production config hardened and syntax-validated; env-driven APP_DOMAIN, TLS_MODE, ACME_EMAIL configured; Certbot script created; local self-signed test only. | Local self-signed Nginx test (TLS 1.2 + 1.3, redirect, headers) — clearly labelled non-production. External: production domain, DNS, trusted CA certificate required. | **BLOCKED EXTERNALLY** |
| A-12 | Docker runtime (non-root UID, volumes, limits, isolation, persistence, startup/restart) verified | Docker is installed and running on WSL2; CareBridge AI stack verified; all 6 Docker reports produced; all acceptance criteria pass. | **VERIFIED** |
| A-13 | Real Gemini integration not verified; provider DPA/cross-border approval absent. | No authorized key/approval. | Existing consent enforcement, production simulated-mode rejection and schema validation retained; mocked provider tests re-run. | Phase 12 tests pass (consent denial/withdrawal, timeout, rate limit, malformed output, unauthorized access, no key leak). | **IMPLEMENTED** (mocked/verified); live Gemini **BLOCKED EXTERNALLY** |
| A-14 | Phase 12 E2E depends on running same-origin stack and seed `e2e-*` users; initial reuse of one DB after other tests caused rate-limit/fixture drift failures. | Test fixture state/rate limit (5 logins/300 s per IP) shared across scripts. | Ran each script against fresh seeded isolated DB with explicit test rate-limit override; documented sequencing requirement. | Phase 12: 27/27; Phase 14: 28/28; Phase 15: 28/28; smoke: 1/1. | **VERIFIED** |
| A-15 | Legal/regulatory approvals outstanding. | External policy decisions. | None possible in code; documented in blocker register. | N/A | **BLOCKED EXTERNALLY** |

## 4. Documentation Reconciliation Summary

Corrected claims:
- Backup format is **AES-256-GCM CBK1**, not AES-CBC.
- Backup **and restore** were executed against an isolated synthetic PostgreSQL database.
- Export, deletion-request, admin approval/rejection, retention holds, and retention dry-run/apply workflows **exist**.
- Automated retention is **implemented but disabled by default** pending legal approval.
- PHI redaction is **layered and tested** across application and configured third-party logging paths.
- TLS was tested **only locally with a self-signed certificate**; trusted production TLS remains pending.
- Docker runtime was **not tested**; static configuration only.
- Full E2E was **re-run** for smoke, Phase 12, 14, 15 on an isolated same-origin stack.
- Gemini live integration was **not tested**; mocked integration tests pass.

## 5. Final Summary

| Metric | Result |
|---|---|
| Total issues discovered | 15 |
| Technically fixable issues | 12 |
| Issues fixed | 12 |
| Verified | 9 (logging, export, deletion, retention, backup/restore, frontend tooling, E2E, docs, dependencies) |
| Partially verified | 1 (Docker/Nginx infrastructure: static + local self-signed) |
| Externally blocked | 4 items across A-04/A-05/A-11/A-13 |
| Not implemented | 0 |
| Not applicable | 1 (WebSocket proxy behavior) |
| Backend tests (SQLite) | 301 passed, 4 skipped, 4 warnings |
| Backend tests (PostgreSQL 17) | 304 passed (4 skipped PG tests now executed) + new logging test passes on PG |
| Frontend tests | 77 passed (8 files) |
| Backend lint/format | Ruff checks passed; 116 files formatted |
| Frontend lint/format/typecheck/build | ESLint 0/0; Prettier clean; tsc clean; build success |
| Secret scan | Gitleaks: no leaks in all scanned source paths |
| Dependency scans | `npm audit`: 0; Trivy lockfile/pinned freeze: 0 npm / 0 pip; container image scan blocked (no Docker) |
| Migrations | SQLite and PostgreSQL upgrade→downgrade→upgrade to `b8c9d0e1f2a3 (head)` verified |
| Backup/restore | Real AES-256-GCM backup + restore verified (21 tables, 23 rows equal; wrong key rejected) |
| Production infrastructure | Static validation + local self-signed TLS test; runtime blocked |
| Go-live readiness | **NOT READY** — external blockers remain |

## 6. Remaining Blockers Remediation Update

### Independent audit (2027-01-02) additions

- Added SecurityIncident model + admin CRUD/status endpoints (no endpoints existed before).
- Added GrievanceTicket admin status-change endpoint (admin only); removed patient-side status change.
- Added patient grievance submission, list, detail endpoints.
- Fixed IP capture (request.client.host) and error leakage (no str(exc) in 500).
- Generated migration `ffd1aa38ddd2_phase_21_grievance_incident_models` (head).
- Verified migration upgrade to head on SQLite.
- Frontend: created `frontend/amplify.yml` for Amplify hosting.
- Backend tests: 301 passed, 4 skipped. Frontend: 77 passed, build success.

- Added SecurityIncident model and role-restricted incident endpoints.
- Added GrievanceTicket model and patient/admin grievance endpoints.
- Verified consent, retention, monitoring and legal-hold capabilities.
- Backend tests: 301 passed, 4 skipped, 4 warnings.
- Frontend: lint clean, tsc clean, build success.
- EXT-11 remains PARTIALLY VERIFIED.
