# Notification and Audit Requirements - CareBridge AI

## 1. Notification Events

- Upload received.
- Processing completed.
- Processing failed.
- Doctor review completed.
- Referral created.
- Referral updated.
- Appointment created.
- Appointment changed.
- Follow-up due.
- Follow-up overdue.
- Patient assignment updated.
- Consent recorded.
- Consent withdrawn.

## 2. Notification Rules

- Notifications must be relevant to the recipient.
- Notifications must not expose unauthorized data.
- Notifications must use clear status language.
- Notification delivery channels will be finalized in later phases.

## 3. Audit Events

- Authentication-related events where appropriate.
- Permission-sensitive operations.
- Consent creation.
- Consent withdrawal.
- Document processing.
- Doctor review.
- Referral changes.
- Appointment changes.
- Follow-up changes.
- Patient assignments.
- Priority overrides.
- Administrative actions.
- Rejected sensitive operations where appropriate.

## 4. Audit Event Fields

Every audit event must include:

- Event actor.
- Action.
- Target record.
- Timestamp.
- Outcome.
- Relevant reason or metadata.

## 5. Audit Integrity

- Audit history must not be silently editable by ordinary application users.
- Audit records must preserve chronological history.
- Audit access must follow permission rules.
- Administrative audit review must be logged where appropriate.

## 6. Privacy in Notifications and Audit

- Minimize personal data in notifications.
- Avoid medical details in notification previews where possible.
- Audit metadata must not include unnecessary sensitive content.
