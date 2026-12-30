# Phase 16 — Healthcare Data Privacy Assessment

## Overview

This assessment evaluates CareBridge AI against healthcare data privacy principles using the data inventory (Phase 16 Doc 4). The application is a coordination platform for patients, doctors, and administrators. It handles medical reports, extracted text, AI analysis, consent, appointments, referrals, follow-ups and population health aggregates. No legal compliance is claimed; all findings are evidence-based.

## Privacy principles assessment

### Purpose limitation

- **Assessment**: Data is collected for specific, documented functions: authentication, medical document management, AI-assisted report explanation, clinical coordination (appointments/referrals/follow-ups), operational priority queue, and population health dashboards.
- **Evidence**: Each data category has a documented purpose in the inventory (Section 2). No evidence of secondary use beyond stated purposes.
- **Gap**: No formal privacy notice or purpose registry for staff/patients. Documentation exists in code comments and model docstrings but not as a patient-facing policy.

### Data minimization

- **Assessment**: The application collects only what the functional requirements require. However, patient profile includes `contact_phone` and `address` fields that may extend beyond the minimal set needed for AI report coordination. AI consent is opt-in; no AI processing occurs without explicit grant.
- **Evidence**: Inventory Section 2 lists all data categories with purposes. File upload validates MIME and magic bytes; max upload 10 MB limits volume. Extracted text truncated to 200k chars.
- **Gap**: Profile `contact_phone` and `address` are not strictly necessary for the core coordination use case. These fields exist in the model and are collected during onboarding; removing them would be a schema change.

### Transparency

- **Assessment**: The consent UI requires the patient to click "agree" (JSON `{"agree": true}`) before AI analysis can proceed. AI output includes a disclaimer: "AI-generated explanation — not a diagnosis or substitute for professional medical advice." Extracted text carries label: "Machine-extracted text — may contain OCR errors."
- **Gap**: No plain-language privacy notice visible in the codebase. No patient-facing explanation of what data is sent to the AI provider, what the provider does with it, or how to withdraw consent outside the UI. The consent flow is functional but not accompanied by disclosure documentation.

### Consent and user choice

- **Assessment**: Explicit AI consent is required. The consent lifecycle is implemented: grant (`POST /api/v1/reports/{id}/ai/consent`), withdraw (`POST /api/v1/reports/{id}/ai/consent/withdraw`), status check (`GET /api/v1/reports/{id}/ai/consent`). Withdrawal sets consent status to "withdrawn" and preserves history. No active consent → AI analysis is blocked (`AIConsentRequired` error).
- **Evidence**: `consent_service.py` — `grant_ai_consent`, `withdraw_ai_consent`, `assert_ai_consent`. API endpoints in `ai.py`. Records stored in `consent_records` table with `granted_at`/`withdrawn_at` timestamps.
- **Gap**: Withdrawn consents are preserved but AI analysis history remains accessible. The patient may not see a clear "withdrawal confirmation" in the UI (not observed in code). No mechanism to delete historical AI analysis records; retention is tied to the report.

### Access control

- **Assessment**: Role-based access controls are comprehensive. Patients access only their own reports. Doctors access only actively assigned patients' reports. Admins have unrestricted access but are a separate role. Object-level authorization applies to every relevant route (reports read/download/extract/AI/consent).
- **Evidence**: Each API route (`reports.py`, `ai.py`, `patients.py`, `doctors.py`) enforces role checks before returning data. `require_roles("admin")` guards admin routes. `verify_csrf` on state-changing routes.
- **Gap**: No observed attribute-based access (e.g., "doctor can only read, not download" or "patient can read but not extract"). Current model gives full read access within role bounds.

### Data accuracy

- **Assessment**: Not directly assessed. Extracted text may contain OCR errors (explicitly labelled). AI output is validated against source text (schema `validate_ai_output` checks that extracted values appear in the document). AI is prohibited from inventing values, diagnosis, or prescription.
- **Gap**: No user-facing mechanism to correct inaccurate extracted text or AI summaries. The patient can upload a new report or add a description, but cannot flag a specific extraction as wrong.

### Storage limitation

- **Assessment**: No retention periods are defined in the codebase. Audit events, consent history, AI analysis records, and backup data have no expiration policy. The session cleanup service retains revoked sessions 7 days configurable; everything else is indefinite.
- **Gap**: Critical gap. DPDP and other regulations may require defined retention. No policy documents observed. This must be resolved before the system can be assessed for legal compliance.

### Accountability

- **Assessment**: Audit events are logged for security-relevant actions (logins, logouts, report processing, consent grant/withdrawal, AI analysis). Metadata includes IP, user agent, and in some cases email (failed login). No log retention or review policy observed.
- **Gap**: No evidence that audit logs are reviewed regularly. No alerting on suspicious patterns. Metadata includes email on failed login (F-04 flagged).

