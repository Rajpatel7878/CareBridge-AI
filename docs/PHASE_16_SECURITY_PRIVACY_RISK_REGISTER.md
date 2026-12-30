# Phase 16 — Security, Privacy and Risk Register

## Risk register methodology

Each entry includes: Risk ID, Description, Affected asset, Threat scenario, Likelihood, Impact, Overall severity, Existing controls, Remediation, Owner, Evidence, Status (Open/Mitigated/Accepted/Pending External Review).

Severity scale: Critical, High, Medium, Low, Informational.

## Application vulnerabilities

### R-APP-01 — CSRF on profile update endpoints (fixed)
- **Description**: Patient and doctor profile update endpoints lacked CSRF protection.
- **Affected asset**: Patient/doctor profile data.
- **Threat scenario**: Cross-site request modifies user profile (name, phone, address).
- **Likelihood**: Medium. **Impact**: Medium. **Severity**: Medium.
- **Existing controls**: SameSite=Lax cookie; now CSRF dependency added.
- **Remediation**: Added `_csrf=Depends(verify_csrf)` and input validation to `patients.py` and `doctors.py` PATCH /me.
- **Owner**: Engineering.
- **Evidence**: `backend/app/api/v1/endpoints/patients.py`, `doctors.py` (before/after).
- **Status**: Mitigated.

### R-APP-02 — Storage key path traversal (defense-in-depth)
- **Description**: `get_file_path` did not validate storage key containment.
- **Affected asset**: Stored medical documents.
- **Threat scenario**: Malformed storage key escapes storage directory.
- **Likelihood**: Low (keys are server-generated). **Impact**: High. **Severity**: Low.
- **Existing controls**: Server-generated UUID keys.
- **Remediation**: Added containment check in `get_file_path`.
- **Owner**: Engineering.
- **Evidence**: `backend/app/services/storage_service.py`.
- **Status**: Mitigated.

### R-APP-03 — Profile update payload type confusion
- **Description**: `payload: dict` accepted arbitrary types for profile fields.
- **Affected asset**: Patient/doctor profile data.
- **Threat scenario**: Non-string values cause errors or unexpected storage.
- **Likelihood**: Low. **Impact**: Low. **Severity**: Low.
- **Existing controls**: Allow-listed fields only.
- **Remediation**: Added type validation and length limits.
- **Owner**: Engineering.
- **Evidence**: `patients.py`, `doctors.py`.
- **Status**: Mitigated.

### R-APP-04 — Login audit metadata includes email
- **Description**: Failed login audit event stores attempted email in metadata.
- **Affected asset**: Audit records (PII).
- **Threat scenario**: Account enumeration via audit log access; PII exposure.
- **Likelihood**: Low. **Impact**: Low. **Severity**: Low.
- **Existing controls**: Audit access admin-only.
- **Remediation**: Documented; requires product decision to remove/hash email.
- **Owner**: Engineering + Product.
- **Evidence**: `backend/app/api/auth.py` line `metadata={"email": payload.email}`.
- **Status**: Accepted (temporarily).

### R-APP-05 — Download filename header injection
- **Description**: `Content-Disposition` uses URL-encoded filename in quotes; quote() does not encode `"`.
- **Affected asset**: Download response headers.
- **Threat scenario**: Filename containing `"` breaks header.
- **Likelihood**: Low. **Impact**: Low. **Severity**: Low.
- **Existing controls**: Filename is original upload name; URL-encoded.
- **Remediation**: Consider stripping quotes or using RFC 5987 `filename*`.
- **Owner**: Engineering.
- **Evidence**: `backend/app/api/v1/endpoints/reports.py` (`download_report`).
- **Status**: Open.

### R-APP-06 — No rate limiting on registration
- **Description**: Registration endpoint has no rate limit (only login).
- **Affected asset**: User accounts.
- **Threat scenario**: Automated account creation (spam, enumeration).
- **Likelihood**: Medium. **Impact**: Low. **Severity**: Low.
- **Existing controls**: Email uniqueness constraint; admin registration blocked.
- **Remediation**: Consider adding rate limit to registration.
- **Owner**: Engineering.
- **Status**: Open.

## Privacy risks

