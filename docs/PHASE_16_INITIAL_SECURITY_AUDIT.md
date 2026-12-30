# Phase 16 — Initial Security Audit

## Scope and method

This audit reviews the CareBridge AI repository as it exists at the start of Phase 16. It is based on direct inspection of backend, frontend, infrastructure and configuration files. No external penetration testing was performed. Findings are evidence-based and reference exact files, routes and configuration. Synthetic data only.

## Components audited

- Backend authentication and sessions: `backend/app/api/auth.py`, `backend/app/api/deps.py`, `backend/app/services/auth_service.py`, `backend/app/core/security.py`, `backend/app/core/rate_limiter.py`
- Authorization across endpoints: `backend/app/api/v1/endpoints/*.py`
- Document upload/storage/extraction: `backend/app/api/v1/endpoints/reports.py`, `backend/app/services/storage_service.py`, `backend/app/services/document_processing.py`
- AI providers and consent: `backend/app/services/ai/*`, `backend/app/api/v1/endpoints/ai.py`
- Database and migrations: `backend/app/core/database.py`, `backend/alembic/`
- Infrastructure: `backend/Dockerfile`, `frontend/Dockerfile`, `docker-compose.yml`, `infrastructure/nginx/docker.conf`
- Configuration: `backend/app/core/config.py`, `.env.example`
- Logging: `backend/app/utils/logging.py`

## Findings

### F-01 — Profile update endpoints lacked CSRF protection
- Affected component: `backend/app/api/v1/endpoints/patients.py` (`PATCH /api/v1/patients/me`), `backend/app/api/v1/endpoints/doctors.py` (`PATCH /api/v1/doctors/me`)
- Evidence: neither module imported `verify_csrf`; neither route declared `_csrf=Depends(verify_csrf)`. All other mutating routes in the codebase did.
- Impact: a cross-site request could change a user's profile (name, phone, address, specialization, license number) if the victim had an active session.
- Severity: Medium
- Exploitability: requires an authenticated victim session and a crafted cross-origin request; mitigated in browsers by SameSite=Lax for top-level navigations but not for subresource/JSON requests in all cases.
- Remediation: added CSRF dependency and input validation. Status: Fixed.

### F-02 — Storage key path traversal not explicitly guarded
- Affected component: `backend/app/services/storage_service.py` (`get_file_path`)
- Evidence: `get_file_path` performed `storage_dir / storage_key` with no normalization or containment check. Storage keys are server-generated UUIDs today, so not currently exploitable, but the function is a trust boundary.
- Impact: a malformed or attacker-influenced storage key could escape the storage directory.
- Severity: Low (defense-in-depth)
- Remediation: reject keys containing separators/parent references and verify resolved path stays inside storage. Status: Fixed.

### F-03 — Nginx configuration missing security headers and body-size limit
- Affected component: `infrastructure/nginx/docker.conf`
- Evidence: no `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`; no `client_max_body_size`.
- Impact: increased clickjacking/MIME-sniffing risk; default nginx body limit (1m) could reject legitimate uploads or allow oversized ones depending on build.
- Severity: Low
- Remediation: added security headers and `client_max_body_size 12m`. Status: Fixed (config only; runtime not verified).

### F-04 — Login audit metadata records email address
- Affected component: `backend/app/api/auth.py` (`login` failure path)
- Evidence: `record_audit(... metadata={"email": payload.email})` on failed login.
- Impact: user email (PII) stored in audit metadata; increases privacy exposure if audit logs are broadly accessible.
- Severity: Low
- Remediation: considered removing email from metadata; retained for investigation but flagged. Status: Accepted temporarily (documented; requires product decision).

### F-05 — Docker Compose uses testing environment and disables secure cookies
- Affected component: `docker-compose.yml`
- Evidence: `ENVIRONMENT: testing`, `COOKIE_SECURE: "false"`, database password `postgres`, ports 5432/6379/8000/5173 exposed to host.
- Impact: not suitable for production; secrets hardcoded in compose; services exposed.
- Severity: High (deployment configuration)
- Remediation: requires infrastructure decision; documented, not changed. Status: Open / Pending External Review.

### F-06 — Containers run as root
- Affected component: `backend/Dockerfile`, `frontend/Dockerfile`
- Evidence: no `USER` directive in either Dockerfile.
- Impact: container compromise yields root privileges inside the container.
- Severity: Medium
- Remediation: requires image/runtime testing; documented. Status: Open.

### F-07 — No TLS termination in provided Nginx config
- Affected component: `infrastructure/nginx/docker.conf`
- Evidence: `listen 80` only; no 443 or certificate configuration.
- Impact: traffic in plaintext unless TLS is terminated upstream; cookie Secure flag must match.
- Severity: High (deployment)
- Remediation: requires infrastructure/certificate decision. Status: Open / Pending External Review.

### F-08 — Admin and doctor profile endpoints return PII
- Affected component: `backend/app/api/v1/endpoints/doctors.py`, `patients.py`
- Evidence: endpoints return `email`, `full_name`, `contact_phone`, `address`, `license_number`.
- Impact: necessary for functionality; access is role-gated. Audit confirms authorization present.
- Severity: Informational
- Status: Accepted (by design).

### F-09 — Extracted text stored in database
- Affected component: `backend/app/models/report_extraction.py`
- Evidence: `extracted_text` stored as `Text` in `report_extractions`.
- Impact: sensitive medical content persists in DB; access controlled via report authorization. Retention/deletion policy not defined.
- Severity: Medium (privacy)
- Status: Open (pending retention policy).

### F-10 — AI analysis history exposes input hash and metadata
- Affected component: `backend/app/services/ai/repository.py` (`analysis_to_dict`)
- Evidence: returns `input_hash`, `patient_id`, `requested_by`, `duration_ms`.
- Impact: low direct risk; input hash is not reversible. Audit-trail useful.
- Severity: Low
- Status: Accepted.

### F-11 — File download Content-Disposition uses quoted filename
- Affected component: `backend/app/api/v1/endpoints/reports.py` (`download_report`)
- Evidence: `Content-Disposition: attachment; filename="{safe_filename}"` where `safe_filename = urllib.parse.quote(...)`. Quoting is present; quote() does not encode `"`, but input filename is stored from upload. A filename containing `"` could break the header.
- Severity: Low
- Remediation: consider stripping quotes or using filename* (RFC 5987). Status: Open.

### F-12 — Patient/doctor profile updates accept arbitrary dict payload
- Affected component: `backend/app/api/v1/endpoints/patients.py`, `doctors.py`
- Evidence: `payload: dict` with manual field extraction.
- Impact: extra keys ignored; type validation now added. Mass assignment limited to allow-listed fields.
- Severity: Low
- Status: Partially mitigated (validation added).

### F-13 — Ruff has 17 pre-existing errors in legacy test files
- Affected component: `backend/tests/` (legacy)
- Evidence: stated in project limitations.
- Severity: Informational
- Status: Accepted (pre-existing, not introduced by Phase 16).

### F-14 — Frontend lint has 10 pre-existing warnings
- Severity: Informational
- Status: Accepted.

## Conclusion

No critical application vulnerabilities were confirmed in the audited code paths. Two medium-severity gaps (CSRF on profile endpoints, deployment configuration) were identified; one was remediated in code, the other requires infrastructure decisions. Remaining items are documented for follow-up. Docker runtime and real Gemini calls remain unverified per project limitations.