# Operational Priority Data Model

## Design choice

Phase 13 extends the existing `operational_priority_assessments` table instead
of creating a separate history model. The table is used as append-only
assessment history: every reassessment or override inserts a new row. Only the
lifecycle status field of the previous current row is changed to `superseded`;
its priority, reasons, rule version and timestamps are never rewritten by any
API operation.

## Table: `operational_priority_assessments`

Existing columns (Phase 6):

| Column | Type | Notes |
| --- | --- | --- |
| `id` | String(36) PK | Assessment ID |
| `patient_id` | String(36) FK -> `patient_profiles.id` CASCADE, indexed | Patient reference |
| `entity_type` | String(30), indexed | `patient` for patient-level assessments |
| `entity_id` | String(36), indexed | Patient ID for patient-level assessments |
| `priority_level` | String(20), indexed | `urgent`, `high`, `normal`, `low` |
| `score` | Float nullable | Deterministic operational weight sum (not clinical) |
| `factors_json` | JSON nullable | Reasons, source facts, related entities, signatures, rule metadata |
| `assessed_at` | DateTime(tz) | Assessment timestamp |
| `assessed_by` | String(36) FK -> `users.id` SET NULL, indexed | Actor; null for system assessment |
| `explanation` | Text nullable | Human-readable priority + reasons |
| `created_at` | DateTime(tz) | Row creation timestamp |

Phase 13 columns (migration `a7b8c9d0e1f2`):

| Column | Type | Notes |
| --- | --- | --- |
| `previous_priority_level` | String(20) nullable | Prior current level |
| `previous_assessment_id` | String(36) nullable | Prior current assessment ID (logical link) |
| `rule_id` | String(100) nullable | Rule identifier used |
| `rule_version` | String(50) nullable | Rule version used |
| `triggering_event` | String(60) nullable | Workflow trigger or `manual_override` |
| `assessment_status` | String(20) NOT NULL default `active`, indexed | `active`, `overridden`, `superseded` |
| `is_override` | Boolean NOT NULL default false | True for manual overrides |
| `override_reason` | Text nullable | Mandatory explanation (overrides only) |
| `overridden_by` | String(36) FK -> `users.id` SET NULL, indexed | Admin actor for override |

## `factors_json` structure

System assessment:

```json
{
  "reasons": [
    {
      "code": "OPR-002",
      "priority_level": "urgent",
      "description": "Medical report has been awaiting doctor review beyond the configured operational SLA.",
      "entity_type": "report",
      "entity_id": "<report id>",
      "fact": {"review_status": "pending", "age_hours": 49.2, "sla_hours": 48}
    }
  ],
  "source_facts": [{"entity_type": "report", "entity_id": "<report id>", "review_status": "pending", "uploaded_at": "..."}],
  "related_entities": [],
  "reason_signature": ["OPR-002:report:<report id>"],
  "rule_id": "carebridge-operational-priority-SYSTEM",
  "rule_version": "2026.12-v1"
}
```

Override row adds: `override_reason`, `overridden_assessment_id`,
`evaluated_reasons`, `evaluated_signature`. `reason_signature` for an override
is the system evaluation signature at override time, which lets later
reassessment persist the override until workflow facts actually change.

## Lifecycle

1. Patient workflow facts are evaluated.
2. If no row exists, or level/reason signature/rule version changed since the
   current row, a new row is inserted with `assessment_status = active`.
3. The previous current row becomes `superseded`.
4. When facts are unchanged (including unchanged facts after an override), no
   new row is inserted (duplicate prevention).
5. An admin override inserts a new row with `assessment_status = overridden`,
   `is_override = true`, `overridden_by`, `override_reason`, and marks the
   previous row `superseded`.

## Indexes

Existing indexes on `patient_id`, `entity_type`, `entity_id`, `priority_level`,
`assessed_by`. Added indexes on `assessment_status` and `overridden_by`.

## Migration

`backend/alembic/versions/a7b8c9d0e1f2_phase_13_operational_priority_auditability.py`
revises `f1a2b3c4d5e6`. Uses `batch_alter_table` for SQLite compatibility.
Backfills existing rows to `assessment_status = 'active'`. Downgrade removes only
the Phase 13 columns and indexes.

## Integrity and privacy

- No extracted report text, clinical notes or AI output is stored.
- `patient_id` cascades on patient deletion per existing data retention policy.
- `previous_assessment_id` is a logical reference to avoid self-FK complexity;
  history rows remain queryable by `patient_id`.
- Ordinary API operations cannot update or delete historical rows.