### R-PRIV-01 — No data retention policy
- **Description**: No retention periods defined for any data category.
- **Affected asset**: All stored data (reports, extractions, AI analyses, audit events, logs).
- **Threat scenario**: Indefinite storage increases breach impact and regulatory exposure.
- **Likelihood**: High. **Impact**: Medium. **Severity**: High.
- **Existing controls**: None.
- **Remediation**: Define retention periods with legal approval; implement cleanup jobs.
- **Owner**: Legal + Product.
- **Evidence**: No retention config in codebase.
- **Status**: Open / Pending External Review.

### R-PRIV-02 — No data subject access/export endpoint
- **Description**: No endpoint to export all user data.
- **Affected asset**: User data.
- **Threat scenario**: Cannot fulfill data access requests (DPDP Act).
- **Likelihood**: High. **Impact**: High. **Severity**: High.
- **Existing controls**: Individual read endpoints exist.
- **Remediation**: Implement export endpoint covering all user data.
- **Owner**: Engineering.
- **Status**: Open / Pending External Review.

### R-PRIV-03 — No data deletion/erasure endpoint
- **Description**: No endpoint to delete user data on request.
- **Affected asset**: User data.
- **Threat scenario**: Cannot fulfill erasure requests (DPDP Act).
- **Likelihood**: High. **Impact**: High. **Severity**: High.
- **Existing controls**: SQLAlchemy cascade on User deletion (not triggered by any endpoint).
- **Remediation**: Implement deletion endpoint with clinical retention exceptions.
- **Owner**: Engineering + Legal.
- **Status**: Open / Pending External Review.

### R-PRIV-04 — Audit logs include PII
- **Description**: Failed login audit metadata stores email.
- **Affected asset**: Audit records.
- **Threat scenario**: PII exposure in logs/audit.
- **Likelihood**: Medium. **Impact**: Low. **Severity**: Low.
- **Existing controls**: Admin-only audit access.
- **Remediation**: Omit or hash email in failed-login metadata.
- **Owner**: Engineering.
- **Status**: Open.

### R-PRIV-05 — Patient profile collects phone and address
- **Description**: `contact_phone` and `address` fields may be beyond minimal necessary.
- **Affected asset**: Patient profile data.
- **Threat scenario**: Unnecessary PII increases breach impact.
- **Likelihood**: Medium. **Impact**: Low. **Severity**: Low.
- **Existing controls**: Role-gated access.
- **Remediation**: Data minimization review with product team.
- **Owner**: Product.
- **Status**: Open.

### R-PRIV-06 — No privacy notice
- **Description**: No patient-facing or staff-facing privacy notice.
- **Affected asset**: Transparency.
- **Threat scenario**: Users unaware of data processing practices.
- **Likelihood**: High. **Impact**: Medium. **Severity**: Medium.
- **Existing controls**: AI consent purpose text.
- **Remediation**: Publish privacy policy; add to frontend.
- **Owner**: Legal + Product.
- **Status**: Open / Pending External Review.

### R-PRIV-07 — Extracted text stored without encryption at rest
- **Description**: Medical report text stored in DB in plaintext.
- **Affected asset**: Extracted document text, medical reports.
- **Threat scenario**: Database breach exposes all PHI.
- **Likelihood**: Low. **Impact**: High. **Severity**: Medium.
- **Existing controls**: Role-gated access; DB not exposed in production (intended).
- **Remediation**: Enable PostgreSQL encryption at rest (TDE) or application-level encryption.
- **Owner**: DevOps.
- **Status**: Open.

## AI risks

### R-AI-01 — AI consent is per-report only
- **Description**: Patient cannot consent to specific data fields or analysis types.
- **Affected asset**: AI consent records.
- **Threat scenario**: Over-broad consent; patient may want summary only.
- **Likelihood**: Medium. **Impact**: Low. **Severity**: Low.
- **Existing controls**: Opt-in consent; withdrawal supported.
- **Remediation**: Consider per-field consent scope.
- **Owner**: Product.
- **Status**: Open.

### R-AI-02 — Analysis history persists after consent withdrawal
- **Description**: AI analysis records remain accessible after consent withdrawal.
- **Affected asset**: AI analysis output.
- **Threat scenario**: Patient expects data removal on withdrawal; history remains.
- **Likelihood**: Medium. **Impact**: Medium. **Severity**: Medium.
- **Existing controls**: Consent withdrawal blocks future analysis.
- **Remediation**: Document retention; consider deletion endpoint.
- **Owner**: Product + Legal.
- **Status**: Open.

