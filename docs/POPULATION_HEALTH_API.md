# Population Health API

Base path: `/api/v1/admin/population-health`

All endpoints are read-only `GET` endpoints, require an authenticated session
with role `admin`, and return JSON aggregates. They are registered under the
existing `/api/v1` router with the existing same-origin architecture.

Common response fields on all endpoints:

- `generated_at`: ISO-8601 UTC timestamp of response generation.
- `definitions_version`: `"1.0"`.
- `not_clinical`: `true`.
- `disclaimer`: administrative/operational-only disclaimer.

Successful requests create an audit event:

- `action`: `population_health.viewed`
- `target_type`: `population_health`
- `metadata`: endpoint name plus validated range/date/dimension filters only
  (no patient identifiers, emails or clinical content).

## 1. `GET /summary`

Current snapshot metrics.

Response groups:

```json
{
  "generated_at": "2026-12-29T10:00:00+00:00",
  "definitions_version": "1.0",
  "not_clinical": true,
  "disclaimer": "Population health analytics summarize administrative workflow activity only. ...",
  "patients": { "total": 0, "active": 0, "inactive": 0, "assigned": 0, "unassigned": 0 },
  "doctors": { "verified": 0 },
  "reports": { "total": 0, "pending_review": 0, "reviewed": 0 },
  "referrals": { "total": 0, "pending": 0, "completed": 0 },
  "appointments": { "total": 0, "pending": 0, "completed": 0 },
  "follow_ups": { "total": 0, "overdue": 0, "completed": 0 },
  "operational_priority": {
    "assessed_patients": 0,
    "unassessed_patients": 0,
    "by_priority": { "urgent": 0, "high": 0, "normal": 0, "low": 0 }
  },
  "engagement": {
    "patients_with_reports": 0,
    "patient_report_engagement_rate": null,
    "report_review_completion_rate": null,
    "referral_completion_rate": null,
    "appointment_completion_rate": null,
    "follow_up_completion_rate": null
  }
}
```

## 2. `GET /trends`

Query parameters:

| Parameter | Type | Rules |
| --- | --- | --- |
| `range` | string | One of `7d` (default if omitted), `30d`, `90d`, `12m`, `custom` |
| `date_from` | string | Required for `custom`; ISO date or datetime; rejected for fixed ranges |
| `date_to` | string | Required for `custom`; ISO date or datetime; rejected for fixed ranges |

Validation: start <= end, no future dates, custom span <= 366 days, valid
values only. Invalid input returns HTTP `400` with a safe `detail` message.

Response:

```json
{
  "generated_at": "...",
  "definitions_version": "1.0",
  "not_clinical": true,
  "disclaimer": "...",
  "range": {
    "key": "30d",
    "start": "2026-11-30T00:00:00+00:00",
    "end": "2026-12-29T10:00:00+00:00",
    "date_from": "2026-11-30",
    "date_to": "2026-12-29",
    "interval": "day",
    "buckets": [
      { "key": "2026-11-30", "label": "2026-11-30", "start": "...", "end": "..." }
    ]
  },
  "series": {
    "patient_registrations": [],
    "report_uploads": [],
    "reports_reviewed": [],
    "referral_created": [],
    "referral_completed": [],
    "appointment_activity": [],
    "followup_completed": [],
    "operational_workload": []
  },
  "totals": {},
  "workload_definition": "..."
}
```

`range.interval` is `"day"` or `"month"`. Series arrays align by index with
`range.buckets`. Maximum bucket count is bounded: 7/30/90 daily buckets, 12
monthly buckets, or custom ranges with at most 90 daily buckets or at most 13
monthly buckets for spans up to 366 days.

## 3. `GET /workflows`

Response groups:

- `reports`: `{ total, by_status }` for review statuses.
- `referrals`: `{ total, by_status }` for referral statuses.
- `appointments`: `{ total, by_status }` for appointment statuses.
- `follow_ups`: `{ total, by_status }` for follow-up statuses.
- `operational_workload`: `{ pending_report_reviews, overdue_follow_ups,
  pending_referrals, scheduled_appointments, total_open }`.

Known statuses are zero-filled; unexpected stored statuses are included.

## 4. `GET /referrals-appointments`

Response groups:

- `referrals`: `{ total, pending, completed, cancelled, completion_rate, by_status }`
- `appointments`: `{ total, pending, completed, cancelled, completion_rate, by_status }`
- `rate_definition`: explanation that rates are completed / total and `null`
  when total is zero.

## 5. `GET /priority-distribution`

Response:

```json
{
  "total_patients": 0,
  "assessed_patients": 0,
  "unassessed_patients": 0,
  "by_priority": { "urgent": 0, "high": 0, "normal": 0, "low": 0 }
}
```

Includes common fields. This is administrative operational priority only.

## 6. `GET /breakdowns`

Optional query parameter:

- `dimension`: optional string. If provided, must be `demographic` or
  `geographic`; any other value returns HTTP `400`. Both currently return an
  unavailable response because no reliable approved data exists.

Response:

```json
{
  "available": false,
  "dimensions": [],
  "groups": [],
  "suppressed_group_count": 0,
  "minimum_group_size": 5,
  "reason": "Reliable approved demographic and geographic fields are not available. ...",
  "known_limitations": ["..."],
  "not_clinical": true,
  "disclaimer": "..."
}
```

No map, demographic estimate or inferred location is returned.

## 7. Errors and limits

- `400`: invalid range/filter/dimension; safe validation detail.
- `401`: not authenticated.
- `403`: authenticated but not an admin (doctor and patient are denied).
- `405`/`404`: existing FastAPI behavior for unsupported methods/paths.
- No `POST`/`PUT`/`PATCH`/`DELETE` endpoints exist; no state changes and no
  patient-level export endpoint exists.
- Because all responses are fixed-shape aggregates with bounded buckets, no
  pagination is required. There are no unbounded list endpoints.
