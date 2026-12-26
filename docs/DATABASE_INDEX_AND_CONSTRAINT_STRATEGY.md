# Database Index and Constraint Strategy - CareBridge AI

## Overview
This document describes the indexing and constraint strategy for the CareBridge AI database.

### Constraints

#### Unique Constraints
- users.email (unique index)
- patient_profiles.user_id (unique)
- doctor_profiles.user_id (unique)
- sessions.token_hash (unique)
- medical_reports: none (patient can have multiple reports)
- document_processing_records.report_id (unique - 1:1 with report)
- report_extractions.report_id (unique - 1:1 with report)
- ai_analysis_records.report_id (unique - 1:1 with report)
- doctor_patient_assignments: patient_id + doctor_id + status (unique)

#### Foreign Key Constraints
All relationships use foreign keys with appropriate cascade rules (see DATABASE_RELATIONSHIP_DESIGN.md).

#### Check Constraints
- Valid role values: patient, doctor, admin (enforced at application layer)
- Valid status values: enforced at application layer
- Valid priority levels: low, medium, high, urgent
- Valid consent status: granted, withdrawn
- Valid appointment duration: positive integer
- Valid file size: positive integer

### Indexes

#### Primary Key Indexes (automatic)
- All tables: id PK

#### Foreign Key Indexes
- sessions.user_id
- doctor_patient_assignments.patient_id, doctor_id, assigned_by
- medical_reports.patient_id, uploaded_by
- consent_records.patient_id, report_id, recorded_by
- document_processing_records.report_id
- report_extractions.report_id
- ai_analysis_records.report_id, processing_record_id, consent_record_id
- doctor_reviews.report_id, doctor_id
- clinical_notes.patient_id, doctor_id
- referrals.patient_id, referring_doctor_id, referred_doctor_id
- appointments.patient_id, doctor_id, referral_id
- follow_ups.patient_id, doctor_id, related_report_id, related_referral_id
- notifications.recipient_user_id, related_entity_id
- operational_priority_assessments.patient_id, assessed_by
- audit_events.actor_id, target_id

#### Status and Date Indexes
- users.role, users.status
- doctor_profiles.verification_status
- medical_reports.upload_status, review_status
- consent_records.status, consent_type
- document_processing_records.ocr_status, ai_status, review_status
- doctor_reviews.review_status
- referrals.status
- appointments.appointment_status
- follow_ups.status
- notifications.read_at
- operational_priority_assessments.priority_level, entity_type
- audit_events.action, created_at

#### Composite Indexes (recommended for production)
- medical_reports: (patient_id, upload_status)
- referrals: (patient_id, status)
- appointments: (patient_id, appointment_status, scheduled_at)
- follow_ups: (patient_id, status, due_at)
- notifications: (recipient_user_id, read_at, created_at)
- audit_events: (actor_id, created_at)

### PostgreSQL-Specific Considerations

- Partial unique indexes can be used for "at most one active assignment per patient"
- JSON type uses native PostgreSQL JSONB
- TIMESTAMPTZ for timezone-aware datetimes
- Consider GIN indexes for JSONB fields if queried frequently

### SQLite Limitations

- CHECK constraints with enum values need application-level enforcement
- Partial unique indexes not supported in older SQLite versions
- JSON type stored as TEXT in SQLite
- Foreign key enforcement requires PRAGMA foreign_keys=ON