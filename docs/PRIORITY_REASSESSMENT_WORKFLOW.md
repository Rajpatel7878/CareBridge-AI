# Priority Reassessment Workflow

## Triggers

Assessments are recalculated in a targeted way after workflow changes. No
full-database recalculation runs on ordinary GET requests.

| Workflow event | Trigger label | Where wired |
| --- | --- | --- |
| Report uploaded | `report_uploaded` | `reports.py` upload endpoint (after extraction attempt) |
| Report reviewed | `report_reviewed` | `reviews.py` create review (also sets `MedicalReport.review_status = reviewed` when review status is `reviewed`) |
| Follow-up created | `follow_up_created` | `follow_ups.py` create |
| Follow-up updated | `follow_up_updated` | `follow_ups.py` patch |
| Follow-up completed | `follow_up_completed` | `follow_ups.py` patch with status completed |
| Follow-up cancelled | `follow_up_cancelled` | `follow_ups.py` patch with status cancelled |
| Referral created | `referral_created` | `referrals.py` create |
| Referral updated | `referral_updated` | `referrals.py` patch |
| Referral completed | `referral_completed` | `referrals.py` patch with status completed |
| Appointment created | `appointment_created` | `appointments.py` create |
| Appointment updated/rescheduled | `appointment_updated` | `appointments.py` patch |
| Appointment completed | `appointment_completed` | `appointments.py` patch with status completed |
| Appointment cancelled | `appointment_cancelled` | `appointments.py` cancel |
| Assignment created/deactivated | `assignment_changed` | `admin.py` assignment endpoints |
| Admin override | `manual_override` | `operational_priorities.py` override endpoint |
| Manual recalculation | `manual_recalculation` | `operational_priorities.py` recalculate endpoint |
| Scheduled reassessment | `scheduled_reassessment` | `scripts/reassess_priorities.py` worker every 5 minutes |

## Reassessment algorithm

1. Resolve the affected patient ID (targeted, single patient).
2. Evaluate current workflow facts with `evaluate_patient_priority`.
3. Compare with the current assessment:
   - Same rule version, same priority level and same reason signature -> no new
     row (duplicate prevention).
   - For an override row: compare the current system evaluation signature with
     the `evaluated_signature` stored at override time. If facts are unchanged,
     keep the override and create no row. If facts changed, append a new system
     assessment and mark the override row `superseded`.
4. If changed, append a new row (`assessment_status = active`,
   `previous_priority_level`, `previous_assessment_id`, `triggering_event`) and
   mark the previous current row `superseded`.
5. Write audit event `operational_priority.assessed` with metadata only.

## Failure isolation

All workflow-triggered reassessments call `safe_reassess_patient`:

- Priority work runs after the primary workflow commit/audit.
- Any exception is caught, the session is rolled back, and a warning is logged
  without patient details.
- The upload/review/referral/appointment/follow-up/assignment request still
  succeeds and its committed data is not corrupted.

## Manual recalculation

`POST /api/v1/admin/operational-priorities/recalculate` selects only:

- patients with pending report reviews, open follow-ups, scheduled appointments
  or pending referrals, plus
- patients with a current assessment (`active` / `overridden`).

It evaluates each patient independently, isolates per-patient failures, returns
counts, and records `operational_priority.recalculated`.

## Timed/scheduled reassessment

A standalone scheduler process handles time-based changes (SLA crossing,
follow-up and appointment becoming past due). It uses the same targeted
recalculation service as manual recalculation, with no user actor and trigger
`scheduled_reassessment`.

- Service: `scheduled_reassessment(db)` in
  `backend/app/services/operational_priority_service.py`.
- Command: `python scripts/reassess_priorities.py` runs once and prints counts.
  It also writes `operational_priority.recalculated` audit metadata with
  `triggering_event = scheduled_reassessment`.
- Loop mode: `python scripts/reassess_priorities.py --loop --interval-seconds 300`.
- Docker Compose: the `priority-scheduler` service runs the loop every 300
  seconds against PostgreSQL and restarts automatically. It waits for the
  backend healthcheck, and the backend runs `alembic upgrade head` before
  Uvicorn, so tables exist before the scheduler starts.
- Cron alternative:
  `*/5 * * * * cd /opt/carebridge/backend && .venv/bin/python scripts/reassess_priorities.py >> /var/log/carebridge/priority.log 2>&1`.

Loop mode catches errors and keeps running. Each patient failure is isolated
and counted. Duplicate prevention ensures an unchanged patient creates no new
assessment row.

## Rule version changes

Changing `PRIORITY_RULE_VERSION` makes stored assessments non-matching, so the
next assessment creates a new history row with the new version while preserving
the old row.
