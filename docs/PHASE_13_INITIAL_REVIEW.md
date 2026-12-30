# Phase 13 Initial Review — Operational Prioritization and Auditability

Date: 2026-12-28

## Scope of audit

Reviewed:

- `docs/PHASE_12_COMPLETION_REPORT.md`, `docs/PHASE_12_REMEDIATION_REPORT.md`,
  `docs/PHASE_11_COMPLETION_REPORT.md`, `docs/AI_DATA_RETENTION_AND_DELETION_POLICY.md`
- Database models and Alembic migrations (`backend/app/models/`,
  `backend/alembic/versions/`)
- Patient, doctor and admin endpoints (`backend/app/api/v1/endpoints/`)
- Assignment/verification logic (`admin.py`, `doctors.py`, `deps.py`)
- Appointment, referral, follow-up, notification and report/review services
- `AuditEvent` model and `record_audit` utility
- Existing doctor/admin dashboards and i18n files
- Authentication, RBAC, CSRF and object-level authorization helpers
- Existing tests (`backend/tests/`, `frontend/src/test/`, `frontend/e2e/`)

## 1. Existing operational priority-related models

`OperationalPriorityAssessment` already exists (created in Phase 6 migration
`c6c40bdf8b4e`). Existing columns:

- `id`, `patient_id` (FK `patient_profiles.id`, cascade delete)
- `entity_type`, `entity_id` (polymorphic reference, no hard FK)
- `priority_level`, `score`, `factors_json`
- `assessed_at`, `assessed_by` (FK `users.id`, set null)
- `explanation`, `created_at`

It has no rule identifier/version, no previous-priority link, no lifecycle
status, no override fields, and no trigger field. Phase 13 extends this table
instead of creating a duplicate history table.

## 2. Existing assessment history

- No dedicated history endpoint existed.
- Rows were never appended by any service; no priority algorithm existed.
- Phase 7/9 reports deferred the priority algorithm.
- Phase 13 adds append-only rows: each reassessment inserts a new row and marks
  the prior current row `superseded` without altering its original priority or
  reasons.

## 3. Existing override and audit behavior

- `OperationalPriorityAssessment` comment/design notes mentioned override, but
  no override API or service existed.
- `AuditEvent` + `record_audit()` exist and are used across admin, review,
  referral, appointment, follow-up and AI flows.
- Phase 13 adds `operational_priority.assessed`, `operational_priority.overridden`
  and `operational_priority.recalculated` audit events (metadata only, no
  medical content).

## 4. Existing appointment/referral/follow-up status fields

- `MedicalReport.review_status` (`pending` default) and `uploaded_at`
- `FollowUp.status` (`pending`, `completed`, `overdue`), `due_at`
- `Referral.status` (`created`, `pending`, `accepted`, `completed`, `cancelled`,
  `rejected`), `created_at`
- `Appointment.appointment_status` (`scheduled`, `completed`, `cancelled`),
  `scheduled_at`

These provide the documented workflow facts for deterministic rules.

## 5. Existing API endpoints that can be reused

- `/api/v1/admin/dashboard`, `/api/v1/admin/operations`
- `/api/v1/admin/audit-events`
- `/api/v1/admin/assignments` and `/assignments/{id}/deactivate`
- `/api/v1/doctors/me/assigned-patients`
- `/api/v1/doctors/me/reports`
- `/api/v1/reports/{id}/reviews`, `/api/v1/referrals`, `/api/v1/appointments`,
  `/api/v1/follow-ups`
- Auth dependencies: `get_current_user`, `require_roles`, `verify_csrf`

Phase 13 adds new read/write endpoints under `/api/v1/admin/operational-priorities`
and `/api/v1/doctors/me/operational-priorities`.

## 6. Missing features

1. Deterministic operational priority rules and reason generation.
2. Priority assessment service with duplicate prevention and targeted
   recalculation.
3. Append-only priority history fields and override workflow.
4. Admin and doctor priority queue APIs with filters, pagination and summaries.
5. Frontend admin queue/detail/override/history UI and doctor queue UI.
6. Reassessment triggers on workflow events.
7. English/Hindi translations for the new UI.
8. Tests and documentation for the above.

## 7. Database migration risks

- `operational_priority_assessments` already exists in deployed schema; add
  columns with defaults to avoid breaking existing rows.
- `assessment_status` is `NOT NULL` with server default `active` for safe
  backfill of existing rows.
- `is_override` is `NOT NULL` with server default false.
- `overridden_by` is a nullable FK to `users.id` with `ON DELETE SET NULL`.
- SQLite requires `batch_alter_table` for constraint changes; migration uses it.
- Downgrade drops only Phase 13 columns and indexes.

## 8. Security and privacy risks

- Priority queue must not expose full extracted report text, clinical notes or
  AI output.
- Doctors must only see patients with an active assignment and verified status.
- Patients must not access administrative queues.
- CSRF must protect recalculation and override POST routes.
- Overrides must require an admin, a mandatory reason, and an append-only row
  plus audit event.
- Priority must never use diagnosis, AI output, demographics or hidden scores.

## Conclusion

Extending `OperationalPriorityAssessment` is sufficient and avoids duplicate
models. All new behavior is additive and follows existing conventions.
