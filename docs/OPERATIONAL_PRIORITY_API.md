# Operational Priority API

Base path: `/api/v1`. All endpoints require an authenticated session cookie
unless noted. State-changing endpoints require the existing CSRF cookie/header
(`X-CSRF-Token`).

## Access control summary

| Endpoint group | Admin | Doctor | Patient |
| --- | --- | --- | --- |
| `/admin/operational-priorities*` | allowed | 403 | 403 |
| `/doctors/me/operational-priorities` | 403 | allowed (verified, active assignments only) | 403 |
| `/patients/me/operational-priorities` | 403 | 403 | 403 |

Doctors only receive assessments for patients with an active
`DoctorPatientAssignment`. Unverified doctors receive 403. Patients cannot
access any priority queue or another patient's assessment.

## `GET /api/v1/admin/operational-priorities`

Admin global queue of current assessments (default status `active` or
`overridden`).

Query parameters:

- `priority_level`: `urgent|high|normal|low`
- `assessment_status`: `active|overridden|superseded`
- `patient_id`
- `date_from`, `date_to`: ISO date/datetime filter on `assessed_at`
- `limit` (1..100, default 20), `offset` (>= 0)

Response:

```json
{
  "items": [{
    "id": "...",
    "assessment_id": "...",
    "patient_id": "...",
    "patient_name": "Synthetic Patient",
    "priority_level": "high",
    "priority_label": "High operational attention",
    "previous_priority_level": null,
    "reasons": [{"code": "OPR-001", "description": "...", "priority_level": "high", "entity_type": "report", "entity_id": "..."}],
    "reason_codes": ["OPR-001"],
    "source_facts": [{"entity_type": "report", "entity_id": "..."}],
    "related_entities": [],
    "rule_id": "carebridge-operational-priority-SYSTEM",
    "rule_version": "2026.12-v1",
    "triggering_event": "report_uploaded",
    "assessed_at": "2026-12-28T10:00:00Z",
    "assessment_status": "active",
    "is_override": false,
    "is_overridden": false,
    "override_reason": null,
    "overridden_by": null,
    "explanation": "Priority: High operational attention\nReasons:\n- ..."
  }],
  "total": 1,
  "limit": 20,
  "offset": 0,
  "summary": {
    "by_priority": {"urgent": 0, "high": 1, "normal": 0, "low": 0},
    "total_current": 1,
    "pending_report_reviews": 1,
    "overdue_follow_ups": 0,
    "pending_referrals": 0,
    "coordination_backlog": 1
  },
  "not_clinical": true,
  "disclaimer": "Operational priority reflects administrative workflow urgency only. It is not clinical decision support..."
}
```

Each item also includes `not_clinical: true`. Responses never include extracted
report text, clinical notes or AI output.

## `GET /api/v1/admin/operational-priorities/summary`

Admin-only operational counts: `by_priority`, `total_current`,
`pending_report_reviews`, `overdue_follow_ups`, `pending_referrals`,
`coordination_backlog` (sum of pending reviews + open follow-ups + pending
referrals + scheduled appointments).

## `POST /api/v1/admin/operational-priorities/recalculate`

Admin-only, CSRF required. Body optional: `{}` or `{"patient_id": "<id>"}`.
Targeted recalculation over patients with open tasks or current assessments.
Returns:

```json
{"patients_evaluated": 3, "assessments_created": 1, "unchanged": 2, "failed": 0}
```

Writes audit event `operational_priority.recalculated` and per-created
assessment `operational_priority.assessed`.

## `GET /api/v1/admin/operational-priorities/{assessment_id}`

Admin-only detail for one assessment (any lifecycle status).

## `POST /api/v1/admin/operational-priorities/{assessment_id}/override`

Admin-only, CSRF required. Only the current assessment for a patient can be
overridden (stale assessment returns 409).

Body:

```json
{"new_priority_level": "normal", "reason": "Operational scheduling adjustment"}
```

Validation: `new_priority_level` must be one of the four levels; `reason` is
mandatory, non-empty after trimming, max 1000 characters. Empty/whitespace
reasons return 400/422. A new `overridden` row is appended; the previous row is
marked `superseded` and not rewritten. Audit event
`operational_priority.overridden` records prior/new level, reason and IDs.

Response: the new assessment with `previous_assessment_id` and
`previous_priority_level`.

## `GET /api/v1/admin/operational-priorities/{assessment_id}/history`

Admin-only, paginated (`limit`, `offset`). Returns all assessments for the same
patient ordered newest first, plus related `audit_events` for the returned
assessments:

```json
{"assessment_id": "...", "patient_id": "...", "items": [], "total_history": 2, "history_ids": [], "limit": 20, "offset": 0, "audit_events": [{"id": "...", "action": "operational_priority.overridden", "actor_id": "...", "actor_role": "admin", "target_id": "...", "metadata": {}, "created_at": "..."}]}
```

## `GET /api/v1/doctors/me/operational-priorities`

Doctor-only queue limited to active assignments. Supports `priority_level`,
`date_from`, `date_to`, `limit`, `offset`. Same item shape and summary scoped to
the doctor's assigned patients. Unverified doctors receive 403. No override or
recalculation actions are exposed to doctors.

## `GET /api/v1/patients/me/operational-priorities`

Explicitly returns 403 for patients (administrative queues are not patient
features).

## Error handling

- `400`: invalid filter, invalid override reason, invalid priority level.
- `401`: not authenticated / expired session.
- `403`: forbidden role, unverified doctor, CSRF missing/mismatch.
- `404`: assessment or patient not found.
- `409`: override of a non-current assessment.
- `422`: Pydantic validation failure.
