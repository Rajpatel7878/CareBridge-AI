# Operational Priority Security and Privacy

## Threat model focus

- Unauthorized access to administrative queue data.
- Cross-doctor and cross-patient data exposure.
- Unauthorized or silent priority tampering.
- CSRF on state-changing operations.
- Sensitive medical data leakage through priority responses/logs.
- Rewriting or erasing assessment history.

## Controls implemented

### Authentication and RBAC

- All priority endpoints require a valid session cookie
  (`get_current_user` / `require_roles`).
- Global admin queue, detail, summary, recalculation, override and history are
  admin-only (`require_roles("admin")`); doctors and patients get 403.
- Doctor queue requires role `doctor`, verified `DoctorProfile`, and filters by
  active `DoctorPatientAssignment` patient IDs only.
- Patients receive 403 on both `/admin/operational-priorities*` and
  `/doctors/me/operational-priorities`, and an explicit patient route returns
  403.
- Unverified doctors get 403. Inactive assignments remove visibility.

### Object-level authorization

- Doctor queue only queries assessments whose `patient_id` is in the doctor's
  active assigned patient set.
- Admin detail and history operate on stored assessment IDs only; no priority
  endpoint allows doctors to fetch another doctor's patient assessment.
- Overrides require the assessment to be the current row for its patient.

### CSRF

- `POST /admin/operational-priorities/recalculate` and
  `POST /admin/operational-priorities/{id}/override` depend on `verify_csrf`.
- Missing or mismatched token returns 403.

### Override integrity

- Admin-only, mandatory non-empty reason, validated level.
- Append-only row + audit event; no PATCH/DELETE for assessments.
- Previous rows retain original priority and reasons.
- Override actor and previous/new level are stored on the row and in audit
  metadata.

### Data minimization

- Priority responses include workflow facts and generic reason descriptions plus
  entity IDs; they do not include extracted report text, full report content,
  `clinical_notes`, AI output, file storage keys, or contact/address data.
- `factors_json` stores timestamps, statuses and identifiers only.
- Audit metadata contains IDs, levels, rule version, trigger and override reason
  only.
- Logs log a generic warning on reassessment failure without patient details.
- No clinical or demographic input is used in priority evaluation.

### Determinism and tamper resistance

- Pure rules based on persisted workflow fields and configured operational
  settings.
- No Gemini/external AI call, no AI score, no hidden model.
- Rule version and rule ID stored on each assessment.
- Duplicate assessment prevention avoids history noise.

## Verified test coverage

Automated tests cover:

- Admin-only global access; unauthenticated 401.
- Patient access denied (403).
- Doctor queue limited to active assignments; inactive assignment hides data.
- Unverified doctor rejected.
- Cross-doctor isolation (admin endpoints rejected; only assigned patient rows).
- Doctor and patient override rejection; admin valid override.
- Missing CSRF rejection on override and recalculation.
- Empty/whitespace override reason rejection; invalid level rejection.
- History/audit preservation and audit event creation.
- No report text or clinical notes in queue responses.

## Residual risks and limitations

- Admin users can see operational priority metadata for all patients by design;
  least-privilege admin role management remains an operational control.
- Override reasons are free text and could contain sensitive details entered by
  an admin; UI labels request operational explanations only.
- The scheduled reassessment worker runs without a user session. Its audit
event records `actor_id = null` and `trigger = scheduled_reassessment`. It runs
in a trusted backend process with the same database credentials as the API.
- Priority results are stored in the application database; backup retention and
  audit retention remain subject to the pending retention policy approval.
