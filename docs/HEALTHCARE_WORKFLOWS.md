# Healthcare Workflows - CareBridge AI

## Workflow A - Report Upload and Processing

### Inputs

- Authenticated patient.
- Supported report file.
- Consent decision.

### Outputs

- Stored report record.
- Processing status.
- Extracted information.
- Labelled AI explanation when available.
- Doctor review task.

### States

- Uploaded
- Pending consent
- Processing
- Extracted
- AI available
- AI unavailable
- Failed
- Reviewed

### Validation Rules

- File type and size are validated.
- Patient ownership is validated.
- Consent must exist before AI processing.
- Processing must not occur after consent withdrawal.

### Failure Conditions

- Unsupported file.
- File too large.
- Upload interrupted.
- OCR failure.
- AI service unavailable.
- Consent missing or withdrawn.

### Permissions

- Patient owns upload.
- Doctor reviews authorized reports.
- Administrator has operational visibility only.

### Notifications

- Upload received.
- Processing completed or failed.
- Doctor review completed.

### Audit Requirements

- Upload event.
- Consent event.
- Processing event.
- Failure event.
- Review event.

## Workflow B - Doctor Review

### Inputs

- Authorized doctor.
- Patient record.
- Report and extracted facts.
- Optional labelled AI explanation.

### Outputs

- Professional review decision.
- Coordination notes.
- Updated report status.

### States

- Pending review
- In review
- Reviewed
- Additional information requested
- Rejected

### Validation Rules

- Doctor must be assigned to the patient.
- Review decision must be recorded with required fields.
- AI explanation must remain separate from extracted facts.

### Failure Conditions

- Unauthorized doctor.
- Missing review decision.
- Save failure.

### Permissions

- Assigned doctor only.
- Patient can view status where permitted.
- Administrator can view aggregates.

### Notifications

- Review completed.

### Audit Requirements

- Review event.
- Decision change event.

## Workflow C - Referral

### Inputs

- Authorized doctor.
- Patient record.
- Referral reason and destination details.

### Outputs

- Referral record.
- Referral status.
- Notifications.

### States

- Created
- Pending
- In progress
- Completed
- Cancelled

### Validation Rules

- Required referral fields are complete.
- Patient assignment is valid.
- Status transitions are valid.

### Failure Conditions

- Missing required fields.
- Unauthorized doctor.
- Invalid status transition.

### Permissions

- Authorized doctor creates and updates.
- Patient reads own referral.
- Administrator monitors aggregates.

### Notifications

- Referral created or updated.

### Audit Requirements

- Referral creation event.
- Referral update event.
- Referral cancellation event.

## Workflow D - Appointment

### Inputs

- Authorized doctor or workflow.
- Patient record.
- Appointment details.

### Outputs

- Appointment record.
- Appointment status.
- Notifications.

### States

- Scheduled
- Confirmed
- Completed
- Cancelled
- Rescheduled

### Validation Rules

- Required appointment fields are complete.
- Status transitions are valid.
- Patient ownership is valid.

### Failure Conditions

- Missing required fields.
- Unauthorized user.
- Invalid status transition.

### Permissions

- Authorized doctor or workflow.
- Patient reads own appointment.
- Administrator monitors aggregates.

### Notifications

- Appointment created or changed.

### Audit Requirements

- Appointment creation event.
- Appointment update event.
- Appointment cancellation event.

## Workflow E - Follow-Up

### Inputs

- Authorized doctor.
- Patient record.
- Follow-up requirement and due date.

### Outputs

- Follow-up record.
- Status including overdue.
- History.

### States

- Pending
- In progress
- Completed
- Overdue
- Cancelled

### Validation Rules

- Due date is present.
- Required details are present.
- Status transitions are valid.

### Failure Conditions

- Missing due date.
- Unauthorized user.
- Save failure.

### Permissions

- Authorized doctor creates and updates.
- Patient reads own follow-up.
- Administrator monitors aggregates.

### Notifications

- Follow-up due or overdue.

### Audit Requirements

- Follow-up creation event.
- Follow-up update event.
- Follow-up completion event.

## Workflow F - Administrative Assignment

### Inputs

- Administrator.
- Verified doctor.
- Patient record.

### Outputs

- Assignment record.
- Updated access scope.
- Audit event.
- Notification.

### States

- Pending assignment
- Assigned
- Reassigned
- Unassigned

### Validation Rules

- Doctor is verified.
- Assignment rules are satisfied.
- Administrator has permission.

### Failure Conditions

- Unverified doctor.
- Invalid assignment.
- Unauthorized administrator.

### Permissions

- Administrator only.
- Doctor reads assigned scope.
- Patient reads assigned doctor where permitted.

### Notifications

- Patient assignment updated.

### Audit Requirements

- Assignment creation event.
- Assignment update event.
- Assignment removal event.
