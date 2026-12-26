# Database Architecture - CareBridge AI

## 1. Purpose

This document defines the database architecture for CareBridge AI based on Phase 2 requirements. It is a design reference; no production migrations are performed in Phase 3.

## 2. Database Strategy

- PostgreSQL in production and staging.
- SQLite for local development and selected tests.
- SQLAlchemy 2 ORM with Alembic migrations.
- Avoid PostgreSQL-only features unless guarded; test compatibility.
- Use UUID primary keys for user-facing entities.

## 3. Entity Overview

The following entities are required based on Phase 2 requirements.

### users
- Purpose: Authentication and identity for all roles.
- Fields: id (UUID PK), email (unique), password_hash, role (patient/doctor/admin), status (active/inactive), created_at, updated_at, last_login_at.
- FKs: none.
- Relationships: one-to-one with patient_profiles or doctor_profiles.
- Constraints: email unique and not null; role enum.
- Indexes: email, role, status.
- Sensitive: email, password_hash.
- Retention: account lifecycle per policy.

### patient_profiles
- Purpose: Patient personal and health profile.
- Fields: id (UUID PK), user_id (FK users), full_name, date_of_birth, gender, phone, address, preferred_language, emergency_contact, created_at, updated_at.
- FKs: user_id -> users.id (unique).
- Relationships: belongs to user; has many reports, consent_records, appointments, referrals, followups, notifications, priority_assessments.
- Constraints: user_id unique and not null.
- Indexes: user_id.
- Sensitive: name, DOB, phone, address, emergency contact.
- Retention: per health data policy.

### doctor_profiles
- Purpose: Doctor professional profile and verification.
- Fields: id (UUID PK), user_id (FK users), full_name, specialization, license_number, verification_status (pending/verified/rejected), verified_by (FK users), verified_at, created_at, updated_at.
- FKs: user_id -> users.id (unique); verified_by -> users.id (nullable).
- Relationships: belongs to user; has many patient_assignments, reviews, referrals, appointments, followups.
- Constraints: user_id unique; verification_status enum.
- Indexes: user_id, verification_status.
- Sensitive: name, license number.
- Retention: professional record retention.

### admin_profiles
- Purpose: Administrator profile (optional, may reuse user).
- Fields: id (UUID PK), user_id (FK users), full_name, created_at, updated_at.
- FKs: user_id -> users.id (unique).
- Relationships: belongs to user.
- Constraints: user_id unique.
- Indexes: user_id.
- Sensitive: name.
- Retention: per account policy.

### patient_doctor_assignments
- Purpose: Assignment history between patients and doctors.
- Fields: id (UUID PK), patient_id (FK patient_profiles), doctor_id (FK doctor_profiles), assigned_by (FK users), assigned_at, unassigned_at (nullable), status (active/inactive), reason.
- FKs: patient_id, doctor_id, assigned_by.
- Relationships: belongs to patient and doctor.
- Constraints: at most one active assignment per patient (partial unique index).
- Indexes: patient_id, doctor_id, status.
- Sensitive: assignment relationship (health data adjacency).
- Retention: history preserved.

### medical_reports
- Purpose: Uploaded medical report metadata and status.
- Fields: id (UUID PK), patient_id (FK patient_profiles), uploaded_by (FK users), original_filename, storage_key, mime_type, file_size, file_hash, status (uploaded/pending_consent/processing/extracted/ocr_failed/ai_available/ai_unavailable/reviewed), uploaded_at, updated_at.
- FKs: patient_id, uploaded_by.
- Relationships: belongs to patient; has one document_processing_record, one extraction_record, one ai_analysis_record, many reviews.
- Constraints: patient_id not null; status enum.
- Indexes: patient_id, status, uploaded_at.
- Sensitive: file content and metadata (health data).
- Retention: per document retention policy.

### document_processing_records
- Purpose: Processing timeline and status history.
- Fields: id (UUID PK), report_id (FK medical_reports, unique), consent_at (nullable), processing_started_at (nullable), processing_completed_at (nullable), ocr_status (pending/success/failed/not_applicable), ai_status (pending/success/unavailable/not_requested), review_status (pending/reviewed), failure_reason (nullable), updated_at.
- FKs: report_id.
- Relationships: belongs to report.
- Constraints: report_id unique.
- Indexes: report_id, ocr_status, ai_status.
- Sensitive: failure reason may include details; keep minimal.
- Retention: tied to report.

### consent_records
- Purpose: Consent decisions with scope and history.
- Fields: id (UUID PK), patient_id (FK patient_profiles), report_id (FK medical_reports, nullable for general), scope (processing/ai_external/etc), decision (granted/withdrawn), decided_at, decided_by (FK users), withdrawal_reason (nullable), created_at.
- FKs: patient_id, report_id, decided_by.
- Relationships: belongs to patient and optionally report.
- Constraints: patient_id not null; decision enum.
- Indexes: patient_id, report_id, decision, decided_at.
- Sensitive: consent evidence.
- Retention: legal retention.

### report_extractions
- Purpose: Extracted text and metadata from reports.
- Fields: id (UUID PK), report_id (FK medical_reports, unique), extraction_method (pdf_text/ocr), extracted_text, page_count, language_hint, confidence (nullable), created_at, updated_at.
- FKs: report_id.
- Relationships: belongs to report.
- Constraints: report_id unique.
- Indexes: report_id.
- Sensitive: extracted health data.
- Retention: tied to report.

### ai_analysis_records
- Purpose: AI-generated explanations, clearly labelled.
- Fields: id (UUID PK), report_id (FK medical_reports, unique), model_name, prompt_version, input_hash, structured_output (JSON), raw_output (nullable, restricted), status (available/unavailable/failed), created_at, completed_at.
- FKs: report_id.
- Relationships: belongs to report.
- Constraints: report_id unique; status enum.
- Indexes: report_id, status.
- Sensitive: AI output (health data); raw output restricted.
- Retention: tied to report.

