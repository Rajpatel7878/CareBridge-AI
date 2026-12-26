# Database Data Dictionary - CareBridge AI

## Overview
This document lists all entities, fields, types, constraints, and relationships in the CareBridge AI database.

### Existing Tables (Phase 5)

#### users
| Field | Type | Nullable | Key | Description |
|---|---|---|---|---|
| id | String(36) | No | PK | UUID primary key |
| email | String(255) | No | UK | Unique email, indexed |
| password_hash | String(255) | No | | Argon2id password hash |
| role | String(20) | No | Index | patient, doctor, admin |
| status | String(20) | No | Index | active, inactive |
| email_verified | Boolean | No | | Email verification status |
| created_at | DateTime(tz) | No | | Record creation time |
| updated_at | DateTime(tz) | No | | Last update time |
| last_login_at | DateTime(tz) | Yes | | Last successful login |

#### sessions
| Field | Type | Nullable | Key | Description |
|---|---|---|---|---|
| id | Integer | No | PK | Auto-increment |
| user_id | String(36) | No | FK | References users.id |
| token_hash | String(64) | No | UK | SHA-256 hash of session token |
| csrf_token_hash | String(64) | Yes | | SHA-256 hash of CSRF token |
| created_at | DateTime(tz) | No | | Session creation time |
| last_activity_at | DateTime(tz) | No | | Last activity for idle timeout |
| expires_at | DateTime(tz) | No | | Absolute expiration |
| revoked_at | DateTime(tz) | Yes | | Revocation timestamp |
| ip_address | String(45) | Yes | | Client IP |
| user_agent | String(500) | Yes | | Client user agent |

#### doctor_profiles
| Field | Type | Nullable | Key | Description |
|---|---|---|---|---|
| id | String(36) | No | PK | UUID primary key |
| user_id | String(36) | No | FK/UK | References users.id |
| full_name | String(255) | Yes | | Doctor name |
| specialization | String(255) | Yes | | Medical specialization |
| license_number | String(100) | Yes | | Medical license |
| verification_status | String(20) | No | Index | pending, verified, rejected |
| verified_by | String(36) | Yes | FK | References users.id |
| verified_at | DateTime(tz) | Yes | | Verification timestamp |
| created_at | DateTime(tz) | No | | Record creation time |
| updated_at | DateTime(tz) | No | | Last update time |

#### patient_profiles
| Field | Type | Nullable | Key | Description |
|---|---|---|---|---|
| id | String(36) | No | PK | UUID primary key |
| user_id | String(36) | No | FK/UK | References users.id |
| full_name | String(255) | Yes | | Patient name |
| created_at | DateTime(tz) | No | | Record creation time |
| updated_at | DateTime(tz) | No | | Last update time |

#### audit_events
| Field | Type | Nullable | Key | Description |
|---|---|---|---|---|
| id | String(36) | No | PK | UUID primary key |
| actor_id | String(36) | Yes | FK | References users.id (SET NULL) |
| actor_role | String(20) | Yes | | Role at time of action |
| action | String(100) | No | Index | Action identifier |
| target_type | String(50) | Yes | | Target entity type |
| target_id | String(36) | Yes | Index | Target entity ID |
| outcome | String(20) | No | | success, failure |
| ip_address | String(45) | Yes | | Client IP |
| user_agent | String(500) | Yes | | Client user agent |
| correlation_id | String(64) | Yes | Index | Request correlation |
| metadata_json | JSON | Yes | | Additional metadata |
| created_at | DateTime(tz) | No | Index | Event timestamp |

### New Tables (Phase 6)

#### doctor_patient_assignments
| Field | Type | Nullable | Key | Description |
|---|---|---|---|---|
| id | String(36) | No | PK | UUID primary key |
| patient_id | String(36) | No | FK | References patient_profiles.id |
| doctor_id | String(36) | No | FK | References doctor_profiles.id |
| assigned_by | String(36) | Yes | FK | References users.id (SET NULL) |
| status | String(20) | No | Index | active, inactive |
| assigned_at | DateTime(tz) | No | | Assignment timestamp |
| effective_from | DateTime(tz) | Yes | | Effective start date |
| effective_until | DateTime(tz) | Yes | | Effective end date |
| reason | String(500) | Yes | | Assignment reason |
| created_at | DateTime(tz) | No | | Record creation |
| updated_at | DateTime(tz) | No | | Last update |
| **Unique** | | | | patient_id + doctor_id + status |

