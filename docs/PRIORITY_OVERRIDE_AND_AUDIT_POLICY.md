# Priority Override and Audit Policy

## Who can override

- Only an authenticated user with role `admin`.
- Doctors, patients and unauthenticated users are rejected (403/401).
- The CSRF token is required on the override POST endpoint.
- Only the current assessment for a patient can be overridden; attempts to
  override a superseded historical assessment return 409.

## Mandatory override inputs

| Input | Requirement |
| --- | --- |
| New priority level | One of `urgent`, `high`, `normal`, `low` |
| Explanation / reason | Required, non-empty after trimming, max 1000 characters |

Empty or whitespace-only reasons are rejected. No override is possible without
an explanation.

## Append-only behavior

An override never rewrites an existing row:

1. The current row is marked `assessment_status = superseded` (its priority,
   reasons and timestamps remain unchanged).
2. A new row is appended with:
   - `is_override = true`, `assessment_status = overridden`
   - `priority_level` = new level
   - `previous_priority_level` = previous level
   - `previous_assessment_id` = overridden assessment ID
   - `override_reason` = admin explanation
   - `overridden_by` = admin user ID
   - `assessed_by` = admin user ID
   - `rule_id = OPR-OVERRIDE`, `rule_version`, `triggering_event = manual_override`
   - `factors_json` containing override reason, evaluated reasons/facts at
     override time, and evaluated signature
3. An `AuditEvent` is written:
   - `action = operational_priority.overridden`
   - `actor_id` = admin ID, `actor_role = admin`
   - `target_type = operational_priority`, `target_id` = new assessment ID
   - `metadata_json` = assessment ID, previous assessment ID, patient ID,
     previous/new priority levels, override reason, rule version, trigger
   - No medical content or extracted text is stored.

Ordinary API operations cannot update or delete historical assessment rows.
There is no DELETE/PATCH endpoint for assessments.

## Audit events

| Action | Written when | Metadata |
| --- | --- | --- |
| `operational_priority.assessed` | A new system assessment row is created | patient_id, previous/new level, rule_id, rule_version, triggering_event, is_override |
| `operational_priority.overridden` | Admin override succeeds | assessment_id, previous_assessment_id, patient_id, previous/new level, reason, rule_version, triggering_event |
| `operational_priority.recalculated` | Admin manual recalculation | counts, triggering_event, optional patient_id |

Audit events are append-only in existing `audit_events` and are not deleted
automatically (see `AI_DATA_RETENTION_AND_DELETION_POLICY.md` for pending
retention approval).

## Audit history API

`GET /api/v1/admin/operational-priorities/{id}/history` returns all assessments
for the patient plus related audit events. Historical priority values and
override reasons remain visible after later reassessments.

## Override persistence

A manual override remains the current assessment until:
- workflow facts change (the stored evaluated signature no longer matches the
  current system evaluation), which appends a new system assessment; or
- an administrator applies another override; or
- an administrator recalculates and facts have changed.

If nothing changed, reassessment does not create a duplicate row and does not
silently remove the override.
