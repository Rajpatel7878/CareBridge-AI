# Phase 14 Initial Review — Population Health Intelligence and Localization

Date: 2026-12-29
Status: Review completed before implementation.

## 1. Inputs reviewed

- `docs/PHASE_13_COMPLETION_REPORT.md` and `docs/PHASE_13_TEST_REPORT.md`
  (Phase 13 approved; Docker runtime verification still pending).
- Existing patient, doctor, admin, assignment, report, review, referral,
  appointment, follow-up, operational-priority, user and audit models under
  `backend/app/models/`.
- Existing APIs under `backend/app/api/v1/`, including `/admin/dashboard`,
  `/admin/operations`, operational-priority endpoints and workflow endpoints.
- Existing migration history. Current Alembic head: `a7b8c9d0e1f2`.
- Authentication, RBAC dependencies (`require_roles`), CSRF verification,
  `record_audit` audit design and existing privacy controls.
- Existing admin dashboards and analytics: `AdminAnalyticsPage` at
  `/admin/analytics` uses `/api/v1/admin/operations`. No charting library is
  installed in the frontend.
- English and Hindi localization files and the existing language selector.
- `docs/POPULATION_HEALTH_REQUIREMENTS.md` and the Phase 14 specification.

## 2. Findings

### 2.1 Existing data available for traceable aggregates

| Area | Existing persisted fields found |
| --- | --- |
| Patients | `PatientProfile.created_at`, `PatientProfile.user_id`; account state via `User.status` (`active`, `inactive`, `suspended`) |
| Doctors | `DoctorProfile.verification_status` (`verified`, `pending`, `rejected`) |
| Assignments | `DoctorPatientAssignment.patient_id`, `status` (`active`, `inactive`) |
| Reports | `MedicalReport.review_status` (`pending`, `reviewed`), `uploaded_at` |
| Reviews | `DoctorReview.review_status`, `reviewed_at`, `report_id` |
| Referrals | `Referral.status` (`created`, `pending`, `accepted`, `completed`, `cancelled`, `rejected`), `created_at`, `completed_at` |
| Appointments | `Appointment.appointment_status` (`scheduled`, `completed`, `cancelled`), `scheduled_at` |
| Follow-ups | `FollowUp.status` (`pending`, `completed`, `overdue`), `created_at`, `completed_at`, `due_at` |
| Operational priority | `OperationalPriorityAssessment.priority_level`, `assessment_status` (`active`, `overridden`, `superseded`), `assessed_at` |
| Audit | `AuditEvent` with existing `record_audit` helper |

### 2.2 Demographic and geographic limitation

- No structured age, date-of-birth, sex, gender, race, ethnicity, or diagnosis
  fields exist.
- `PatientProfile.address` and `contact_phone` are optional free-text fields
  and must not be parsed or inferred for analytics.
- Therefore no reliable approved geographic or demographic breakdown exists.
  The breakdown endpoint returns an honest unavailable response and a reusable
  small-group suppression helper (minimum group size 5) is provided and tested.

### 2.3 Existing analytics and duplication check

- Existing admin dashboard/operations endpoints remain unchanged.
- No population-health analytics service, model or API existed before Phase 14.
- No new database model or migration is required; existing tables can be
  aggregated with SQL `COUNT` and `GROUP BY`.
- Existing `/admin/analytics` page remains in place. A dedicated
  `/admin/population-health` page is added to the Admin sidebar.

### 2.4 Security and audit baseline

- Admin-only routes use `require_roles("admin")`.
- Read-only analytics endpoints use GET and return aggregate counts/rates only.
- Sensitive analytics access is audited with existing `record_audit` using
  action `population_health.viewed`, target type `population_health`, and
  non-patient metadata (endpoint and validated range filters).
- CSRF protection already applies to state-changing requests; Phase 14 adds no
  state-changing population-health operations and no export endpoint.

### 2.5 Frontend and localization baseline

- React + Vite + TypeScript + Tailwind, React Router, react-i18next.
- No chart dependency; Phase 14 uses custom accessible SVG/CSS components to
  avoid new dependencies.
- Existing language selection is stored in `localStorage` under `cb_language`.
- New keys are added under root keys `populationHealth` and `population` in
  both `en.json` and `hi.json`.

### 2.6 Deployment constraint

- Docker Desktop and WSL are not installed, the user is not an administrator,
  and hardware virtualization is disabled. The full Compose stack cannot be
  run on this host. Existing validated Docker configuration is preserved and
  runtime verification remains documented as pending.

## 3. Decisions taken

1. Implement aggregate-only admin endpoints:
   `/summary`, `/trends`, `/workflows`, `/referrals-appointments`,
   `/priority-distribution`, `/breakdowns`.
2. Return `not_clinical: true`, a disclaimer and `definitions_version` in
   responses. Rates are `null` when the denominator is zero.
3. Support `7d`, `30d`, `90d`, `12m` and validated custom date ranges (maximum
   366 days, no future dates). Group by day in SQL and roll up to month in
   Python for SQLite/PostgreSQL portability.
4. Do not return patient-level records, names, emails, phones, addresses,
   report text, clinical notes, reasons or AI content.
5. Do not fabricate demographic/geographic data. Provide a reusable
   `suppress_small_groups` helper with minimum group size 5 for future approved
   dimensions.
6. Build a dedicated responsive Admin Population Health page with custom
   accessible trend charts and distribution lists, date filtering, loading,
   empty, error and retry states, plus complete English/Hindi keys.
7. Add tests for metrics, boundaries, empty/inconsistent data, aggregation,
   privacy, authorization, cross-role access, localization, responsive layout
   and browser E2E. Run SQLite, PostgreSQL and browser checks.