### R-AI-03 — Extracted text may contain PHI sent to provider
- **Description**: If OCR text includes patient identifiers, they are sent to Gemini.
- **Affected asset**: Patient data (external).
- **Threat scenario**: PHI leaves the system to a third-party provider.
- **Likelihood**: Medium. **Impact**: High. **Severity**: Medium.
- **Existing controls**: AI consent required; provider credentials backend-only.
- **Remediation**: Consider redacting identifiers before sending; verify provider terms (DPA).
- **Owner**: Engineering + Legal.
- **Status**: Open / Pending External Review.

### R-AI-04 — AI output accuracy not guaranteed
- **Description**: AI may generate plausible but incorrect explanations.
- **Affected asset**: Patient-facing AI output.
- **Threat scenario**: Patient acts on inaccurate information.
- **Likelihood**: Medium. **Impact**: Medium. **Severity**: Medium.
- **Existing controls**: Safety rules; output validation; disclaimer.
- **Remediation**: Keep disclaimer; add "verify with doctor" prompts.
- **Owner**: Product.
- **Status**: Accepted.

### R-AI-05 — Simulated mode misuse with real data
- **Description**: If simulated mode is enabled with real patient data, output is synthetic but text is still processed locally.
- **Affected asset**: Patient data.
- **Threat scenario**: Developer enables simulated mode in production.
- **Likelihood**: Low. **Impact**: Medium. **Severity**: Low.
- **Existing controls**: Production rejects simulated mode (`AISimulatedModeForbidden`).
- **Remediation**: Document clearly; keep production guard.
- **Owner**: Engineering.
- **Status**: Mitigated.

## Infrastructure risks

### R-INFRA-01 — Docker Compose uses testing environment
- **Description**: Compose sets `ENVIRONMENT: testing`, `COOKIE_SECURE: false`, hardcoded passwords.
- **Affected asset**: Deployment configuration.
- **Threat scenario**: Insecure deployment if used as-is in production.
- **Likelihood**: High. **Impact**: High. **Severity**: High.
- **Existing controls**: Config defaults to secure in production mode.
- **Remediation**: Create production-specific compose/env; document deployment checklist.
- **Owner**: DevOps.
- **Evidence**: `docker-compose.yml`.
- **Status**: Open / Pending External Review.

### R-INFRA-02 — Exposed ports in compose
- **Description**: Postgres (5432), Redis (6379), backend (8000), frontend (5173) exposed to host.
- **Affected asset**: Network attack surface.
- **Threat scenario**: Direct access to database/Redis from outside container network.
- **Likelihood**: Medium. **Impact**: High. **Severity**: High.
- **Existing controls**: None in compose.
- **Remediation**: Remove port mappings for DB/Redis/backend/frontend; expose only nginx.
- **Owner**: DevOps.
- **Status**: Open.

### R-INFRA-03 — Containers run as root
- **Description**: Backend and frontend Dockerfiles have no `USER` directive.
- **Affected asset**: Container runtime.
- **Threat scenario**: Container compromise yields root.
- **Likelihood**: Low. **Impact**: Medium. **Severity**: Medium.
- **Existing controls**: Nginx uses unprivileged image.
- **Remediation**: Add non-root user after runtime testing.
- **Owner**: DevOps.
- **Status**: Open.

### R-INFRA-04 — No TLS termination
- **Description**: Nginx listens on HTTP (port 80) only.
- **Affected asset**: Data in transit.
- **Threat scenario**: Session cookies and medical data transmitted in plaintext.
- **Likelihood**: High (if deployed without TLS). **Impact**: High. **Severity**: High.
- **Existing controls**: `COOKIE_SECURE` defaults true in production (requires HTTPS).
- **Remediation**: Add TLS termination (certificates) before production.
- **Owner**: DevOps.
- **Status**: Open / Pending External Review.

### R-INFRA-05 — No backup/restore procedure
- **Description**: No backup scripts or retention policy.
- **Affected asset**: All data.
- **Threat scenario**: Data loss with no recovery path.
- **Likelihood**: Medium. **Impact**: High. **Severity**: High.
- **Existing controls**: Docker volumes persist data.
- **Remediation**: Implement automated backups with encryption and tested restore.
- **Owner**: DevOps.
- **Status**: Open.

