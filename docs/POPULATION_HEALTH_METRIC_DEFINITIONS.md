# Population Health Metric Definitions

Date: 2026-12-29
Definitions version: `1.0`

All metrics are computed from stored CareBridge AI data for administrators.
They describe administrative and workflow activity only. They are not clinical
outcomes, diagnoses, predictions or medical advice.

## 1. Rate rule

For every rate:

- Calculation: completed records / total records in the same category.
- Returned value: rounded to 4 decimal places; the UI displays one decimal
  percent (for example `0.5833` -> `58.3%`).
- If the denominator is zero, the API returns `null` and the UI shows
  "Not available".
- Rates are workflow completion rates, not clinical outcome rates.

## 2. Snapshot metrics (`GET /summary`)

| Metric | Data source | Calculation and inclusion/exclusion | Window | Known limitations |
| --- | --- | --- | --- | --- |
| `patients.total` | `patient_profiles` | `COUNT(*)` | Current snapshot | Deleted patients are absent |
| `patients.active` | `patient_profiles` joined to `users` | Count profiles whose user `status = 'active'` | Current snapshot | Suspended/inactive are not active |
| `patients.inactive` | derived | `max(0, total - active)` | Current snapshot | Includes both `inactive` and `suspended`; exact split is not shown |
| `patients.assigned` | `doctor_patient_assignments` | `COUNT(DISTINCT patient_id)` where assignment `status = 'active'` | Current snapshot | Any active assignment counts once, even with multiple doctors |
| `patients.unassigned` | derived | `max(0, total patients - assigned patients)` | Current snapshot | Based on active assignments only |
| `doctors.verified` | `doctor_profiles` | Count where `verification_status = 'verified'` | Current snapshot | Pending/rejected doctors excluded |
| `reports.total` | `medical_reports` | `COUNT(*)` | Current snapshot | All stored reports |
| `reports.pending_review` | `medical_reports` | Count where `review_status = 'pending'` | Current snapshot | Status field only; does not measure SLA age |
| `reports.reviewed` | `medical_reports` | Count where `review_status = 'reviewed'` | Current snapshot | Status field only |
| `referrals.total` | `referrals` | `COUNT(*)` | Current snapshot | All statuses |
| `referrals.pending` | `referrals` | Count where status is `created` or `pending` | Current snapshot | Accepted referrals are not counted here |
| `referrals.completed` | `referrals` | Count where status is `completed` | Current snapshot | Current status only |
| `appointments.total` | `appointments` | `COUNT(*)` | Current snapshot | All statuses |
| `appointments.pending` | `appointments` | Count where `appointment_status = 'scheduled'` | Current snapshot | No separate "pending" status exists |
| `appointments.completed` | `appointments` | Count where `appointment_status = 'completed'` | Current snapshot | Current status only |
| `follow_ups.total` | `follow_ups` | `COUNT(*)` | Current snapshot | All statuses |
| `follow_ups.completed` | `follow_ups` | Count where `status = 'completed'` | Current snapshot | Current status only |
| `follow_ups.overdue` | `follow_ups` | Count where status is `pending` or `overdue` AND (`status = 'overdue'` OR `due_at < now`) | Evaluated at request time (UTC) | A pending task with past due date is counted; future-dated `overdue` status is also counted |
| `operational_priority.by_priority` | `operational_priority_assessments` | Group current rows where `assessment_status` is `active` or `overridden` by `priority_level` (`urgent`, `high`, `normal`, `low`) | Current snapshot | Superseded history excluded. Unexpected stored values are preserved as extra keys |
| `operational_priority.assessed_patients` | derived | Sum of current assessment rows across priority levels | Current snapshot | If inconsistent duplicate current rows exist, each row is summed; normal workflow keeps one current row per patient |
| `operational_priority.unassessed_patients` | derived | `max(0, total patients - assessed current rows)` | Current snapshot | Same duplicate-row caveat |
| `engagement.patients_with_reports` | `medical_reports` | `COUNT(DISTINCT patient_id)` | Current snapshot | Any report status counts |
| `engagement.patient_report_engagement_rate` | derived | `patients_with_reports / patients.total` | Current snapshot | Not clinical engagement; only report presence |
| `engagement.report_review_completion_rate` | derived | `reports.reviewed / reports.total` | Current snapshot | Workflow completion only |
| `engagement.referral_completion_rate` | derived | `referrals.completed / referrals.total` | Current snapshot | Workflow completion only |
| `engagement.appointment_completion_rate` | derived | `appointments.completed / appointments.total` | Current snapshot | Workflow completion only |
| `engagement.follow_up_completion_rate` | derived | `follow_ups.completed / follow_ups.total` | Current snapshot | Workflow completion only |

## 3. Workflow distribution (`GET /workflows`)

| Metric | Calculation |
| --- | --- |
| `reports.by_status` | `GROUP BY medical_reports.review_status` with known statuses `pending`, `reviewed` zero-filled; unexpected statuses preserved |
| `referrals.by_status` | `GROUP BY referrals.status` with known statuses `created`, `pending`, `accepted`, `completed`, `cancelled`, `rejected` zero-filled |
| `appointments.by_status` | `GROUP BY appointments.appointment_status` with known statuses `scheduled`, `completed`, `cancelled` zero-filled |
| `follow_ups.by_status` | `GROUP BY follow_ups.status` with known statuses `pending`, `completed`, `overdue` zero-filled |
| `operational_workload.pending_report_reviews` | Count reports with `review_status = 'pending'` |
| `operational_workload.overdue_follow_ups` | Same overdue definition as summary, evaluated at request time |
| `operational_workload.pending_referrals` | Count referrals with status `created` or `pending` |
| `operational_workload.scheduled_appointments` | Count appointments with status `scheduled` |
| `operational_workload.total_open` | Sum of the four open workload fields above |

