# CareBridge AI — Phase 20 Final Readiness Assessment (Reconciled)

**Date:** 2027-01-02
**Status:** **NOT READY FOR PRODUCTION GO-LIVE — TECHNICALLY RESOLVABLE ISSUES CLOSED; EXTERNAL BLOCKERS REMAIN**

This document replaces earlier stale Phase 20 claims. Authoritative details and evidence are in:
`FINAL_TECHNICAL_AUDIT_REPORT.md`, `FINAL_BUG_FIX_REPORT.md`, `FINAL_SECURITY_VERIFICATION_REPORT.md`,
`FINAL_TEST_EVIDENCE_REPORT.md`, `FINAL_EXTERNAL_BLOCKERS_REGISTER.md`, `FINAL_PHASE_20_READINESS_ASSESSMENT.md`.

## 1. Corrected Facts

| Previous claim | Actual status |
|---|---|
| Backup uses AES-256-CBC | **Corrected:** AES-256-GCM, CBK1 format (`magic || nonce || AESGCM(gzip(pg_dump))`). |
| No backup/restore scripts or testing | **Corrected:** scripts exist; real backup + restore verified on isolated synthetic PostgreSQL (21 tables, 23 rows, indexes/constraints match). Wrong key rejected. |
| No export/deletion endpoints | **Corrected:** patient export, deletion request, admin approve/reject implemented and tested. |
| Retention metadata absent / no automated deletion | **Corrected:** `RetentionHold` model + migration; dry-run default; approval-gated apply; CLI; tested. Production destructive use remains disabled pending legal approval. |
| PHI redaction incomplete | **Corrected:** layered `RedactFilter` + `RedactingFormatter`, recursive structured redaction, third-party logger configuration; 12+ category tests. |
| TLS configured / verified | **Corrected:** config syntax and local self-signed live handshake (TLS 1.2/1.3, redirect, headers) verified; trusted production certificate **BLOCKED EXTERNALLY**. |
| Docker runtime verified | **Corrected:** Docker is not installed. Static configuration hardened and YAML-validated only; runtime **BLOCKED EXTERNALLY**. |
| Non-root containers verified | **Corrected:** Dockerfiles/Compose set non-root users; runtime UID inspection **BLOCKED EXTERNALLY**. |
| E2E rerun | **Corrected:** smoke 1/1, Phase 12 27/27, Phase 14 28/28, Phase 15 28/28 on fresh seeded isolated same-origin stacks. Phase 13 visual capture not rerun (separate seed absent). |
| Gemini integration verified | **Corrected:** mocked integration/consent/schema/failure tests pass; live Gemini **BLOCKED EXTERNALLY**. |

## 2. Current Verification Summary

- Backend SQLite: **301 passed, 4 skipped, 4 warnings** (exit 0).
- Backend PostgreSQL 17: **304 passed, 4 warnings** (exit 0); new logging test also passes on PostgreSQL.
- Frontend: **77 passed**; ESLint 0 errors/0 warnings; Prettier clean; TypeScript clean; production build OK.
- Ruff: checks passed; 116 files formatted.
- Migrations: SQLite and PostgreSQL upgrade→downgrade→upgrade to `b8c9d0e1f2a3 (head)`.
- Secret scan: Gitleaks no leaks in scanned source paths.
- Dependency scans: npm audit 0; Trivy npm 0; Trivy pinned pip 0; image scan blocked (no Docker).
- Nginx: `nginx -t` pass (both configs); local self-signed TLS test passed.
- Backup/restore: real isolated PostgreSQL roundtrip passed.

## 3. Remaining External Blockers

See `FINAL_EXTERNAL_BLOCKERS_REGISTER.md`: DPDP Act, IT Act/SPDI, CERT-In, retention policy, consent/withdrawal policy,
Gemini DPA, cross-border approval, AI medical-device classification, breach SOP, grievance process, production
domain/trusted TLS, Docker runtime infrastructure, authorized Gemini key, external key-manager integration,
monitoring/legal-hold operations.

## 4. Go-Live Decision

**NOT READY.** All technically resolvable issues are fixed and verified. Do not process real patient data until the
external blockers are closed and runtime verification is repeated on real infrastructure.
