# Phase 16 — Healthcare Data Privacy Assessment: Data Inventory

## Data inventory methodology

This inventory catalogs data categories within CareBridge AI as implemented in the codebase. All data originates from the application's models, endpoints, and services. The purpose is to document what data exists, where it flows, and which roles can access it. No new data is collected.

## Data categories

### 1. Account and identity information

- **Data type**: User account records — `id` (UUID), `email` (unique, normalized lowercase), `password_hash` (Argon2id), `role` (`patient`/`doctor`/`admin`), `status` (`active`), `email_verified` (bool), `created_at`, `last_login_at`, `updated_at`.
- **Purpose**: Authenticate and authorize users; distinguish roles for RBAC.
- **Created by**: Registration endpoint `/api/v1/auth/register`; admin can bootstrap optional account.
- **Stored in**: SQLAlchemy `users` table via `backend/app/models/user.py`.
- **Accessible by**:
  - All roles can read own email/role via `GET /api/v1/auth/me`.
  - Admins can read all users through admin API routes.
  - Doctors/patients cannot read other users' passwords or full records.
- **Shared externally**: No. Email used for login only.
- **Retention**: As long as account is active; deleted via cascade on `User` delete (SQLAlchemy `cascade="all, delete-orphan"` on sessions, profiles).
- **Privacy risk**: Email is PII; enumeration risk if registration is open.
- **Safeguards**: Unique constraint on email; password hashing; role-based access.

### 2. Patient profile information

- **Data type**: `PatientProfile` — `id`, `user_id` (FK), `full_name`, `contact_phone`, `address`.
- **Purpose**: Store patient-identifying details linked to user account.
- **Created by**: Auto-created during `create_user` when role = "patient".
- **Stored in**: `patient_profiles` table; one-to-one with `users`.
- **Accessible by**:
  - The owning patient via `GET /api/v1/patients/me`.
  - Doctors assigned to that patient via active `DoctorPatientAssignment`.
  - Admins via admin API.
- **Shared externally**: No.
- **Retention**: Linked to patient account; deleted on account deletion.
- **Privacy risk**: Phone and address are PII.
- **Safeguards**: Ownership enforced via `patient_id` FK; role checks on every route.

### 3. Medical documents

- **Data type**: `MedicalReport` — `id` (UUID), `patient_id` (FK), `uploaded_by` (FK to User, SET NULL), `original_filename` (original client filename), `storage_key` (UUID-based filename), `mime_type` (`application/pdf` or `image/jpeg`/`image/png`), `file_size` (BigInteger), `file_hash` (SHA-256 hex), `document_type` (optional enum), `description` (optional), `upload_status` (`uploaded`/`processed`), `review_status` (`pending`/`in_review`/`approved`), `uploaded_at`, `updated_at`.
- **Purpose**: Persist uploaded medical files and metadata.
- **Created by**: `POST /api/v1/reports/upload` (patient).
- **Stored in**: `medical_reports` table; file saved to storage path (`./storage` by default, configurable).
- **Accessible by**:
  - Owner patient: own reports only.
  - Assigned doctor: verified + active assignment.
  - Admin: all.
- **Shared externally**: No. Files stored on server; download requires auth.
- **Retention**: As long as account active; retention policy not defined in code.
- **Privacy risk**: Full document content is PHI.
- **Safeguards**: MIME + magic-byte validation; file-size limit (10 MB config); UUID-based storage keys; path traversal guard added in Phase 16.

### 4. Extracted document text

- **Data type**: `ReportExtraction` — `id`, `report_id` (FK), `extraction_method` (pdf_text/pdf_ocr/pdf_text_ocr/ocr), `extracted_text` (Text, may contain OCR errors), `page_count` (int), `language_hint` (`eng`), `confidence` (float, optional), `created_at`, `updated_at`.
- **Purpose**: Machine-extracted text from PDFs/images for AI analysis and display.
- **Created by**: Document processing pipeline `process_report_extraction` → `extract_document`.
- **Stored in**: `report_extractions` table; linked to `MedicalReport.id`.
- **Accessible by**:
  - Owner patient via `GET /api/v1/reports/{id}/processing`.
  - Assigned doctor via same endpoint (reads extraction).
  - Admin via admin routes.
