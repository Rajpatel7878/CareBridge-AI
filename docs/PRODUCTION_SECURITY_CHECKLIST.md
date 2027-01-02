# Production Security Checklist — CareBridge AI

**Date:** 2027-01-02
**Status vocabulary:** VERIFIED · IMPLEMENTED · PARTIALLY VERIFIED · BLOCKED EXTERNALLY · NOT IMPLEMENTED · NOT APPLICABLE

## 1. TLS & Transport

| Item | Status | Evidence / Notes |
|---|---|---|
| TLS certificate mounted at `/etc/nginx/certs/fullchain.pem` + `privkey.pem` | BLOCKED EXTERNALLY | No trusted domain/certificate; config path ready. |
| HTTP → HTTPS redirect | VERIFIED (local self-signed) | Local Nginx test returned HTTP 301 to HTTPS; production cert pending. |
| TLS 1.2 and TLS 1.3 only | VERIFIED (local self-signed) | Handshakes succeeded with `--tlsv1.2` and `--tlsv1.3`. |
| HSTS header | VERIFIED (local self-signed) | `Strict-Transport-Security` observed; trusted HTTPS deployment pending. |
| Secure cookies in production (`COOKIE_SECURE=true`) | IMPLEMENTED | Enforced in `docker-compose.prod.yml`; runtime cookie test over trusted HTTPS pending. |
| Certificate renewal procedure | IMPLEMENTED (documented) | ACME HTTP-01 path configured; see Section 9. |
| Trusted live TLS handshake | BLOCKED EXTERNALLY | Requires domain + trusted certificate. |

## 2. Security Headers (Nginx)

| Header | Status | Evidence |
|---|---|---|
| `X-Content-Type-Options: nosniff` | VERIFIED (local self-signed) | Observed in local live response. |
| `X-Frame-Options: DENY` | VERIFIED (local self-signed) | Observed. |
| `Referrer-Policy: strict-origin-when-cross-origin` | VERIFIED (local self-signed) | Observed. |
| `Content-Security-Policy` | VERIFIED (local self-signed) | Observed; validate against real frontend in staging. |
| `Permissions-Policy` | VERIFIED (local self-signed) | Observed. |
| `X-XSS-Protection: 0` | IMPLEMENTED | Configured in both Nginx configs. |
| `server_tokens off` | IMPLEMENTED | Configured. |
| Nginx config syntax | VERIFIED | `nginx -t` successful for production and dev configs (hostnames/ports remapped locally). |

## 3. Container Security

| Item | Status | Notes |
|---|---|---|
| Backend non-root (`USER appuser`, compose `user: "1000:1000"`) | IMPLEMENTED | Runtime UID inspection BLOCKED EXTERNALLY (no Docker). |
| Frontend non-root (`USER node`, compose `user: "1000:1000"`) | IMPLEMENTED | Runtime blocked. |
| Nginx unprivileged image listening on 8080/8443 | IMPLEMENTED | Static config; runtime blocked. |
| Only 80/443 exposed externally in production | IMPLEMENTED | Postgres/Redis/backend/frontend ports removed in prod override. |
| Resource limits configured | IMPLEMENTED | Compose `deploy.resources.limits` for all services. |
| Isolation hardening (`no-new-privileges`, `cap_drop: ALL`, tmpfs `/tmp`) | IMPLEMENTED | Prod override; runtime blocked. |
| One-shot migration service (no concurrent migrations) | IMPLEMENTED | `migrate` service; dependencies wait for completion. |
| Docker Compose runtime/startup/health/persistence | BLOCKED EXTERNALLY | Docker not installed. |
| Container image vulnerability scan | BLOCKED EXTERNALLY | Docker/Trivy image unavailable. |

## 4. Secret Management

| Item | Status | Notes |
|---|---|---|
| `GEMINI_API_KEY` backend-only via environment | IMPLEMENTED | No key in repo; Phase 12 E2E verifies no key in browser requests/storage. |
| `ADMIN_BOOTSTRAP_PASSWORD` via environment | IMPLEMENTED | Optional env; not in source. |
| `DATABASE_URL`, `REDIS_URL` required in prod | IMPLEMENTED | Compose `:?` fail-fast. |
| `POSTGRES_PASSWORD`, `REDIS_PASSWORD` required in prod; Redis auth enabled | IMPLEMENTED | Compose `:?` and `--requirepass`. |
| `BACKUP_ENCRYPTION_KEY` injected, never committed/logged | VERIFIED | Env key provider tested; gitleaks clean; key not written to backup or logs. |
| Secret scan (Gitleaks) | VERIFIED | No leaks in all scanned source paths. |

## 5. Application Security

