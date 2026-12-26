# Database ER Diagram - CareBridge AI (Phase 6)

## Overview
This document contains the Mermaid ER diagram for the CareBridge AI data model, including all Phase 5 and Phase 6 entities.

## ER Diagram

```mermaid
erDiagram
    USERS {
        string id PK
        string email UK
        string password_hash
        string role
        string status
        boolean email_verified
        datetime created_at
        datetime updated_at
    }

    SESSIONS {
        int id PK
        string user_id FK
        string token_hash UK
        string csrf_token_hash
        datetime created_at
        datetime last_activity_at
        datetime expires_at
        datetime revoked_at
        string ip_address
        string user_agent
    }

    PATIENT_PROFILES {
        string id PK
        string user_id FK
        string full_name
        datetime created_at
        datetime updated_at
    }

    DOCTOR_PROFILES {
        string id PK
        string user_id FK
        string full_name
        string specialization
        string license_number
        string verification_status
        string verified_by FK
        datetime verified_at
        datetime created_at
        datetime updated_at
    }

    AUDIT_EVENTS {
        string id PK
        string actor_id FK
        string actor_role
        string action
        string target_type
        string target_id
        string outcome
        string correlation_id
        datetime created_at
    }

    DOCTOR_PATIENT_ASSIGNMENTS {
        string id PK
        string patient_id FK
        string doctor_id FK
        string assigned_by FK
        string status
        datetime assigned_at
        datetime effective_from
        datetime effective_until
        string reason
        datetime created_at
        datetime updated_at
    }

    MEDICAL_REPORTS {
        string id PK
        string patient_id FK
        string uploaded_by FK
        string original_filename
        string storage_key
        string mime_type
        bigint file_size
        string file_hash
        string document_type
        string upload_status
        string review_status
        datetime uploaded_at
        datetime updated_at
    }

    CONSENT_RECORDS {
        string id PK
        string patient_id FK
        string report_id FK
        string consent_type
        string purpose
        string status
        datetime granted_at
        datetime withdrawn_at
        string withdrawal_reason
        string recorded_by FK
        string policy_version
        datetime created_at
    }

    DOCUMENT_PROCESSING_RECORDS {
        string id PK
        string report_id FK
        datetime consent_at
        datetime processing_started_at
        datetime processing_completed_at
        string extraction_method
        string ocr_status
        string ai_status
        string review_status
        string failure_reason
        string error_code
        datetime created_at
        datetime updated_at
    }

    REPORT_EXTRACTIONS {
        string id PK
        string report_id FK
        string extraction_method
        text extracted_text
        int page_count
        string language_hint
        float confidence
        datetime created_at
        datetime updated_at
    }

    AI_ANALYSIS_RECORDS {
        string id PK
        string report_id FK
        string processing_record_id FK
        string consent_record_id FK
        string model_provider
        string model_name
        string analysis_mode
        string analysis_status
        json structured_result
        string input_hash
        datetime created_at
        datetime completed_at
    }

    DOCTOR_REVIEWS {
        string id PK
        string report_id FK
        string doctor_id FK
        string review_status
        text clinical_notes
        datetime reviewed_at
        datetime created_at
        datetime updated_at
    }

    CLINICAL_NOTES {
        string id PK
        string patient_id FK
        string doctor_id FK
        text note
        datetime created_at
        datetime updated_at
    }

    REFERRALS {
        string id PK
        string patient_id FK
        string referring_doctor_id FK
        string referred_doctor_id FK
        text reason
        string destination
        string status
        datetime created_at
        datetime updated_at
        datetime completed_at
        string cancellation_reason
    }

    APPOINTMENTS {
        string id PK
        string patient_id FK
        string doctor_id FK
        string referral_id FK
        string title
        datetime scheduled_at
        int duration_minutes
        string appointment_status
        string appointment_type
        string notes
        string location
        datetime created_at
        datetime updated_at
        datetime cancelled_at
    }

    FOLLOW_UPS {
        string id PK
        string patient_id FK
        string doctor_id FK
        string related_report_id FK
        string related_referral_id FK
        string title
        datetime due_at
        string status
        text notes
        datetime created_at
        datetime updated_at
        datetime completed_at
    }

    NOTIFICATIONS {
        string id PK
        string recipient_user_id FK
        string notification_type
        string title
        text message
        string related_entity_type
        string related_entity_id
        datetime read_at
        json metadata_json
        datetime created_at
    }

    OPERATIONAL_PRIORITY_ASSESSMENTS {
        string id PK
        string patient_id FK
        string entity_type
        string entity_id
        string priority_level
        float score
        json factors_json
        datetime assessed_at
        string assessed_by FK
        text explanation
        datetime created_at
    }

    USERS ||--o{ SESSIONS : "has"
    USERS ||--o| PATIENT_PROFILES : "has"
    USERS ||--o| DOCTOR_PROFILES : "has"
    USERS ||--o{ NOTIFICATIONS : "receives"
    USERS ||--o{ AUDIT_EVENTS : "acts"

    PATIENT_PROFILES ||--o{ DOCTOR_PATIENT_ASSIGNMENTS : "assigned via"
    DOCTOR_PROFILES ||--o{ DOCTOR_PATIENT_ASSIGNMENTS : "assigned via"

    PATIENT_PROFILES ||--o{ MEDICAL_REPORTS : "owns"
    USERS ||--o{ MEDICAL_REPORTS : "uploads"

    MEDICAL_REPORTS ||--|| DOCUMENT_PROCESSING_RECORDS : "has"
    MEDICAL_REPORTS ||--o{ CONSENT_RECORDS : "consented via"
    MEDICAL_REPORTS ||--o| REPORT_EXTRACTIONS : "extracted as"
    MEDICAL_REPORTS ||--o{ AI_ANALYSIS_RECORDS : "analyzed as"
    MEDICAL_REPORTS ||--o{ DOCTOR_REVIEWS : "reviewed via"

    PATIENT_PROFILES ||--o{ CONSENT_RECORDS : "grants"
    PATIENT_PROFILES ||--o{ CLINICAL_NOTES : "has"
    PATIENT_PROFILES ||--o{ REFERRALS : "has"
    PATIENT_PROFILES ||--o{ APPOINTMENTS : "has"
    PATIENT_PROFILES ||--o{ FOLLOW_UPS : "has"
    PATIENT_PROFILES ||--o{ OPERATIONAL_PRIORITY_ASSESSMENTS : "has"

    DOCTOR_PROFILES ||--o{ DOCTOR_REVIEWS : "performs"
    DOCTOR_PROFILES ||--o{ CLINICAL_NOTES : "writes"
    DOCTOR_PROFILES ||--o{ REFERRALS : "refers"
    DOCTOR_PROFILES ||--o{ APPOINTMENTS : "schedules"
    DOCTOR_PROFILES ||--o{ FOLLOW_UPS : "creates"

    REFERRALS ||--o{ APPOINTMENTS : "generates"
    REFERRALS ||--o{ FOLLOW_UPS : "generates"

    DOCUMENT_PROCESSING_RECORDS ||--o{ AI_ANALYSIS_RECORDS : "processed by"
    CONSENT_RECORDS ||--o{ AI_ANALYSIS_RECORDS : "consented by"

    USERS ||--o{ DOCTOR_PATIENT_ASSIGNMENTS : "assigns"
```

## Notes

- All primary keys are String(36) UUIDs except sessions (auto-increment Integer)
- All timestamps are timezone-aware (DateTime(timezone=True))
- Foreign keys use ON DELETE CASCADE or SET NULL as documented
- Soft delete preferred for patient and report records
- Audit events are append-only
- OperationalPriorityAssessment uses polymorphic reference (entity_type + entity_id) without hard FK