#### medical_reports
| Field | Type | Nullable | Key | Description |
|---|---|---|---|---|
| id | String(36) | No | PK | UUID primary key |
| patient_id | String(36) | No | FK | References patient_profiles.id |
| uploaded_by | String(36) | Yes | FK | References users.id (SET NULL) |
| original_filename | String(255) | No | | Original file name |
| storage_key | String(500) | No | | Storage path/key |
| mime_type | String(100) | No | | File MIME type |
| file_size | BigInteger | No | | File size in bytes |
| file_hash | String(64) | Yes | | File checksum |
| document_type | String(50) | Yes | | Report type classification |
| description | String(500) | Yes | | Report description |
| upload_status | String(20) | No | Index | uploaded, pending, processing, completed |
| review_status | String(20) | No | Index | pending, reviewed |
| uploaded_at | DateTime(tz) | No | | Upload timestamp |
| updated_at | DateTime(tz) | No | | Last update time |

#### consent_records
| Field | Type | Nullable | Key | Description |
|---|---|---|---|---|
| id | String(36) | No | PK | UUID primary key |
| patient_id | String(36) | No | FK | References patient_profiles.id |
| report_id | String(36) | Yes | FK | References medical_reports.id (CASCADE) |
| consent_type | String(50) | No | Index | Type of consent |
| purpose | String(200) | No | | Purpose of consent |
| status | String(20) | No | Index | granted, withdrawn |
| granted_at | DateTime(tz) | Yes | | Consent granted time |
| withdrawn_at | DateTime(tz) | Yes | | Consent withdrawn time |
| withdrawal_reason | String(500) | Yes | | Reason for withdrawal |
| recorded_by | String(36) | Yes | FK | References users.id (SET NULL) |
| policy_version | String(50) | Yes | | Policy version at consent |
| created_at | DateTime(tz) | No | | Record creation time |

#### document_processing_records
| Field | Type | Nullable | Key | Description |
|---|---|---|---|---|
| id | String(36) | No | PK | UUID primary key |
| report_id | String(36) | No | FK/UK | References medical_reports.id (CASCADE) |
| consent_at | DateTime(tz) | Yes | | Consent timestamp |
| processing_started_at | DateTime(tz) | Yes | | Processing start |
| processing_completed_at | DateTime(tz) | Yes | | Processing completion |
| extraction_method | String(30) | Yes | | pdf_text, ocr |
| ocr_status | String(20) | No | Index | pending, success, failed, not_applicable |
| ai_status | String(20) | No | Index | pending, success, unavailable, not_requested |
| review_status | String(20) | No | Index | pending, reviewed |
| failure_reason | String(500) | Yes | | Failure description |
| error_code | String(50) | Yes | | Error code |
| created_at | DateTime(tz) | No | | Record creation |
| updated_at | DateTime(tz) | No | | Last update |

#### report_extractions
| Field | Type | Nullable | Key | Description |
|---|---|---|---|---|
| id | String(36) | No | PK | UUID primary key |
| report_id | String(36) | No | FK/UK | References medical_reports.id (CASCADE) |
| extraction_method | String(30) | No | | pdf_text, ocr |
| extracted_text | Text | Yes | | Extracted content |
| page_count | Integer | Yes | | Number of pages |
| language_hint | String(10) | Yes | | Detected language |
| confidence | Float | Yes | | Extraction confidence |
| created_at | DateTime(tz) | No | | Record creation |
| updated_at | DateTime(tz) | No | | Last update |

#### ai_analysis_records
| Field | Type | Nullable | Key | Description |
|---|---|---|---|---|
| id | String(36) | No | PK | UUID primary key |
| report_id | String(36) | No | FK/UK | References medical_reports.id (CASCADE) |
| processing_record_id | String(36) | Yes | FK | References document_processing_records.id (SET NULL) |
| consent_record_id | String(36) | Yes | FK | References consent_records.id (SET NULL) |
| model_provider | String(50) | No | | AI provider name |
| model_name | String(100) | No | | Model identifier |
| analysis_mode | String(20) | No | Index | simulated, real |
| analysis_status | String(20) | No | Index | pending, completed, failed |
| structured_result | JSON | Yes | | Structured AI output |
| input_hash | String(64) | Yes | | Input content hash |
| created_at | DateTime(tz) | No | | Record creation |
| completed_at | DateTime(tz) | Yes | | Analysis completion |

#### doctor_reviews
| Field | Type | Nullable | Key | Description |
|---|---|---|---|---|
| id | String(36) | No | PK | UUID primary key |
| report_id | String(36) | No | FK | References medical_reports.id (CASCADE) |
| doctor_id | String(36) | No | FK | References doctor_profiles.id (CASCADE) |
| review_status | String(30) | No | Index | pending, reviewed, additional_info_requested |
| clinical_notes | Text | Yes | | Doctor's clinical notes |
| reviewed_at | DateTime(tz) | Yes | | Review timestamp |
| created_at | DateTime(tz) | No | | Record creation |
| updated_at | DateTime(tz) | No | | Last update |

