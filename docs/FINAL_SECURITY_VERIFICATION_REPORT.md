# CareBridge AI — Final Security Verification Report

**Date:** 2027-01-02
**Status vocabulary:** VERIFIED · IMPLEMENTED · PARTIALLY VERIFIED · BLOCKED EXTERNALLY · NOT IMPLEMENTED · NOT APPLICABLE

## 1. Security Control Matrix

| Control | Status | Evidence / Notes |
|---|---|---|
| Password hashing (Argon2) | VERIFIED | Existing auth tests pass in SQLite and PostgreSQL runs. |
| Session creation, expiry, revocation | VERIFIED | Session tests pass; deletion revokes sessions and anonymised account cannot log in. |
| CSRF protection | VERIFIED | `verify_csrf` enforced; tests for profile patch, AI endpoints, deletion request and admin actions (403 without token, success with token); Phase 12 E2E verifies 403/201. |
| RBAC | VERIFIED | Role checks tested; doctor/patient receive 403 on admin deletion endpoints; patient/doctor 403 on population health; export/deletion patient-only. |
| Object-level authorisation / cross-patient isolation | VERIFIED | Phase 12 E2E (cross-patient rejection) and export tests confirm one patient cannot receive another's data. |
| Rate limiting | VERIFIED | Login rate-limit tests pass; observed 429 when E2E exceeded 5 logins/300 s per IP; AI rate-limit tests pass. |
| Upload validation (MIME, signature, size) | VERIFIED | Phase 11/12 tests and Phase 12 E2E upload pass. |
| Path traversal protection | VERIFIED | Storage traversal tests pass. |
| PHI-aware logging (application + configured third-party loggers) | VERIFIED | New layered redaction; 12+ category tests; nested/JSON/args/extra/traceback/logger integration tests pass. |
| Request bodies/uploads not logged | VERIFIED | Code inspection: no middleware or handler logs raw request bodies, extracted text, or AI prompts/responses. |
| Audit log append-only / preservation | VERIFIED | Deletion and retention tests assert audit events are preserved and new events written; actor FK uses SET NULL. |
| AI consent before external processing | VERIFIED | Phase 12 tests: no consent blocks; wrong type blocks; doctor cannot grant; withdrawal blocks new analysis; history preserved. |
| Simulated AI rejected in production | VERIFIED | Unit test `test_production_rejects_simulated_mode` passes. |
| Gemini API key backend-only / not leaked | VERIFIED | Phase 12 tests (`test_api_response_never_contains_api_key`, error classification, browser request/storage checks in E2E); frontend contains no key. |
| AI output schema & safety boundary validation | VERIFIED | Phase 12 validation tests pass (malformed, extra fields, invented values, diagnosis/prescription rejection). |
| AI provider failure handling | VERIFIED | Timeout, rate limit, unavailable, invalid key, empty/oversized output tests pass. |
| Prompt injection defence | VERIFIED | Phase 12 prompt-structure/data-only tests pass. |
| Patient export authorisation & content limits | VERIFIED | New tests: 401 unauthenticated, 403 doctor/admin, own data only, no binary/storage key, extracted text opt-in, safe headers. |
| Patient deletion workflow authorisation & safety | VERIFIED | New tests: 401/403, CSRF, duplicate idempotency, admin-only, legal hold block (409), file deletion, DB integrity, audit/consent preservation, anonymisation, failure rollback + retry. |
| Retention dry-run / approval gate / holds | VERIFIED | New tests: default dry-run, blocked without approval, apply deletes expired only, holds protect, AI rule opt-in, retry on failure, idempotent. |
| Backup encryption (AES-256-GCM, CBK1) | VERIFIED | Unit tests + real isolated PostgreSQL backup. Wrong key, corruption, bad magic, truncation rejected. |
| Restore confirmation & integrity before restore | VERIFIED | Unit tests: missing confirmation fails, wrong key/corrupt fails before `pg_restore`, `--single-transaction` used; real restore verified. |
| Backup key management boundary | IMPLEMENTED (env) / BLOCKED EXTERNALLY (Vault/KMS/Azure) | Env provider verified; external adapters fail closed until configured and implemented. |
| Backup file/directory permissions | PARTIALLY VERIFIED | Code sets 0700 dir / 0600 files; POSIX mode test skipped on Windows; POSIX runtime not executed. |
| Nginx security headers & TLS protocols | PARTIALLY VERIFIED | Local self-signed live test: HTTP 301, TLS 1.2 & 1.3, HSTS/CSP/XCTO/XFO/Referrer/Permissions headers observed. Trusted certificate pending. |
| Production secrets handling in Compose | IMPLEMENTED | Prod override requires `DATABASE_URL`, `REDIS_URL`, `POSTGRES_PASSWORD`, `REDIS_PASSWORD` (`:?` fail-fast); Redis auth; DB/Redis not exposed; `AI_SIMULATED_MODE=false`; retention destructive flags off. Runtime not verified. |
| Non-root containers | IMPLEMENTED | Backend `USER appuser`; frontend `USER node`; Compose `user: "1000:1000"`; Nginx unprivileged image. Runtime blocked (no Docker). |
| Container isolation / resource limits / read-only tmpfs | IMPLEMENTED | Prod override: `no-new-privileges`, `cap_drop: ALL`, resource limits, `/tmp` tmpfs, only Nginx ports 80/443. Runtime blocked. |
| Concurrent migrations | IMPLEMENTED | Compose one-shot `migrate` service; backend/scheduler wait for `service_completed_successfully`. Runtime blocked. |
| Secret scanning | VERIFIED | Gitleaks: no leaks in all scanned source paths. |
| Dependency vulnerability scanning | PARTIALLY VERIFIED | `npm audit` 0; Trivy npm lockfile 0; Trivy pinned pip freeze 0; container image scans blocked (no Docker). |
| Trusted production TLS handshake | BLOCKED EXTERNALLY | No production domain/certificate. |
| Live Gemini integration | BLOCKED EXTERNALLY | No authorized key; mocked integration verified. |

