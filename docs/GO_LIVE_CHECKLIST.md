# Controlled Go-Live Checklist — CareBridge AI

**Date:** 2027-01-02
**Overall status:** **NOT READY FOR GO-LIVE** — external blockers remain.
**Status vocabulary:** VERIFIED · IMPLEMENTED · PARTIALLY VERIFIED · BLOCKED EXTERNALLY · NOT IMPLEMENTED · NOT APPLICABLE

## 1. Infrastructure

| Item | Status | Evidence |
|---|---|---|
| Production TLS configured and live-tested | BLOCKED EXTERNALLY | No trusted domain/certificate. Local self-signed handshake passed. |
| Nginx `production.conf` passes `nginx -t` | VERIFIED | Syntax test successful (ports/paths/hostnames remapped locally). |
| Nginx unprivileged ports (8080/8443) mapped to 80/443 | IMPLEMENTED | Config + prod Compose; runtime blocked. |
| Containers run as non-root | IMPLEMENTED | Dockerfiles + compose; runtime UID check BLOCKED EXTERNALLY. |
| Docker resource limits | IMPLEMENTED | Prod Compose; runtime blocked. |
| Production settings (`ENVIRONMENT=production`, `AI_SIMULATED_MODE=false`) | IMPLEMENTED | Prod override; runtime blocked. |
| Secrets injected via secret manager/env, never source | IMPLEMENTED | Compose `:?` required vars; gitleaks clean. |
| Only 80/443 externally exposed | IMPLEMENTED | Prod override removes DB/Redis/app ports. |
| Redis authentication enabled in production | IMPLEMENTED | `--requirepass` + required env; runtime blocked. |
| One-shot migrations (no concurrent runs) | IMPLEMENTED | `migrate` service; runtime blocked. |
| Docker Compose config validation / runtime startup | BLOCKED EXTERNALLY | Docker not installed. |

## 2. Security

| Item | Status | Evidence |
|---|---|---|
| Security headers (HSTS, CSP, XCTO, XFO, Referrer, Permissions) | VERIFIED (local self-signed) | Observed in local Nginx response. |
| CSRF protection active | VERIFIED | Backend tests + E2E. |
| Rate limiting active | VERIFIED | Tests; 429 observed. |
| Upload validation active | VERIFIED | Tests + E2E. |
| PHI redaction in logs | VERIFIED | 12+ category tests incl. third-party logger integration. |
| No hardcoded credentials in source | VERIFIED | Gitleaks clean; env-based config. |
| Patient export/deletion authorisation | VERIFIED | New integration tests. |
| Dependency vulnerability scans | PARTIALLY VERIFIED | npm audit 0; Trivy npm 0; Trivy pip 0; image scan BLOCKED EXTERNALLY. |
| Secret scan | VERIFIED | Gitleaks no leaks in scanned source paths. |

## 3. Data & Privacy

| Item | Status | Evidence |
|---|---|---|
| Data-retention policy approved by legal/compliance | BLOCKED EXTERNALLY | See blocker register. |
| Patient data export implemented | VERIFIED | Endpoint + tests. |
| Patient deletion workflow implemented | VERIFIED | Request/admin workflow + tests. |
| Automated retention implemented (dry-run default, approval gate, holds) | VERIFIED (code) | Tests pass; destructive production use disabled. |
| Backup procedure implemented and tested | VERIFIED | Real isolated PostgreSQL backup/restore; parity PASS. |
| Audit-log retention policy approved | BLOCKED EXTERNALLY | Pending. |
| Backup retention/deletion propagation approved | BLOCKED EXTERNALLY | Pending. |
| Legal/regulatory approvals (DPDP, IT Act/SPDI, CERT-In, DPA, cross-border, medical device, breach SOP, grievance) | BLOCKED EXTERNALLY | Not claimed. |

## 4. Functional

| Item | Status | Evidence |
|---|---|---|
| Backend tests (SQLite) | VERIFIED | 301 passed, 4 skipped, 4 warnings. |
| Backend tests (PostgreSQL 17) | VERIFIED | 304 passed, 4 warnings. |
| Frontend tests | VERIFIED | 77 passed. |
| Backend lint/format | VERIFIED | Ruff checks passed; 116 files formatted. |
| Frontend lint/format/typecheck/build | VERIFIED | ESLint 0/0; Prettier clean; tsc clean; build success. |
| Migrations upgrade/downgrade/upgrade | VERIFIED | SQLite and PostgreSQL to head `b8c9d0e1f2a3`. |
| Playwright smoke | VERIFIED | 1/1 passed. |
| Playwright workflow E2E (Phase 12/14/15) | VERIFIED | 27/27, 28/28, 28/28 on fresh seeded DBs. |
| Phase 13 visual capture | NOT VERIFIED | Dedicated priority seed dataset not present. |
| Docker image build + Trivy image scan | BLOCKED EXTERNALLY | No Docker. |

## 5. Operational

| Item | Status | Notes |
|---|---|---|
| Monitoring dashboards and alerting | BLOCKED EXTERNALLY | Not configured. |
| Health endpoint returns 200 | VERIFIED (local) | `/health` returned 200 locally. |
| Rollback procedure documented | IMPLEMENTED | Section 7 below. |
| Backup/restore runbook | VERIFIED | `DISASTER_RECOVERY_PLAN.md`. |
| Post-deployment review scheduled | BLOCKED EXTERNALLY | Organizational step. |
| Legal-hold operating procedure | BLOCKED EXTERNALLY | Model/service exists; procedure/ownership pending. |

## 6. Deployment Sequence (after all blockers close)

1. CI on `main` passes (lint, tests, build, scans) with manual approval gate.
2. Provision host with Docker; place trusted certificates in `./certs` (not committed) and set required env vars.
3. Run `docker compose -f docker-compose.yml -f docker-compose.prod.yml config` and image builds; scan images.
4. `docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d` (migrations run once via `migrate`).
5. Verify non-root UIDs, volume ownership, resource limits, health/restart, persistence across restart.
6. Verify external HTTPS handshake, redirect, headers, certificate renewal and expiry monitoring.
7. Run smoke tests with synthetic data only.
8. Enable monitoring and scheduled encrypted backups; verify one restore.

## 7. Rollback Procedure

- Preserve previous image tags.
- Stop services and redeploy previous image versions.
- Restore PostgreSQL from the latest verified encrypted backup using `restore_db.py` with explicit confirmation to an
  isolated verified target; never overwrite a production database without authorization.
- Verify row counts/schema and run smoke tests.

## 8. Sign-Offs Required

- Infrastructure lead: trusted TLS, Docker runtime, container isolation, resource limits, persistence.
- Security lead: headers, RBAC, rate limiting, logging redaction, scans, dependency results.
- Legal/compliance lead: DPDP/IT Act/CERT-In, retention, consent, AI DPA/cross-border, breach SOP, grievance.
- Clinical/safety lead: AI safety boundaries and medical-device classification.
- Operations lead: backup/restore test, monitoring, legal-hold procedure, post-launch review.