#### clinical_notes
| Field | Type | Nullable | Key | Description |
|---|---|---|---|---|
| id | String(36) | No | PK | UUID primary key |
| patient_id | String(36) | No | FK | References patient_profiles.id (CASCADE) |
| doctor_id | String(36) | No | FK | References doctor_profiles.id (CASCADE) |
| note | Text | No | | Clinical note content |
| created_at | DateTime(tz) | No | | Record creation |
| updated_at | DateTime(tz) | No | | Last update |

#### referrals
| Field | Type | Nullable | Key | Description |
|---|---|---|---|---|
| id | String(36) | No | PK | UUID primary key |
| patient_id | String(36) | No | FK | References patient_profiles.id (CASCADE) |
| referring_doctor_id | String(36) | Yes | FK | References doctor_profiles.id (SET NULL) |
| referred_doctor_id | String(36) | Yes | FK | References doctor_profiles.id (SET NULL) |
| reason | Text | No | | Referral reason |
| destination | String(255) | Yes | | Referral destination |
| status | String(20) | No | Index | created, pending, in_progress, completed, cancelled |
| created_at | DateTime(tz) | No | | Record creation |
| updated_at | DateTime(tz) | No | | Last update |
| completed_at | DateTime(tz) | Yes | | Completion time |
| cancellation_reason | String(500) | Yes | | Cancellation reason |

#### appointments
| Field | Type | Nullable | Key | Description |
|---|---|---|---|---|
| id | String(36) | No | PK | UUID primary key |
| patient_id | String(36) | No | FK | References patient_profiles.id (CASCADE) |
| doctor_id | String(36) | Yes | FK | References doctor_profiles.id (SET NULL) |
| referral_id | String(36) | Yes | FK | References referrals.id (SET NULL) |
| title | String(255) | No | | Appointment title |
| scheduled_at | DateTime(tz) | No | | Scheduled time |
| duration_minutes | Integer | No | | Duration in minutes |
| appointment_status | String(20) | No | Index | scheduled, confirmed, completed, cancelled, rescheduled |
| appointment_type | String(50) | Yes | | Appointment type |
| notes | String(500) | Yes | | Notes |
| location | String(255) | Yes | | Location |
| created_at | DateTime(tz) | No | | Record creation |
| updated_at | DateTime(tz) | No | | Last update |
| cancelled_at | DateTime(tz) | Yes | | Cancellation time |

#### follow_ups
| Field | Type | Nullable | Key | Description |
|---|---|---|---|---|
| id | String(36) | No | PK | UUID primary key |
| patient_id | String(36) | No | FK | References patient_profiles.id (CASCADE) |
| doctor_id | String(36) | Yes | FK | References doctor_profiles.id (SET NULL) |
| related_report_id | String(36) | Yes | FK | References medical_reports.id (SET NULL) |
| related_referral_id | String(36) | Yes | FK | References referrals.id (SET NULL) |
| title | String(255) | No | | Follow-up title |
| due_at | DateTime(tz) | No | | Due date/time |
| status | String(20) | No | Index | pending, completed, cancelled, overdue |
| notes | Text | Yes | | Notes |
| created_at | DateTime(tz) | No | | Record creation |
| updated_at | DateTime(tz) | No | | Last update |
| completed_at | DateTime(tz) | Yes | | Completion time |

#### notifications
| Field | Type | Nullable | Key | Description |
|---|---|---|---|---|
| id | String(36) | No | PK | UUID primary key |
| recipient_user_id | String(36) | No | FK | References users.id (CASCADE) |
| notification_type | String(50) | No | Index | Notification type |
| title | String(255) | No | | Notification title |
| message | Text | No | | Notification message |
| related_entity_type | String(50) | Yes | | Related entity type |
| related_entity_id | String(36) | Yes | Index | Related entity ID |
| read_at | DateTime(tz) | Yes | Index | Read timestamp |
| metadata_json | JSON | Yes | | Additional metadata |
| created_at | DateTime(tz) | No | Index | Record creation |

#### operational_priority_assessments
| Field | Type | Nullable | Key | Description |
|---|---|---|---|---|
| id | String(36) | No | PK | UUID primary key |
| patient_id | String(36) | No | FK | References patient_profiles.id (CASCADE) |
| entity_type | String(30) | No | Index | report, referral, appointment, followup |
| entity_id | String(36) | No | Index | Related entity ID |
| priority_level | String(20) | No | Index | low, medium, high, urgent |
| score | Float | Yes | | Priority score |
| factors_json | JSON | Yes | | Contributing factors |
| assessed_at | DateTime(tz) | No | | Assessment time |
| assessed_by | String(36) | Yes | FK | References users.id (SET NULL) |
| explanation | Text | Yes | | Assessment explanation |
| created_at | DateTime(tz) | No | | Record creation |