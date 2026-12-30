# Operational Priority Architecture

## Purpose

Operational priority is a deterministic, rules-based administrative coordination
signal for CareBridge AI staff. It answers: **which workflow tasks need
administrative attention first?** It does **not** assess clinical risk. It is
not clinical decision support and makes no clinical validation claim.

## Operational priority vs clinical risk

- Derived only from documented workflow facts: pending report review, overdue
  follow-up, pending referral, scheduled appointment coordination, and configured
  operational SLAs.
- Never uses AI-generated diagnosis, predicted severity, inferred medical risk,
  patient demographics, race, religion, gender, socioeconomic status, or hidden
  model scores.
- No Gemini/external AI call is made for prioritization.
- Labels say "operational attention" in all API responses and UI.
- API responses include `not_clinical: true` and the UI shows an
  operational-only notice. This is an administrative workflow queue, outside
  clinical decision-support scope by design.

## Components

1. **Configuration** (`backend/app/core/config.py`, environment variables)
   - `PRIORITY_RULE_ID` (default `carebridge-operational-priority`)
   - `PRIORITY_RULE_VERSION` (default `2026.12-v1`)
   - `PRIORITY_REPORT_REVIEW_SLA_HOURS` (default 48)
   - `PRIORITY_REFERRAL_PENDING_SLA_HOURS` (default 48)
   - `PRIORITY_APPOINTMENT_COORDINATION_WINDOW_HOURS` (default 72)
   - The defaults 48/48/72 hours were approved on 2026-12-28 and remain
     configurable.
2. **Model** (`backend/app/models/operational_priority_assessment.py`)
   - Extended existing `OperationalPriorityAssessment` (no duplicate table).
   - One current assessment per patient; history rows are append-only.
3. **Service** (`backend/app/services/operational_priority_service.py`)
   - `evaluate_patient_priority`: pure deterministic rule evaluation.
   - `assess_patient_priority`: persists a new row only when facts/level/rule
     version changed; prevents duplicates.
   - `recalculate_priorities`: targeted recalculation over patients with open
     tasks or current assessments.
   - `override_priority`: admin-only append-only override with mandatory reason.
   - `current_queue`, `priority_summary`, `serialize_assessment`: read helpers.
4. **API** (`backend/app/api/v1/endpoints/operational_priorities.py`)
   - Admin queue/detail/summary/recalculate/override/history.
   - Doctor queue limited to active assignments.
5. **Frontend**
   - `PriorityBadge` (text + symbol + aria-label; not color alone).
   - `AdminOperationalPrioritiesPage` (overview, filters, details, override,
     history/audit).
   - `DoctorPrioritiesPage` (assigned-patient queue, reasons, tasks).
   - Dashboard links from admin and doctor overview pages.
6. **Reassessment triggers**
   - Report upload, report review, follow-up create/update, referral
     create/update, appointment create/update/cancel, assignment change, admin
     override, and manual recalculation. Each trigger runs through
     `safe_reassess_patient`, which catches errors, rolls back only the priority
     work, and logs a warning without breaking the workflow request.
   - A standalone scheduled worker (`backend/scripts/reassess_priorities.py`,
     optional `priority-scheduler` Docker Compose service, or cron) runs
     `scheduled_reassessment` every 5 minutes. This catches time-based SLA
     crossings, follow-ups becoming overdue, and past-due appointments without
     waiting for a workflow event.

## Data extraction safety

Clinic-facing fields such as extracted text, `clinical_notes` and AI structured
results are never copied into assessment rows or queue responses. Reasons store
generic workflow descriptions plus entity identifiers and timestamps.
