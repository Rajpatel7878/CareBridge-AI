# Admin Workflow Verification

## 1. Admin login

- POST /api/v1/auth with admin credentials → session cookie.
- Admin redirects to /admin dashboard.

## 2. Admin dashboard

- GET /api/v1/admin/dashboard → overview with system health summary.
- Sidebar navigation includes: Population Health, User Management, Doctor Verification, Patient Assignment, Referral/Appointment/Follow-up oversight, Operational Priority Queue.

## 3. User management

- GET /api/v1/admin/users → list all users with role and status.
- PATCH /api/v1/admin/users/{id} → update user status (active/inactive/suspended).
- Verify role changes propagate to RBAC checks.

## 4. Doctor verification

- GET /api/v1/admin/doctors → list doctors with verification_status (verified/pending/rejected).
- PATCH /api/v1/admin/doctors/{id} → update verification_status.
- Audit event recorded with action doctor.verified or doctor.rejected.

## 5. Patient assignment and reassignment

- GET /api/v1/admin/assignments → list all DoctorPatientAssignment rows.
- PATCH /api/v1/admin/assignments/{id} → reassign patient to different doctor or change assignment status.
- Verify doctor access changes immediately: doctor cannot see newly unassigned patient; new doctor can see newly assigned patient.
- Audit event recorded with action assignment.reassigned.

## 6. Referral and appointment oversight

- GET /api/v1/admin/referrals → list all referrals with status.
- GET /api/v1/admin/appointments → list all appointments with status.
- Filter by date range, patient, doctor, status.
- PATCH updates to change referral/appointment status.

## 7. Follow-up oversight

- GET /api/v1/admin/follow-ups → list all follow-ups with status.
- Filter by patient, doctor, status (pending/completed/overdue).
- PATCH to mark follow-up completed; removes from active operational workload.

## 8. Operational priority queue

- GET /api/v1/admin/operations → list operational priority assessments.
- Filter by priority_level, assessment_status, patient.
- Manual priority override: admin enters mandatory reason; overrides current priority.
- Override preserves history in audit trail.

## 9. Manual priority override with mandatory reason

- Admin clicks "Override priority" on assessment row.
- Form requires override reason text field (mandatory).
- Admin selects new priority level.
- POST /api/v1/admin/operational-priorities/{id}/override → applies override.
- Audit event recorded with action operational_priority.overridden, includes reason text.

## 10. Priority assessment history and audit events

- GET /api/v1/admin/operations/{id}/history → audit trail for that assessment.
- Each change (assessment, override, recalculation) creates an AuditEvent row.
- Viewable in UI with timestamps, actor, action, and reason (if override).

## 11. Population Health Dashboard

- GET /api/v1/admin/population-health/summary → aggregate metrics.
- GET /api/v1/admin/population-health/trends → time-series data.
- GET /api/v1/admin/population-health/workflows → workflow distribution.
- GET /api/v1/admin/population-health/referrals-appointments → referral and appointment aggregates.
- GET /api/v1/admin/population-health/priority-distribution → priority level distribution.
- GET /api/v1/admin/population-health/breakdowns → grouped breakdowns (minimum group size 5; honest unavailable response if no groups qualify).
- All responses contain not_clinical: true, disclaimer, definitions_version.
- Date range filters: 7d, 30d, 90d, 12m, custom (validated: start <= end, no future dates, max 366 days).
- No patient-level data exported.

## 12. Aggregate trends and date filters

- Trends endpoint supports 7d/30d/90d/12m and custom date ranges.
- Monthly rollup computed in SQL for day-level granularity then rolled to month in Python for portability.
- All metrics traceable to existing database fields.

## 13. Admin audit records

- All admin actions create AuditEvent rows.
- Event fields: action, target_type, target_id, details (JSON), created_at.
- Viewable via admin audit trail endpoint.
- No patient identifiers in audit detail text for population health actions.

## Security checks

- All admin-only endpoints return 403 for patient or doctor roles.
- RBAC require_roles("admin") on every admin route.
- CSRF protection on all state-changing admin requests.
- Rate limiting applied to admin login and admin API calls.
- Safe API error responses (no stack traces, safe messages only).