- **Shared externally**: Text is sent to AI provider (Gemini/simulated) when consent is granted. See AI consent section.
- **Retention**: Tied to report; deletion of report cascades.
- **Privacy risk**: Contains PHI extracted from documents.
- **Safeguards**: Extraction status recorded; text truncated to config `extraction_max_chars` (200000). AI output validated against source text.

### 5. Clinical notes

- **Data type**: `DoctorReview` — `id`, `report_id` (FK), `doctor_id` (FK), `review_status`, `reviewed_at`, `comments` (optional text), `created_at`.
- **Purpose**: Doctor's qualitative review of a report.
- **Created by**: Doctor actions (not fully specified in code review; assumed via admin/doctor UI).
- **Stored in**: `doctor_reviews` table; linked to `MedicalReport`.
- **Accessible by**:
  - Report patient: own report shows review status but not necessarily comments (not exposed in API surface seen).
  - Assigned doctor: own reviews.
  - Admin: all.
- **Shared externally**: No.
- **Retention**: Linked to report.
- **Privacy risk**: Contains clinical opinion/PHI.
- **Safeguards**: Authorization at route level.

### 6. Appointments

- **Data type**: `Appointment` — `id`, `patient_id` (FK), `doctor_id` (FK), `title`, `scheduled_at`, `appointment_status`, `created_at`.
- **Purpose**: Schedule clinical appointments.
- **Created by**: Frontend/UI; backend endpoint `POST /api/v1/appointments/`.
- **Stored in**: `appointments` table.
- **Accessible by**:
  - Owner patient: `GET /api/v1/patients/me/activity` includes own appointments.
  - Assigned doctor: `GET /api/v1/doctors/me/activity` includes own appointments.
  - Admin: all via activity endpoints.
- **Shared externally**: No.
- **Retention**: As long as record exists.
- **Privacy risk**: Scheduling PHI.
- **Safeguards**: Role-gated routes.

### 7. Referrals

- **Data type**: `Referral` — `id`, `patient_id` (FK), `referring_doctor_id` (FK), `status` (enum), `created_at`.
- **Purpose**: Track patient referrals to other providers.
- **Created by**: Doctor or admin actions.
- **Stored in**: `referrals` table.
- **Accessible by**:
  - Owner patient: via activity endpoint.
  - Referring doctor: own referrals.
  - Assigned doctor/other doctors: role-dependent.
  - Admin: all.
- **Shared externally**: No.
- **Retention**: As per policy.
- **Privacy risk**: PHI.
- **Safeguards**: Role checks.

### 8. Follow-ups

- **Data type**: `FollowUp` — `id`, `patient_id` (FK), `doctor_id` (FK), `title`, `status`, `created_at`.
- **Purpose**: Track clinical follow-up actions.
- **Created by**: Doctor or admin actions.
- **Stored in**: `follow_ups` table.
- **Accessible by**:
  - Owner patient: activity endpoint.
  - Owner doctor: activity endpoint.
  - Admin: all.
- **Retention**: As per policy.
- **Privacy risk**: PHI.
- **Safeguards**: Role checks.

### 9. AI consent records

- **Data type**: `ConsentRecord` — `id`, `patient_id` (FK), `report_id` (FK), `consent_type` (`external_ai_processing`), `purpose` (`Allow CareBridge AI to send extracted report text to the external AI provider (Google Gemini) to produce a labelled explanation.`), `status` (`granted`/`withdrawn`), `granted_at`, `withdrawn_at` (nullable), `withdrawal_reason` (nullable), `policy_version` (`ai-consent-v1`), `recorded_by` (FK to User), `created_at`.
- **Purpose**: Record explicit patient consent for external AI processing of their report text.
- **Created by**: `POST /api/v1/reports/{id}/ai/consent` (patient grants) or `withdraw_ai_consent`.
- **Stored in**: `consent_records` table.
- **Accessible by**:
  - Owner patient: own consent records via activity; consent status via `GET /api/v1/reports/{id}/ai/consent`.
  - Assigned doctor: can view report but consent state may limit AI analysis.
  - Admin: all.