### Secure processing

- **Assessment**: 
  - Password hashing: Argon2id ✅
  - Session tokens: random, http-only, hash-verified ✅
  - File upload validation: MIME + magic bytes ✅
  - File size limit: 10 MB configurable ✅
  - CSRF protection: double-submit cookie on all state-changing routes ✅
  - AI provider credentials: backend-only; never sent to frontend ✅
  - No passwords/tokens in API responses ✅
  - Logs may contain PII (failed login email) — flagged ⚠️
- **Gap**: Log PII; no log redaction or filtering. No encryption at rest for backups (not configured).

### User rights and grievance handling

- **Assessment**: No data export endpoint observed. No "delete my account" API; account deletion would cascade via SQLAlchemy `cascade="all, delete-orphan"` on related tables, but no endpoint triggers it. No grievance or complaint mechanism in the code.
- **Gap**: Critical gap for regulatory readiness. DPDP and similar laws typically require a mechanism for data subject access and erasure.

## AI consent and data sharing

### What information is transmitted to the external AI provider

- **Provider**: Google Gemini (configured via `GEMINI_API_KEY` env var). Falls back to `SimulatedProvider` in development if `AI_SIMULATED_MODE=true`; production rejects simulated mode.
- **Data fields sent**: The extracted text from the medical report (machine-readable text, OCR output), limited to `ai_max_input_chars` (default 30000). The prompt includes page count. No patient ID, no email, no direct PHI identifiers are sent — the extracted text is the only source. The AI prompt instructs the model to treat the document text as untrusted data and never reveal system secrets.
- **Purpose**: Produce a labelled explanation (summary, key findings, terminology, questions for doctor, limitations, safety notice) for the patient.
- **Consent dependency**: AI analysis cannot proceed without a granted `external_ai_processing` consent record (`AIConsentRequired` error if missing/withdrawn). Consent is checked immediately before the provider call (`assert_ai_consent` in `run_ai_analysis`).
- **Configuration and secret handling**: `GEMINI_API_KEY` read from environment only; never committed to source; the `GeminiProvider.__init__` raises `AINotConfigured` if key is empty. The key is never logged; `logger` statements do not include it.
- **Failure behavior**: If Gemini call fails (timeout, invalid key, rate limit), the analysis record is marked `FAILED`; error category stored; audit event logged. No partial or fallback data is returned; the patient sees an error state.
- **Retention considerations**: Analysis records persist even after consent withdrawal (historical preservation). The structured result contains the AI explanation; it is not automatically deleted on consent withdrawal.
- **Residual privacy risks**: 
  - If the extracted text contains PHI not redacted, that content is sent to the AI provider. The provider's use of the data is governed by Google's terms, not CareBridge AI.
  - AI output is validated against source text, but the validation checks for values present in the document; it does not prevent the model from generating plausible-sounding but inaccurate text (mitigated by safety rules prohibiting diagnosis/prescription).
  - Simulated mode is explicitly labelled; must not be used with real patient data per Prompt label.

### Provider configuration

- Production: requires `GEMINI_API_KEY` set; `AI_SIMULATED_MODE` must be `false` or the service raises `AISimulatedModeForbidden`.
- Development/testing: `AI_SIMULATED_MODE=true` allowed; uses `SimulatedProvider` which returns hardcoded synthetic output labelled "SIMULATED AI RESULT — NOT GENERATED BY GEMINI."
- No real Gemini calls are made without an explicitly authorized and verified credential.

## Document security

### File upload validation

- **MIME type check**: `file.content_type` compared against `allowed_mime_types` config (`application/pdf,image/jpeg,image/png`).
- **Magic-byte validation**: `_validate_file_signature` in `reports.py` checks first 4 bytes: `%PDF` for PDFs, `\xff\xd8` for JPEG, `\x89PNG\n\x1a\n` for PNG. Rejects if mismatch.
- **File size**: `max_upload_size_mb` config (default 10 MB); `413` response if exceeded.
- **UUID-based storage**: `generate_storage_key()` returns `uuid.uuid4().hex + ".bin"`; stored outside public web root (config `storage_path` default `./storage`).
- **Path traversal guard**: `get_file_path` now rejects keys with `..`, `/`, `\\` and validates resolved path stays inside storage dir (Phase 16 fix).
- **Extension/sanitization**: Original filename stored separately from storage key; the key has no user-controlled extension.

### Authenticated download authorization

- `GET /api/v1/reports/{report_id}/download` enforces:
  - Patient: `report.patient_id == profile.id`
  - Doctor: verified + active `DoctorPatientAssignment`
  - Admin: unrestricted
- Returns `X-Content-Type-Options: nosniff` header.
- Filename in `Content-Disposition` is URL-encoded to reduce header-injection risk.