### doctor_reviews
- Purpose: Doctor review decisions and notes.
- Fields: id (UUID PK), report_id (FK medical_reports), doctor_id (FK doctor_profiles), decision (reviewed/additional_info_requested/rejected), notes, reviewed_at, created_at, updated_at.
- FKs: report_id, doctor_id.
- Relationships: belongs to report and doctor.
- Constraints: report_id + doctor_id (or one review per report) per policy.
- Indexes: report_id, doctor_id, reviewed_at.
- Sensitive: clinical notes (health data).
- Retention: clinical record retention.

### clinical_notes
- Purpose: Additional coordination notes by doctors.
- Fields: id (UUID PK), patient_id (FK patient_profiles), doctor_id (FK doctor_profiles), note, created_at, updated_at.
- FKs: patient_id, doctor_id.
- Relationships: belongs to patient and doctor.
- Constraints: patient_id, doctor_id not null.
- Indexes: patient_id, doctor_id, created_at.
- Sensitive: health data.
- Retention: clinical record retention.

### referrals
- Purpose: Referral records.
- Fields: id (UUID PK), patient_id (FK patient_profiles), doctor_id (FK doctor_profiles), reason, destination, status (created/pending/in_progress/completed/cancelled), created_at, updated_at, cancelled_at (nullable), cancellation_reason (nullable).
- FKs: patient_id, doctor_id.
- Relationships: belongs to patient and doctor.
- Constraints: status enum; valid transitions enforced in service.
- Indexes: patient_id, doctor_id, status, created_at.
- Sensitive: health data.
- Retention: clinical record retention.

### appointments
- Purpose: Appointment records.
- Fields: id (UUID PK), patient_id (FK patient_profiles), doctor_id (FK doctor_profiles, nullable), title, scheduled_at, status (scheduled/confirmed/completed/cancelled/rescheduled), location (nullable), notes (nullable), created_at, updated_at, cancelled_at (nullable).
- FKs: patient_id, doctor_id.
- Relationships: belongs to patient and optionally doctor.
- Constraints: status enum.
- Indexes: patient_id, doctor_id, scheduled_at, status.
- Sensitive: health data.
- Retention: clinical record retention.

### followups
- Purpose: Follow-up tracking.
- Fields: id (UUID PK), patient_id (FK patient_profiles), doctor_id (FK doctor_profiles), title, due_date, status (pending/in_progress/completed/overdue/cancelled), notes (nullable), created_at, updated_at, completed_at (nullable).
- FKs: patient_id, doctor_id.
- Relationships: belongs to patient and doctor.
- Constraints: status enum.
- Indexes: patient_id, doctor_id, due_date, status.
- Sensitive: health data.
- Retention: clinical record retention.

### notifications
- Purpose: User notifications.
- Fields: id (UUID PK), user_id (FK users), type, title, body, read_at (nullable), created_at, metadata (JSON, nullable).
- FKs: user_id.
- Relationships: belongs to user.
- Constraints: user_id not null.
- Indexes: user_id, read_at, created_at.
- Sensitive: may reference health data; keep body minimal.
- Retention: per notification policy.

### priority_assessments
- Purpose: Operational priority records with explanations.
- Fields: id (UUID PK), entity_type (report/referral/appointment/followup), entity_id (UUID), priority_level (low/medium/high/urgent), score (numeric), factors (JSON), assessed_at, assessed_by (FK users, nullable for system), override_reason (nullable), overridden_by (FK users, nullable), overridden_at (nullable).
- FKs: assessed_by, overridden_by.
- Relationships: polymorphic reference to entity.
- Constraints: entity_type enum; priority_level enum.
- Indexes: entity_type, entity_id, priority_level, assessed_at.
- Sensitive: operational, minimal health data.
- Retention: operational record retention.

### audit_events
- Purpose: Append-only audit log.
- Fields: id (UUID PK), actor_id (FK users, nullable for system), actor_role, action, target_type, target_id (nullable), outcome (success/failure), ip_address (nullable), user_agent (nullable), correlation_id, metadata (JSON), created_at.
- FKs: actor_id.
- Relationships: belongs to actor (optional).
- Constraints: action not null; append-only (no updates/deletes at app level).
- Indexes: actor_id, action, target_type, target_id, created_at, correlation_id.
- Sensitive: metadata must avoid raw health data; store references.
- Retention: legal/audit retention.

## 4. Cross-Cutting Design

### Data Isolation
- Every patient-owned record includes patient_id.
- Queries filter by patient_id for patient role.
- Doctor queries filter by assignment.
- No cross-patient joins without explicit authorization.

### Referential Integrity
- Foreign keys enforced at DB level.
- Cascade rules defined per relationship (e.g., soft delete patients, restrict report deletion).
- Assignment history preserved (no cascade delete on assignments).

### Indexing Strategy
- Index all foreign keys.
- Index status and date fields used in filtering and sorting.
- Composite indexes for common query patterns (patient_id + status).

### Sensitive Information
- Mark sensitive columns; restrict access in repositories.
- Avoid storing unnecessary medical detail.
- Store file content in private storage, not DB.

### Retention and Deletion
- Retention periods defined before production (open question).
- Prefer soft delete for patient and report records.
- Audit events are append-only and retained per legal policy.

## 5. Mermaid ER Diagram

See `DATABASE_ER_DIAGRAM.md`.

## 6. Implementation Boundary

Phase 3 does not create production migrations or the full schema. This document guides Phases 4-20.