## 2. Threat-Focused Findings Resolved

1. **PHI leakage via logs/tracebacks/structured extras** — fixed with two-layer redaction and tests.
2. **Unauthenticated/unauthorised data access** — export and deletion endpoints enforce patient/admin roles, CSRF,
   and object ownership; cross-patient access tested.
3. **Unrecoverable deletion failures** — storage failure rolls back DB, marks request `failed`, audits failure, and
   supports a new request/retry.
4. **Legal hold violation** — active `RetentionHold` blocks both retention jobs and admin deletion approval.
5. **Weak/unauthenticated backup format** — AES-256-GCM authenticated encryption, format authentication, atomic
   writes, restore integrity validation.
6. **Production misconfiguration** — unprivileged Nginx port mismatch fixed; hardcoded DB password removed from
   prod path; Redis auth added; secrets fail fast; migrations serialised; non-root and isolation flags added.
7. **Missing Playwright dependency and frontend lint noise** — fixed.

## 3. Verification Gaps and Limitations

- Docker runtime inspection was not possible (Docker absent). Do not treat container security as runtime-verified.
- TLS was verified only with a local self-signed certificate on remapped ports; not a trusted production handshake.
- No live Gemini call was made; provider DPA/cross-border terms remain pending.
- POSIX file permission semantics could not be observed on Windows.
- Legal compliance is not established by technical controls; see `FINAL_EXTERNAL_BLOCKERS_REGISTER.md`.

## 4. Security Conclusion

All technically resolvable security and privacy defects found in this audit are fixed and covered by regression
tests. The system is **not** production-ready until external blockers (trusted TLS/domain, Docker runtime verification,
real Gemini/DPA, external key manager if required, legal/regulatory approvals) are closed.