- **Shared externally**: Consent status does not leave the system directly; however, granting consent enables AI provider to receive data. Provider is backend-only; no secrets sent to frontend.
- **Retention**: As long as report exists; withdrawn consents preserved (status=withdrawn, withdrawn_at set).
- **Privacy risk**: Without consent, AI analysis cannot proceed. With consent, data leaves backend to external provider.
- **Safeguards**: Patient-only grant/withdrawal; consent checked immediately before provider call; withdrawal removes active consent; simulated mode clearly labelled.

### 10. AI analysis output and evidence

- **Data type**: `AIAnalysisRecord` — `id`, `report_id` (FK), `patient_id` (FK), `requested_by` (FK to User), `processing_record_id` (FK), `consent_record_id` (FK), `model_provider` (`gemini`/`simulated`), `model_name`, `analysis_mode` (`real`/`simulated`), `analysis_status` (`PENDING_CONSENT`/`QUEUED`/`PROCESSING`/`COMPLETED`/`FAILED`/`CANCELLED`), `input_hash` (SHA-256 hex of truncated extracted text), `structured_result` (JSON, validated output), `error_category` (optional), `duration_ms` (optional), `prompt_version`, `schema_version`, `created_at`, `completed_at`.
- **Purpose**: Persist AI analysis request, result, and metadata for audit and history.
- **Created by**: `run_ai_analysis` service function.
- **Stored in**: `ai_analysis_records` table.
- **Accessible by**:
  - Owner patient: own analysis via `GET /api/v1/reports/{id}/ai/analysis` and history.
  - Assigned doctor: can view analysis of assigned reports.
  - Admin: all.
- **Shared externally**: `structured_result` contains AI explanation; may include summaries/findings. Provider receives only extracted text under consent.
- **Retention**: As long as report exists; historical records preserved even after consent withdrawal.
- **Privacy risk**: Contains AI-generated text about patient data; disclaimer present (`AI-generated explanation — not a diagnosis`).
- **Safeguards**: Input hash for dedup; output validated against source text; safety rules prohibit diagnosis/prescription; simulated mode labelled.

### 11. Notifications

- **Data type**: `Notification` — `id`, `recipient_user_id` (FK), `title`, `message` (optional), `read_at` (nullable), `created_at`.
- **Purpose**: Alert users of events (new report, consent granted/withdrawn, etc.).
- **Created by**: System events (report upload, consent actions, etc.).
- **Stored in**: `notifications` table.
- **Accessible by**:
  - Recipient user: own notifications via `GET /api/v1/patients/me/activity` or `GET /api/v1/doctors/me/activity`.
  - Admin: all.
- **Retention**: As long as `read_at` is null or within policy.
- **Privacy risk**: Minimal; titles/messages may contain PHI (e.g., "New report uploaded").
- **Safeguards**: Role-gated access.

### 12. Audit events

- **Data type**: `AuditEvent` — `id`, `actor_id`, `actor_role`, `action`, `target_type`, `target_id`, `outcome`, `ip_address`, `user_agent`, `metadata_json` (key-value), `created_at`.
- **Purpose**: Log security-relevant events (logins, logouts, report access, consent grant/withdrawal, document processing).
- **Created by**: `record_audit` function called from auth, document processing, AI analysis, consent services.
- **Stored in**: `audit_events` table.
- **Accessible by**: Admin only (no public endpoint observed; internal).
- **Retention**: As per policy; not explicitly pruned.
- **Privacy risk**: May contain IP, user agent, and metadata with PII (e.g., email on failed login).
- **Safeguards**: Audit service records events; metadata currently includes email on login failure (F-04 flagged).

### 13. Operational priority records

- **Data type**: `OperationalPriorityAssessment` — `id`, `patient_id` (FK), `rule_id`, `rule_version`, `score`, `status`, `created_at`, `updated_at`.
- **Purpose**: Queue patients by operational priority for scheduling/coordination.
- **Created by**: `safe_reassess_patient` service function; triggered on report upload.
- **Stored in**: `operational_priority_assessments` table.
- **Accessible by**:
  - Assigned doctor: via `GET /api/v1/doctors/me/assigned-patients` and activity.
  - Admin: via admin operational priorities endpoints.
  - Patient: own summary may include priority.