### PDF/OCR parser vulnerabilities

- PDF text extraction uses `pypdf`; encrypted PDFs raise error; empty PDFs raise error.
- Scanned PDF OCR uses `pypdfium2` + `pytesseract`; Tesseract binary must be present; page/character/pixel/time limits configured.
- Image OCR same limits.
- All extraction errors are visible and never reported as success; extraction outcome is `success=False` with error code.
- No arbitrary code execution risk from parsers (they are I/O-bound libraries).

### Malicious document handling

- Malformed PDFs, oversized images, and timeout scenarios are caught and return `extraction_failed` / `ocr_failed` status. No crash observed in code inspection.
- Resource-exhaustion risks mitigated by config limits (`ocr_max_image_pixels`, `ocr_max_pages`, `extraction_max_pdf_pages`, `ai_max_input_chars`, `ai_max_output_chars`).

### Extracted text protection

- Extracted text stored in `report_extractions.extracted_text` with same authorization as the original report: patient owns own extractions; assigned doctor can read; admin can read.
- AI analysis validates extracted text against source; oversized or invalid text blocks AI proceed.

## Infrastructure and deployment security

### Dockerfiles

- `backend/Dockerfile`: `python:3.11-slim`; installs `requirements.txt`; runs `uvicorn app.main:app`. No `USER` directive (runs as root). No non-root user.
- `frontend/Dockerfile`: `node:22-alpine`; `npm ci`; `npm run build`; serves with `npm run preview`. No `USER` directive.
- **Risk**: Container compromise yields root inside container. Not verified in host environment.

### Docker Compose

- Services: `postgres`, `redis`, `backend`, `priority-scheduler`, `frontend`, `nginx`.
- Environment: `ENVIRONMENT: testing`; `DATABASE_URL` includes password `postgres`; `REDIS_URL` `redis://redis:6379/0`; `COOKIE_SECURE: "false"`.
- Ports: 5432, 6379, 8000, 5173 exposed to host.
- `backend` depends on `postgres` and `redis` (healthchecks).
- `nginx` reverse-proxyes frontend and backend.
- **Risk**: Testing environment with production-like passwords; ports exposed; no secrets management beyond env vars.

### Nginx configuration

- `infrastructure/nginx/docker.conf`: `listen 80`; passes `Host`, `X-Real-IP`, `X-Forwarded-For`, `X-Forwarded-Proto`, `Cookie` headers to backends.
- No security headers originally; Phase 16 added `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `X-XSS-Protection: 0`, and `client_max_body_size 12m`.
- No TLS termination (listen 80 only).
- Upstream services expected on Docker internal network names (`backend`, `frontend`).

### Redis configuration

- Used as rate-limiter backend (Redis-backed when available, in-memory fallback in dev/testing).
- No TLS configured in compose; plaintext `redis://redis:6379/0`.
- Rate-limiter Lua script runs atomically; if Redis unavailable in production, fail-safe raises 503 (does not silently fall to in-memory).

### Backend environment variables

- Config reads from `os.getenv()`; no hardcoded secrets in source (keys come from compose/env).
- Sensitive env vars in compose: `POSTGRES_PASSWORD`, `DATABASE_URL` (contains password), `REDIS_URL`.
- `GEMINI_API_KEY` not set in compose; expected to be injected at deployment.
- `COOKIE_SECURE` defaults to `"false"` in testing, `"true"` in production.

### CORS and trusted-host

- No CORS configuration observed in backend (FastAPI default allows all origins). Frontend uses `VITE_PROXY_TARGET` pointing to `http://backend:8000`; the Vite dev proxy may add CORS headers. No `cors` middleware visible in backend code.
- Nginx does not set CORS headers; cross-origin requests depend on browser+FastAPI defaults.

### Health and readiness endpoints

- Backend: no explicit health endpoint observed; Docker compose healthcheck uses `python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"` (would need a `/health` route).
- No readiness endpoint observed.

### Container privileges

- No `privileged`, `cap_add`, or `cap_drop` in compose. Default container capabilities apply.

### Exposed ports

- 5432 (Postgres), 6379 (Redis), 8000 (backend), 5173 (frontend), 8080 (nginx) all mapped on host in compose. Not verified in this environment.

### Volume mounts

- `backend_storage:/app/storage` mounted in backend (persistent file storage).
- `postgres_data:/var/lib/postgresql/data` mounted in postgres.
- No tempfs or anonymous volumes for sensitive data.

### Network boundaries

- Docker Compose default bridge network: all services reachable by service name. No external network access defined.

### Backup and restore procedures

- Not scripted in codebase. PostgreSQL data directory volume (`postgres_data`) would be the backup source. No pg_dump, no schedule, no encryption mentioned.

## Regulatory and legal readiness (Indian laws)