`*.total` for each distribution is the sum of its status counts.

## 4. Referral and appointment aggregates (`GET /referrals-appointments`)

| Metric | Calculation |
| --- | --- |
| `referrals.total` | Sum of referral status counts |
| `referrals.pending` | `created + pending` |
| `referrals.completed` | `completed` |
| `referrals.cancelled` | `cancelled` |
| `referrals.completion_rate` | `completed / total` (or `null` when total is 0) |
| `appointments.total` | Sum of appointment status counts |
| `appointments.pending` | `scheduled` |
| `appointments.completed` | `completed` |
| `appointments.cancelled` | `cancelled` |
| `appointments.completion_rate` | `completed / total` (or `null` when total is 0) |

## 5. Operational priority distribution (`GET /priority-distribution`)

| Metric | Calculation |
| --- | --- |
| `total_patients` | `COUNT(patient_profiles)` |
| `assessed_patients` | Sum of current (`active` or `overridden`) assessment rows by level |
| `unassessed_patients` | `max(0, total_patients - assessed_patients)` |
| `by_priority` | Current row counts for `urgent`, `high`, `normal`, `low`; unexpected levels preserved |

This is an administrative coordination priority distribution, not a clinical
risk score.

## 6. Time ranges and trend buckets (`GET /trends`)

| Filter | Window | Bucket interval |
| --- | --- | --- |
| `7d` | Current UTC day minus 6 days at 00:00:00 through request time (`now`) | Day (7 buckets) |
| `30d` | Current UTC day minus 29 days at 00:00:00 through `now` | Day (30 buckets) |
| `90d` | Current UTC day minus 89 days at 00:00:00 through `now` | Day (90 buckets) |
| `12m` | First day of the month 11 calendar months before the current month through `now` | Month (12 buckets) |
| `custom` | Inclusive `date_from` 00:00:00 to `date_to` 23:59:59 (UTC) | Day when the inclusive span is <= 90 calendar days; otherwise month |

Validation rules:

- `range` must be one of `7d`, `30d`, `90d`, `12m`, `custom`.
- `date_from` and `date_to` are required only for `custom` and rejected for
  fixed ranges.
- Dates must be valid ISO dates/datetimes; start must be <= end; neither date
  may be in the future (UTC day); custom span must not exceed 366 days.
- Bucket boundaries are inclusive of the selected range; each bucket's
  `start`/`end` values are clamped to the overall range where applicable.

## 7. Trend series definitions

Each timestamp is filtered to the resolved range by the field shown below.
Counts are grouped by UTC day in SQL, then rolled into the selected buckets.

| Series key | Data source and timestamp | Filters / calculation |
| --- | --- | --- |
| `patient_registrations` | `patient_profiles.created_at` | Count rows in range |
| `report_uploads` | `medical_reports.uploaded_at` | Count rows in range |
| `reports_reviewed` | `doctor_reviews.reviewed_at` | Count distinct `report_id` where `reviewed_at` is not null and `review_status = 'reviewed'`; multiple review rows for one report in the same bucket count once |
| `referral_created` | `referrals.created_at` | Count referrals created in range |
| `referral_completed` | `referrals.completed_at` | Count where `completed_at` is not null and current status is `completed` |
| `appointment_activity` | `appointments.scheduled_at` | Count appointments by scheduled date; no separate completion timestamp exists on the appointment model |
| `followup_completed` | `follow_ups.completed_at` | Count where `completed_at` is not null and current status is `completed` |
| `operational_workload` | derived | Sum of new items added per day: report uploads + referrals created + follow-ups created (`follow_ups.created_at`) + appointments scheduled (`appointments.scheduled_at`) |

`totals` is the sum of each series across all buckets in the selected range.

## 8. Breakdowns (`GET /breakdowns`)

`available` is currently always `false` because no reliable approved
demographic or geographic dimensions exist. The response reports minimum group
size `5`, empty dimensions/groups and known limitations. A reusable
`suppress_small_groups` helper hides groups below the threshold; if hidden
groups together reach the threshold they are combined into
`other_small_groups`, otherwise no combined count is returned.

## 9. Global limitations and interpretation

- Snapshot metrics show current database status; they are not historical
  state reconstructions.
- Trend series use stored timestamps and current status for completion series,
  so later status changes can remove a previously completed event from a
  historical count.
- Rows deleted from the database are absent from all aggregates.
- UTC is used for date boundaries and buckets; the UI displays ISO date labels.
- Small aggregate counts can still be sensitive in very small populations;
  access is restricted to administrators and no patient-level data is exposed.
- Inconsistent data is handled conservatively (missing statuses stay zero-filled,
  unexpected statuses are preserved rather than dropped, missing denominators
  produce `null` rates).
- No metric demonstrates clinical outcomes, improved patient health, diagnosis,
  treatment effectiveness or population risk.
