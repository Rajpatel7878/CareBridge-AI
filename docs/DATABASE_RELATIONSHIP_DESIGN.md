# Database Relationship Design - CareBridge AI

## Overview
This document describes the relationship design for the CareBridge AI database.

### Key Relationships

#### User to Profile (1:1)
- User → PatientProfile (optional, cascade delete)
- User → DoctorProfile (optional, cascade delete)
- User → SessionRecord (one-to-many, cascade delete)
- User → Notification (one-to-many, cascade delete)

#### Doctor-Patient Assignment (M:N via junction)
- DoctorProfile ↔ PatientProfile via DoctorPatientAssignment
- Assignment history preserved (no cascade delete on assignments)
- Unique constraint: patient_id + doctor_id + status

#### Patient to Reports (1:M)
- PatientProfile → MedicalReport (cascade delete)
- MedicalReport → DocumentProcessingRecord (1:1, cascade delete)
- MedicalReport → ReportExtraction (1:1, cascade delete)
- MedicalReport → AIAnalysisRecord (1:1, cascade delete)
- MedicalReport → ConsentRecord (1:M, cascade delete)
- MedicalReport → DoctorReview (1:M, cascade delete)

#### Patient to Coordination (1:M)
- PatientProfile → Referral (cascade delete)
- PatientProfile → Appointment (cascade delete)
- PatientProfile → FollowUp (cascade delete)
- PatientProfile → ClinicalNote (cascade delete)
- PatientProfile → OperationalPriorityAssessment (cascade delete)

#### Doctor to Coordination (1:M)
- DoctorProfile → DoctorReview (cascade delete)
- DoctorProfile → ClinicalNote (cascade delete)
- DoctorProfile → Referral (as referring_doctor, cascade delete)
- DoctorProfile → Referral (as referred_doctor, SET NULL)
- DoctorProfile → Appointment (nullable, SET NULL)
- DoctorProfile → FollowUp (nullable, SET NULL)

### Foreign Key Cascade Rules

| Parent | Child | Cascade Rule |
|---|---|---|
| User | SessionRecord | CASCADE |
| User | PatientProfile | CASCADE |
| User | DoctorProfile | CASCADE |
| User | Notification | CASCADE |
| User | AuditEvent.actor_id | SET NULL |
| User | MedicalReport.uploaded_by | SET NULL |
| User | ConsentRecord.recorded_by | SET NULL |
| User | DoctorPatientAssignment.assigned_by | SET NULL |
| User | OperationalPriorityAssessment.assessed_by | SET NULL |
| PatientProfile | MedicalReport | CASCADE |
| PatientProfile | ConsentRecord | CASCADE |
| PatientProfile | ClinicalNote | CASCADE |
| PatientProfile | Referral | CASCADE |
| PatientProfile | Appointment | CASCADE |
| PatientProfile | FollowUp | CASCADE |
| PatientProfile | DoctorPatientAssignment | CASCADE |
| PatientProfile | OperationalPriorityAssessment | CASCADE |
| DoctorProfile | DoctorPatientAssignment | CASCADE |
| DoctorProfile | DoctorReview | CASCADE |
| DoctorProfile | ClinicalNote | CASCADE |
| DoctorProfile | Referral (referring) | CASCADE |
| DoctorProfile | Referral (referred) | SET NULL |
| DoctorProfile | Appointment | SET NULL |
| DoctorProfile | FollowUp | SET NULL |
| MedicalReport | DocumentProcessingRecord | CASCADE |
| MedicalReport | ReportExtraction | CASCADE |
| MedicalReport | AIAnalysisRecord | CASCADE |
| MedicalReport | ConsentRecord | CASCADE |
| MedicalReport | DoctorReview | CASCADE |
| MedicalReport | FollowUp.related_report | SET NULL |
| Referral | Appointment | SET NULL |
| Referral | FollowUp.related_referral | SET NULL |
| DocumentProcessingRecord | AIAnalysisRecord.processing_record | SET NULL |
| ConsentRecord | AIAnalysisRecord.consent_record | SET NULL |

### Polymorphic References (No FK)

- OperationalPriorityAssessment: entity_type + entity_id (no hard FK)
- Notification: related_entity_type + related_entity_id (no hard FK)
- AuditEvent: target_type + target_id (no hard FK)