### Digital Personal Data Protection Act, 2023 (DPDP Act)

- **Source**: Published by Ministry of Electronics and Information Technology (MeitY). Effective date may vary; rules not fully notified at time of assessment.
- **Applicability**: CareBridge AI processes personal data (names, emails, potentially phone/address) of patients; medical reports are sensitive personal data. The act applies to digital processing of personal data in India, and potentially overseas if related to offering goods/services in India.
- **Potential CareBridge AI impact**: 
  - Patient identity (email, name, phone, address) is collected and stored. 
  - Medical reports and extracted text are sensitive personal data under the IT Act and may be classified as "sensitive personal data or information" (SPDI) under the DPDP Rules.
  - AI consent records and analysis history involve sharing data with an external AI provider (Gemini). The DPDP Act requires valid consent for processing personal data; the application has an opt-in consent mechanism, which is a positive control.
  - Data is stored in SQLite (development) or PostgreSQL (production target). Both are digital processing.
  - Aggregated population health data may be considered anonymized if truly de-identified.
- **Existing technical controls**: 
  - Role-based access (patient/doctor/admin). 
  - Consent opt-in for AI processing. 
  - File validation and size limits. 
  - Audit logging of access events.
- **Gaps**: 
  - No documented data retention policy (DPDP requires specified retention or criteria for deletion). 
  - No data subject access/export endpoint. 
  - No data deletion/mechanism for user-initiated erasure. 
  - Logs include PII (failed login email) without redaction. 
  - No backup retention or destruction policy. 
  - No privacy notice for patients or staff.
- **Action required**: Legal review required. The application is not yet compliant with DPDP Act until retention, access, and erasure mechanisms are implemented and documented.

### Information Technology Act, 2000 and applicable rules

- **IT Act 2003** (amended 2008) and Rules 2011 address data protection, sensitive personal data, and reasonable security practices.
- **Reasonable security practices**: The application implements Argon2id hashing, role-based access, CSRF, file validation, audit logging — these can be cited as part of security practices.
- **Sensitive Personal Data (Rule 3, IT Rules 2011)**: Includes password, financial information, health status, sex, and other specified categories. Medical reports clearly fall here.
- **Gap**: IT Rules 2011 require a privacy policy and grievance officer; neither is documented in the codebase.

### CERT-In directions

- Applicable to intermediaries and systems designated by the Indian government. CareBridge AI, as a health-coordination platform, may be in scope if operated from or targeting India.
- **Gap**: No CERT-In compliance evidence in the codebase.

### Healthcare-sector requirements

- No specific healthcare regulator (e.g., NHSRC, NMC) guidelines observed in the code or documentation. The product's functionality (report understanding, AI explanation) does not currently claim medical device or clinical decision support status, but the AI disclaimer ("not a diagnosis") should be verified with legal counsel.

### Medical device / clinical software considerations

- The application provides AI-generated explanations of medical reports, with an explicit disclaimer that it is not a diagnosis and not a substitute for professional medical advice. If the product's intended functionality expands to include diagnosis, prediction, or treatment recommendations, it would enter medical device regulatory scope.
- **Current status**: AI output is strictly descriptive and includes multiple safety rules prohibiting diagnosis/prescription. This keeps it out of active medical device scope, but a qualified assessment is recommended.

## Summary of privacy findings

- **Positive controls**: Opt-in AI consent; role-gated access; file validation; Argon2id hashing; CSRF on state-changing routes; extracted text labeled with OCR error disclaimer; AI output validated against source; simulated mode labelled; provider credentials backend-only.
- **Medium-risk gaps**: No data retention policy; no user access/export mechanism; no deletion mechanism; audit logs include PII (email) without redaction; profile phone/address may be beyond minimal necessary; no privacy notice; logs may contain sensitive data.
- **High-risk gaps (require legal review)**: DPDP Act compliance (retention, access, erasure); IT Act reasonable security practices documentation; CERT-In applicability; privacy notice for data subjects.
- **Low-risk**: No observed real Gemini API calls without credential; no passwords in responses; CSRF properly implemented (now fixed); session management sound.

## Recommendations

1. **Immediate**: Implement data subject access (export) and deletion requests; define retention periods for each data category; add privacy notice for patients.
2. **Short-term**: Redact PII from audit log metadata (or omit email on failed login); add grievance-handling endpoint; document backup and destruction policy.
3. **Medium-term**: Implement data minimization review for patient profile fields; evaluate if `contact_phone` and `address` are required for the coordination use case.
4. **Legal review**: Engage qualified counsel to assess DPDP Act, IT Act, and CERT-In applicability; confirm whether the product's AI functionality falls within medical device regulations.
5. **Ongoing**: Maintain opt-in AI consent; keep AI output validation and safety rules; keep file validation and size limits.