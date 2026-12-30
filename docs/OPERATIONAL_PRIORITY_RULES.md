# Operational Priority Rules

Rule set ID: `carebridge-operational-priority-SYSTEM` (configured via
`PRIORITY_RULE_ID` + `-SYSTEM`).
Rule version: `2026.12-v1` (configured via `PRIORITY_RULE_VERSION`).

These are **operational workflow rules, not clinical thresholds**.

## Priority levels

| Internal value | Display label | Meaning |
| --- | --- | --- |
| `urgent` | Urgent operational attention | A configured operational SLA is breached or a follow-up is overdue |
| `high` | High operational attention | Review, appointment or referral coordination is past due or awaiting action |
| `normal` | Normal operational attention | Coordination is pending within its window |
| `low` | Low operational attention | No open operational coordination tasks |

Level selection is deterministic: the highest-severity matching reason sets the
level. Weights: urgent=100, high=50, normal=20, low=0. The stored score is the
sum of reason weights capped at 100; it is not a clinical score.

## Rules

| Rule | Condition (persisted workflow facts) | Reason code | Level | Description |
| --- | --- | --- | --- | --- |
| Report awaiting review | `MedicalReport.review_status == 'pending'` and age since `uploaded_at` <= `PRIORITY_REPORT_REVIEW_SLA_HOURS` | `OPR-001` | high | Medical report is awaiting doctor review and administrative follow-up. |
| Report review overdue | `MedicalReport.review_status == 'pending'` and age since `uploaded_at` > `PRIORITY_REPORT_REVIEW_SLA_HOURS` | `OPR-002` | urgent | Medical report has been awaiting doctor review beyond the configured operational SLA. |
| Follow-up overdue | `FollowUp.status in ('pending','overdue')` and (`status == 'overdue'` or `due_at < now`) | `OPR-003` | urgent | Follow-up coordination is overdue. |
| Follow-up coordination | `FollowUp.status in ('pending','overdue')` and not overdue | `OPR-004` | normal | Follow-up requires administrative coordination and remains pending. |
| Appointment coordination | `Appointment.appointment_status == 'scheduled'` and `now <= scheduled_at <= now + PRIORITY_APPOINTMENT_COORDINATION_WINDOW_HOURS` | `OPR-005` | normal | Appointment coordination is pending within the configured coordination window. |
| Appointment past due | `Appointment.appointment_status == 'scheduled'` and `scheduled_at < now` | `OPR-006` | high | Appointment coordination time has passed and the appointment remains marked scheduled. |
| Referral awaiting action | `Referral.status in ('created','pending')` and age since `created_at` <= `PRIORITY_REFERRAL_PENDING_SLA_HOURS` | `OPR-007` | high | Referral is pending and awaiting action. |
| Referral past SLA | `Referral.status in ('created','pending')` and age since `created_at` > `PRIORITY_REFERRAL_PENDING_SLA_HOURS` | `OPR-008` | urgent | Referral has been pending beyond the configured operational SLA. |
| No open tasks | No open operational records matched any rule | `OPR-000` | low | No open operational coordination tasks were found. |
| Manual override | Authorized admin override (not a rule evaluation) | `OPR-OVERRIDE` | chosen level | Priority was manually overridden by an administrator (with mandatory reason). |

## Thresholds and configuration

| Setting | Default | Status |
| --- | --- | --- |
| `PRIORITY_REPORT_REVIEW_SLA_HOURS` | 48 | Approved operational setting (human approval 2026-12-28) |
| `PRIORITY_REFERRAL_PENDING_SLA_HOURS` | 48 | Approved operational setting (human approval 2026-12-28) |
| `PRIORITY_APPOINTMENT_COORDINATION_WINDOW_HOURS` | 72 | Approved operational setting (human approval 2026-12-28) |
| `PRIORITY_RULE_VERSION` | `2026.12-v1` | Rule version marker; changing it forces a new assessment row |

Boundary behaviour: a record exactly at the SLA limit is not overdue
(`age_hours > SLA` is required). Completed, cancelled or reviewed records do not
produce reasons. Future appointments beyond the coordination window produce no
reason.

## Reason-generation logic

1. Load open reports, follow-ups, appointments and referrals for the patient.
2. For each record evaluate its rule against `now` and configured settings.
3. Append `{code, priority_level, description, entity_type, entity_id, fact}`.
4. Sort reasons by `(code, entity_id)` for deterministic output.
5. Choose level = highest-severity reason; if none, emit `OPR-000` low.
6. Compute `reason_signature = sorted("code:entity_type:entity_id")` for
   duplicate detection.

Reasons are always generated from persisted workflow rows; no reason is invented.

## Examples

```
Priority: HIGH OPERATIONAL ATTENTION
Reasons:
- Medical report is awaiting doctor review and administrative follow-up.
- Follow-up requires administrative coordination and remains pending.
```

```
Priority: URGENT OPERATIONAL ATTENTION
Reasons:
- Medical report has been awaiting doctor review beyond the configured operational SLA.
- Follow-up coordination is overdue.
```

## Product boundary

The rule set is deterministic and operational only. It is an administrative
coordination signal, not clinical decision support. It is not clinically
validated and must not be used to infer patient acuity, diagnosis or treatment
urgency. Every API response includes `not_clinical: true` and a disclaimer; the
UI shows an operational-only notice.