| Control | Status | Evidence |
|---|---|---|
| CSRF on state-changing endpoints | VERIFIED | Tests + E2E 403 without token / success with token. |
| RBAC and object-level authorisation | VERIFIED | Role and cross-patient tests pass. |
| Login rate limiting | VERIFIED | Tests pass; 429 observed when threshold exceeded. |
| Upload validation | VERIFIED | MIME/signature/size tests pass. |
| Path traversal protection | VERIFIED | Tests pass. |
| PHI redaction in logs | VERIFIED | Layered filter/formatter; category, nested, traceback, logger tests pass. |
| Audit preservation | VERIFIED | Deletion/retention tests confirm audit events preserved. |
| Patient export/deletion authorisation | VERIFIED | New integration tests pass. |

## 6. AI Privacy

| Item | Status | Evidence |
|---|---|---|
| Explicit consent before external AI | VERIFIED | Phase 12 tests pass. |
| Consent checked before every provider call | VERIFIED | `assert_ai_consent` tests pass. |
| Withdrawal blocks future processing; history preserved | VERIFIED | Tests + Phase 12 E2E pass. |
| Simulated mode rejected in production | VERIFIED | Unit test passes. |
| Strict response schema/safety validation | VERIFIED | Validation tests pass. |
| Provider failure handling | VERIFIED | Timeout/rate-limit/unavailable/malformed tests pass. |
| Live Gemini integration + provider DPA/cross-border approval | BLOCKED EXTERNALLY | No authorized key/approval. |

## 7. Privacy & Data Protection

| Item | Status | Notes |
|---|---|---|
| Patient data export | VERIFIED | Endpoint + tests. |
| Patient deletion request + admin approval workflow | VERIFIED | Endpoint + tests. |
| Retention holds, dry-run, approval gate, retry | VERIFIED (code/tests) | Destructive production enablement BLOCKED EXTERNALLY (legal approval). |
| Data-retention policy approved by legal/compliance | BLOCKED EXTERNALLY | See blocker register. |
| Audit-log retention policy approved | BLOCKED EXTERNALLY | Not legally approved. |
| Backup retention/deletion propagation approved | BLOCKED EXTERNALLY | Technical retention exists; policy approval pending. |
| Legal/regulatory compliance (DPDP, IT Act/SPDI, CERT-In, breach SOP, grievance) | BLOCKED EXTERNALLY | Not claimed. |

## 8. Backup & Disaster Recovery

| Item | Status | Evidence |
|---|---|---|
| AES-256-GCM CBK1 encrypted backup | VERIFIED | Unit tests + real backup file. |
| Restore confirmation + integrity validation | VERIFIED | Unit tests + real restore; wrong key rejected. |
| Real isolated PostgreSQL restore parity | VERIFIED | 21 tables, 23 rows, indexes/constraints match. |
| Key provider boundary (env/Vault/KMS/Azure) | IMPLEMENTED (env VERIFIED); external adapters BLOCKED EXTERNALLY | Fail-closed boundaries. |
| Automated scheduled backup job + monitoring | BLOCKED EXTERNALLY | Requires ops infrastructure. |

## 9. Certificate Installation, Renewal, and Monitoring Procedure

1. Install a trusted certificate chain and private key (not committed) at `/etc/nginx/certs/fullchain.pem` and
   `/etc/nginx/certs/privkey.pem`; set private key mode `0600`, owner matching the Nginx container user.
2. Reload Nginx after replacement: `docker compose -f docker-compose.yml -f docker-compose.prod.yml exec nginx nginx -s reload`.
3. For ACME renewal, point the client webroot to `./certbot-webroot` (mounted at `/var/www/certbot`); the HTTP
   server serves `/.well-known/acme-challenge/` before redirecting.
4. Renew before expiry (recommended: 30 days before). Replace files atomically and reload.
5. Monitor certificate expiry externally (alert at 30/14/7 days) and alert on TLS handshake failures.
6. Verify after every change: external HTTPS request, redirect check, header check, TLS protocol check.
7. Never commit certificates or keys (`.gitignore` blocks `/certs/`, `*.pem`, `*.key`).

## 10. Verification Commands

```bash
cd backend && .venv/Scripts/python.exe -m pytest -q
TEST_DATABASE_URL="postgresql+psycopg://postgres@127.0.0.1:55432/carebridge_final_tests" ENVIRONMENT=testing .venv/Scripts/python.exe -m pytest -q
cd backend && .venv/Scripts/ruff.exe check . && .venv/Scripts/ruff.exe format --check .
cd frontend && npm run test -- --run && npm run lint && npx tsc --noEmit && npm run format && npm run build
gitleaks detect --source backend/app --no-git --redact
nginx -t
```