### R-INFRA-06 — No health endpoint
- **Description**: Backend has no `/health` or `/ready` route; compose healthcheck references `/health`.
- **Affected asset**: Container orchestration.
- **Threat scenario**: Healthcheck failures cause restart loops.
- **Likelihood**: Medium. **Impact**: Low. **Severity**: Low.
- **Existing controls**: None.
- **Remediation**: Add `/health` and `/ready` endpoints.
- **Owner**: Engineering.
- **Status**: Open.

### R-INFRA-07 — Hardcoded database password in compose
- **Description**: `POSTGRES_PASSWORD: postgres` and password in `DATABASE_URL`.
- **Affected asset**: Database credentials.
- **Threat scenario**: Credential exposure if compose file is shared.
- **Likelihood**: Medium. **Impact**: High. **Severity**: High.
- **Existing controls**: None.
- **Remediation**: Use secrets management; inject via env/secrets.
- **Owner**: DevOps.
- **Status**: Open / Pending External Review.

### R-INFRA-08 — No CORS/trusted-host configuration
- **Description**: No CORS middleware or trusted host validation in backend.
- **Affected asset**: API endpoints.
- **Threat scenario**: Cross-origin requests not restricted.
- **Likelihood**: Medium. **Impact**: Medium. **Severity**: Medium.
- **Existing controls**: CSRF token on state-changing routes.
- **Remediation**: Add CORS middleware restricted to app origin; add TrustedHostMiddleware.
- **Owner**: Engineering.
- **Status**: Open.

### R-INFRA-09 — No dependency vulnerability scanning
- **Description**: No `pip-audit`, `safety`, or `npm audit` in CI or local workflow.
- **Affected asset**: Dependencies.
- **Threat scenario**: Known vulnerable dependency exploited.
- **Likelihood**: Medium. **Impact**: Medium. **Severity**: Medium.
- **Existing controls**: Pinned versions in requirements.txt (not verified).
- **Remediation**: Add dependency scanning to CI when CI is implemented (Phase 17+).
- **Owner**: DevOps.
- **Status**: Open.

## Operational risks

### R-OPS-01 — Docker runtime not verified
- **Description**: Host environment does not support Docker; runtime unverified.
- **Affected asset**: Deployment confidence.
- **Threat scenario**: Undiscovered runtime issues.
- **Likelihood**: High. **Impact**: Medium. **Severity**: Medium.
- **Existing controls**: Unit/integration tests pass against SQLite.
- **Remediation**: Verify Docker runtime on a supported host.
- **Owner**: DevOps.
- **Status**: Open / Pending External Review.

### R-OPS-02 — Real Gemini API calls unverified
- **Description**: Only simulated mode tested; real Gemini integration unverified.
- **Affected asset**: AI functionality.
- **Threat scenario**: Provider integration fails in production.
- **Likelihood**: Medium. **Impact**: Medium. **Severity**: Medium.
- **Existing controls**: Simulated mode clearly labelled; production rejects simulated.
- **Remediation**: Verify with authorized credential in a safe environment.
- **Owner**: Engineering.
- **Status**: Open / Pending External Review.

### R-OPS-03 — Pre-existing Ruff errors (17)
- **Description**: 17 Ruff errors in legacy test files.
- **Affected asset**: Code quality.
- **Threat scenario**: Linting debt masks new issues.
- **Likelihood**: Low. **Impact**: Low. **Severity**: Informational.
- **Existing controls**: Ruff on changed files passes.
- **Remediation**: Clean up legacy test files in a future phase.
- **Owner**: Engineering.
- **Status**: Accepted.

### R-OPS-04 — Pre-existing frontend lint warnings (10)
- **Description**: 10 frontend lint warnings.
- **Affected asset**: Code quality.
- **Threat scenario**: Minor quality debt.
- **Likelihood**: Low. **Impact**: Low. **Severity**: Informational.
- **Existing controls**: Build passes.
- **Remediation**: Clean up in a future phase.
- **Owner**: Engineering.
- **Status**: Accepted.

### R-OPS-05 — Phase 15 E2E used Vite proxy/SQLite not full Docker
- **Description**: E2E tests did not exercise complete Docker/Nginx runtime.
- **Affected asset**: Test coverage.
- **Threat scenario**: Integration issues in production runtime.
- **Likelihood**: Medium. **Impact**: Medium. **Severity**: Medium.
- **Existing controls**: E2E tests pass against Vite proxy + FastAPI + SQLite.
- **Remediation**: Run E2E against full Docker stack when available.
- **Owner**: QA.
- **Status**: Open / Pending External Review.

## Legal/regulatory uncertainties