- **Retention**: As per policy.
- **Privacy risk**: Priority score may reflect social determinants or clinical flags.
- **Safeguards**: Role-gated access; SLA fields in config.

### 14. Population-health aggregates

- **Data type**: PopulationHealth dashboard data — aggregated metrics (not a single model class visible in code review; inferred from architecture).
- **Purpose**: Aggregate population metrics for administrative view.
- **Created by**: Backend services; data aggregated from reports, appointments, etc.
- **Stored in**: Not a single table; derived from queries on `medical_reports`, `appointments`, etc.
- **Accessible by**: Admin via `GET /api/v1/admin/population-health` (architecture referenced).
- **Retention**: As configured.
- **Privacy risk**: Aggregated data is de-identified by design; risk low if aggregation is correct.
- **Safeguards**: Aggregation logic; no individual records exposed.

### 15. Logs, backups and temporary files

- **Logs**: Python `logging` output (request IDs, timestamps, messages) written to stdout; may include PII (see F-04, F-12). No log rotation config visible.
- **Backups**: Not configured in codebase; Docker volume `postgres_data` in compose; pg_dump not scripted.
- **Temporary files**: Storage service writes to `./storage`; no explicit temp-file cleanup observed beyond deletion of report files.
- **Retention**: Undefined.
- **Privacy risk**: Logs may contain emails, session hashes; backups may expose all stored data.
- **Safeguards**: None documented; operational concern.

## Data minimization assessment

- **Unnecessary data**: `contact_phone` and `address` in patient profile are collected but may not be essential for core AI coordination; however, they are part of the user profile model and removing them would be a schema change beyond Phase 16 scope.
- **AI consent is opt-in**: No AI processing occurs without explicit patient consent. Consent can be withdrawn. ✅
- **File validation**: MIME + magic bytes enforce allowed types only. ✅
- **No passwords or secrets in logs**: Deliberate (security.py); audit metadata flags. ✅
- **Retention gaps**: No automated cleanup of old audit events, old revoked sessions (retention_days=7 configurable in session_cleanup.py). No documented data-retention policy.
- **Backup gaps**: No backup expiration or encryption policy in code.

## Privacy principles assessment

| Principle | Status | Evidence |
|-----------|--------|----------|
| Purpose limitation | Mostly met | Data collected for specific functions (auth, reports, AI consent, appointments). |
| Data minimization | Partially met | Profile fields include phone/address; AI consent is opt-in. |
| Transparency | Partially met | Consent UI requires explicit agreement; no plain-language privacy notice in code. |
| Consent and user choice | Met | Explicit grant/withdrawal of AI consent; patient-controlled. |
| Access control | Met | Role-gated routes throughout; ownership checks on reports. |
| Data accuracy | Not assessed | No accuracy validation in extraction or AI output beyond schema rules. |
| Storage limitation | Not met | No retention periods defined; backups undefined. |
| Accountability | Partially met | Audit events logged; metadata includes PII in some paths (flagged). |
| Secure processing | Mostly met | File validation, Argon2id hashing, CSRF, HTPPS-dependent cookie Secure flag. |
| User rights and grievance handling | Not met | No export/deletion API beyond what accounts provide; no grievance endpoint. |
| Secure processing | Partially met | See secure processing column. |

## Summary

- Total data categories documented: 15.
- Data types containing PHI: medical reports, extracted text, clinical notes, appointments, referrals, follow-ups, operational priorities, audit events, notifications.
- Opt-in AI consent: functional and patient-controlled. ✅
- No real Gemini API keys in source (env-configured only). ✅
- Retention and deletion policies: not defined in code; gap for legal review. ⚠️
- Audit logging includes PII in some paths (failed login email); flagged. ⚠️
- Requires legal/privacy review for DPDP compliance (see Phase 16 regulatory assessment).