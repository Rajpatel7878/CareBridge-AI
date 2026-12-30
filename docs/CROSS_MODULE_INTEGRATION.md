# Cross-Module Integration Verification

## 1. Report upload updates report counts and operational workload

- When a patient uploads a report, MedicalReport row created with review_status=pending.
- Backend increments report totals; operational_priority_assessment may be reassessed on next scheduled run.
- Population health endpoints (/summary, /trends, /workflows) reflect new count on next query.
- Doctor sees updated report awaiting review count on dashboard.
- Verified in Phase 14 browser E2E: changing report count appears in summary and trend charts.

## 2. Doctor report review updates report status and operational priority

- Doctor views report → sets review_status=reviewed (or pending/rejected).
- PATCH /api/v1/reports/{id}/review updates review_status and records reviewed_at.
- If report was part of an active operational priority assessment, status change may trigger reassessment.
- Population health priority-distribution endpoint reflects updated counts.
- Verified in Phase 14: doctor review changes summary metrics.

## 3. Follow-up completion removes the completed task from active operational workload

- FollowUp status changed from pending to completed via PATCH /api/v1/follow-ups/{id}.
- Operational priority assessment linked to patient may be reassessed on next scheduler run.
- Population health operational_workload total decrements when a follow-up completes.
- Verified in Phase 13/14 E2E: completed follow-up removed from active queue.

## 4. Referral updates affect referral metrics and priority assessment

- Referral status changed (created → pending → accepted → completed/cancelled/rejected).
- PATCH /api/v1/referrals/{id}/status updates the status field.
- Completed referrals increment completed_referrals aggregate in population health.
- Referral reason and status affect patient operational priority assessment.
- Verified in Phase 14: referral status changes appear in summary and workflow distribution.

## 5. Appointment updates affect appointment metrics and operational priority

- Appointment status changed (scheduled → completed/cancelled).
- PATCH /api/v1/appointments/{id}/status updates status.
- Completed appointments increment completed_appointments aggregate.
- Appointment activity contributes to operational workload trends.
- Verified in Phase 14: appointment status changes appear in summary and trends.

## 6. Patient assignment changes affect doctor access and workload

- DoctorPatientAssignment status changed (active → inactive) or patient reassigned to different doctor.
- Frontend doctor dashboard filters patients by active assignment only.
- Doctor loses access to patients reassigned away; new doctor gains access.
- Operational priority assessments tied to patient remain; reassessment may change priority level.
- Verified in RBAC checks: doctor cannot access patient after assignment deactivated.

## 7. Admin override updates current operational priority while preserving history

- Admin uses manual override on operational priority assessment.
- Override reason mandatory; new priority level selected.
- Current priority_level field updated; assessment_status set to overridden.
- Audit event recorded; history viewable.
- Population health priority-distribution reflects new override status.
- Verified in Phase 13/14: override changes UI and API; history preserved.

## 8. Population health analytics reflect persisted workflow changes

- All population health endpoints read from persisted database state.
- Summary, trends, workflows, referrals-appointments, priority-distribution, breakdowns all show current counts.
- No cached or stale values; each query reads live database.
- Verified in Phase 14: date range changes update all chart cards consistently.

## 9. No inconsistent or stale status values

- Backend validates status transitions before persisting.
- Cascade deletes: patient deleted → assignments deleted → reports/referrals/appointments/follow-ups handled via DB constraints.
- Audit events preserved regardless of downstream changes.
- Verified in pytest suite: inconsistent data scenarios (pending report with reviewed row, completed status without timestamp, duplicate current assessments) are tested and expected behavior documented.

## 10. Consent history preservation

- ConsentRecord rows persist grant/withdrawal timestamps.
- AI analysis checks consent before running; withdrawn consent prevents future processing.
- Consent history viewable in patient profile section.

## 11. Audit history preservation

- All state changes create AuditEvent rows.
- Immutable: cannot be deleted, only queried.
- Preserved across migrations; Alembic head includes audit table.