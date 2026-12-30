# Population Health Data Sources

Date: 2026-12-29

## 1. Stored tables and fields used

| Table / model | Fields used for aggregates | Used by |
| --- | --- | --- |
| `users` (`User`) | `id`, `status` | Active/inactive patient counts |
| `patient_profiles` (`PatientProfile`) | `id`, `user_id`, `created_at` | Total/active/inactive patients, patient registrations trend, priority total/unassessed denominators |
| `doctor_profiles` (`DoctorProfile`) | `id`, `verification_status` | Verified doctor count |
| `doctor_patient_assignments` (`DoctorPatientAssignment`) | `patient_id`, `doctor_id`, `status` | Active assigned/unassigned patients |
| `medical_reports` (`MedicalReport`) | `id`, `patient_id`, `review_status`, `uploaded_at` | Report counts, engagement, report upload trend |
| `doctor_reviews` (`DoctorReview`) | `report_id`, `review_status`, `reviewed_at` | Reports reviewed trend (distinct report per bucket) |
| `referrals` (`Referral`) | `status`, `created_at`, `completed_at` | Referral counts/rates, referral status distribution, referral trends |
| `appointments` (`Appointment`) | `appointment_status`, `scheduled_at` | Appointment counts/rates, appointment status distribution, appointment activity trend |
| `follow_ups` (`FollowUp`) | `status`, `created_at`, `completed_at`, `due_at` | Follow-up counts, overdue calculation, follow-up status distribution, completed trend |
| `operational_priority_assessments` (`OperationalPriorityAssessment`) | `priority_level`, `assessment_status` | Current operational priority distribution |
| `audit_events` (`AuditEvent`) | Existing audit mechanism | `population_health.viewed` access audit events |

No external data sources, third-party analytics services, mock datasets or
generated demographic estimates are used.

## 2. Sensitive fields explicitly excluded

None of the following are selected, returned, rendered, logged in audit
metadata or used to infer metrics:

- Patient identifiers exposed at row level (`PatientProfile.id`,
  `PatientProfile.user_id`), or any list of patient records.
- Patient names, emails, phone numbers or addresses (`full_name`,
  `contact_phone`, `address`, `users.email`).
- Report filenames, storage keys, descriptions or uploaded document content.
- Extracted report text and OCR content (`report_extractions`).
- AI analysis records, AI prompt/response content or AI metadata.
- Doctor review clinical notes (`DoctorReview.clinical_notes`).
- Referral reason, destination or cancellation reason.
- Appointment title, notes or location.
- Follow-up title or notes.
- Clinical notes or any other clinical record table.

## 3. Handling of missing or unreliable fields

- Structured demographic fields do not exist, so they are not derived from
  names, addresses or other free text.
- `PatientProfile.address` is free text and is not parsed, geocoded or
  normalized. No geographic map or region grouping is produced.
- `PatientProfile.created_at` and account `status` are the only patient
  dimensions used.
- Optional completion timestamps are checked for null and status consistency;
  inconsistent rows do not create fabricated counts.
- Unexpected status strings already stored in the database are preserved in
  distribution responses rather than silently dropped.

## 4. Database schema and migration status

- No table, column, index or migration is added in Phase 14.
- Current Alembic head remains `a7b8c9d0e1f2`.
- Existing indexes on status and timestamp-related workflow fields continue to
  support aggregate filtering; the service uses database-side aggregate
  queries rather than loading rows into application memory.