### R-LEGAL-01 — DPDP Act applicability and commencement
- **Description**: DPDP Act 2023 may not be fully in force; commencement notifications pending.
- **Affected asset**: Legal compliance.
- **Threat scenario**: Non-compliance if act is in force.
- **Likelihood**: Medium. **Impact**: High. **Severity**: High.
- **Existing controls**: Opt-in consent; role-based access.
- **Remediation**: Legal review; implement data subject rights.
- **Owner**: Legal.
- **Status**: Pending External Review.

### R-LEGAL-02 — IT Act SPDI classification
- **Description**: Medical reports may be SPDI under IT Rules 2011.
- **Affected asset**: Legal compliance.
- **Threat scenario**: Missing privacy policy, grievance officer, reasonable security practices.
- **Likelihood**: High. **Impact**: Medium. **Severity**: Medium.
- **Existing controls**: Security practices implemented (hashing, access control, CSRF).
- **Remediation**: Publish privacy policy; appoint grievance officer; document security practices.
- **Owner**: Legal.
- **Status**: Pending External Review.

### R-LEGAL-03 — CERT-In directions applicability
- **Description**: CERT-In directions may apply (6-hour reporting, 180-day log retention).
- **Affected asset**: Legal compliance.
- **Threat scenario**: Non-compliance with incident reporting/log retention.
- **Likelihood**: Medium. **Impact**: Medium. **Severity**: Medium.
- **Existing controls**: Audit logging.
- **Remediation**: Legal review; implement log retention if applicable.
- **Owner**: Legal.
- **Status**: Pending External Review.

### R-LEGAL-04 — Telemedicine guidelines applicability
- **Description**: If platform facilitates consultations, telemedicine guidelines may apply.
- **Affected asset**: Legal compliance.
- **Threat scenario**: Non-compliance with medical practice guidelines.
- **Likelihood**: Low. **Impact**: Medium. **Severity**: Low.
- **Existing controls**: None specific.
- **Remediation**: Legal review.
- **Owner**: Legal.
- **Status**: Pending External Review.

### R-LEGAL-05 — Medical device classification of AI
- **Description**: AI report-understanding may be classified as medical device.
- **Affected asset**: Regulatory compliance.
- **Threat scenario**: Unregulated medical device if in scope.
- **Likelihood**: Low (disclaimer + no diagnosis). **Impact**: High. **Severity**: Medium.
- **Existing controls**: Safety rules; disclaimer; simulated mode labelled.
- **Remediation**: Specialist regulatory assessment.
- **Owner**: Legal + Regulatory.
- **Status**: Pending External Review.

## Risk summary

| Category | Total | Critical | High | Medium | Low | Info |
|----------|-------|----------|------|--------|-----|------|
| Application | 6 | 0 | 0 | 1 | 5 | 0 |
| Privacy | 7 | 0 | 3 | 3 | 1 | 0 |
| AI | 5 | 0 | 0 | 3 | 2 | 0 |
| Infrastructure | 9 | 0 | 5 | 3 | 1 | 0 |
| Operational | 5 | 0 | 0 | 2 | 1 | 2 |
| Legal/Regulatory | 5 | 0 | 1 | 3 | 1 | 0 |
| **Total** | **37** | **0** | **9** | **15** | **13** | **2** |

## Status distribution

- Mitigated: 3 (R-APP-01, R-APP-02, R-APP-03, R-AI-05 — 4 actually)
- Accepted: 4 (R-APP-04, R-AI-04, R-OPS-03, R-OPS-04)
- Open: 19
- Pending External Review: 10

## Priority remediation order

1. **High severity, open**: R-INFRA-01, R-INFRA-02, R-INFRA-04, R-INFRA-05, R-INFRA-07, R-PRIV-01, R-PRIV-02, R-PRIV-03, R-LEGAL-01.
2. **Medium severity, open**: R-PRIV-04, R-PRIV-05, R-PRIV-06, R-PRIV-07, R-AI-01, R-AI-02, R-AI-03, R-INFRA-03, R-INFRA-06, R-INFRA-08, R-INFRA-09, R-OPS-01, R-OPS-02, R-OPS-05, R-LEGAL-02, R-LEGAL-03, R-LEGAL-05.
3. **Low severity, open**: R-APP-05, R-APP-06, R-LEGAL-04.
4. **Accepted**: R-APP-04, R-AI-04, R-OPS-03, R-OPS-04.