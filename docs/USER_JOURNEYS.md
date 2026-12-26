# User Journeys - CareBridge AI

## Common Journey Fields

Each journey uses these fields:

- Starting condition
- User action
- System response
- Required validation
- Success state
- Failure state
- Permission requirement
- Audit event requirement
- Relevant notification

## 1. New Patient

- Starting condition: A person has not yet created a CareBridge AI account.
- User action: The person registers and creates a profile.
- System response: The system creates a patient account and profile.
- Required validation: Required profile fields are complete. Duplicate account rules are applied.
- Success state: The patient can log in and view their profile.
- Failure state: Registration is rejected. The reason is shown without exposing internal details.
- Permission requirement: Public registration flow or administrator-created account, depending on final design.
- Audit event requirement: Account creation event.
- Relevant notification: Welcome notification.

## 2. Existing Patient Uploading a Report

- Starting condition: The patient is authenticated and has an active profile.
- User action: The patient selects a report file and starts upload.
- System response: The system validates the file and stores it securely.
- Required validation: File type, file size, and ownership are validated.
- Success state: The upload is recorded and processing can begin after consent.
- Failure state: Upload is rejected. The original file is not processed.
- Permission requirement: Patient can upload only to their own profile.
- Audit event requirement: Report upload event.
- Relevant notification: Upload received.

## 3. Patient Providing Consent

- Starting condition: A report has been uploaded and processing is proposed.
- User action: The patient reviews the consent request and accepts or declines it.
- System response: The system records the consent decision and timestamp.
- Required validation: The patient must be authenticated. The consent scope must be clear.
- Success state: Processing may continue according to the consent scope.
- Failure state: Consent is not recorded. Processing remains blocked.
- Permission requirement: Only the report owner can provide consent.
- Audit event requirement: Consent creation event.
- Relevant notification: Consent recorded or processing blocked.

## 4. Patient Viewing Report-Processing Results

- Starting condition: A report exists for the patient.
- User action: The patient opens the report details page.
- System response: The system shows status, extracted information, and labelled AI explanations when available.
- Required validation: The patient must own the report.
- Success state: The patient sees current status and available results.
- Failure state: Access is denied or the report is not found.
- Permission requirement: Patient can view only their own report.
- Audit event requirement: Sensitive read event where required.
- Relevant notification: Processing completed or failed.

## 5. Doctor Reviewing a Report

- Starting condition: A doctor is assigned to a patient with an uploaded report.
- User action: The doctor opens the patient record and reviews extracted facts and AI explanations.
- System response: The system displays report content, status, extracted facts, and labelled AI explanations separately.
- Required validation: The doctor must be assigned to the patient.
- Success state: The doctor records a professional review decision.
- Failure state: Access is denied or the review cannot be saved.
- Permission requirement: Doctor scope validation.
- Audit event requirement: Doctor review event.
- Relevant notification: Review completed.

## 6. Doctor Coordinating a Referral

- Starting condition: A doctor identifies a coordination need for an assigned patient.
- User action: The doctor creates a referral with required details.
- System response: The system validates and stores the referral.
- Required validation: Required referral fields are complete. Patient assignment is valid.
- Success state: The referral is recorded and relevant users are notified.
- Failure state: Referral creation is rejected.
- Permission requirement: Doctor must be authorized for the patient.
- Audit event requirement: Referral creation event.
- Relevant notification: Referral created or updated.

## 7. Doctor Arranging an Appointment

- Starting condition: A doctor or authorized workflow needs an appointment for an assigned patient.
- User action: The user enters appointment details and saves.
- System response: The system validates and stores the appointment.
- Required validation: Required appointment fields are complete. Status is valid.
- Success state: The appointment is recorded and the patient is notified.
- Failure state: Appointment creation is rejected.
- Permission requirement: Authorized doctor or workflow.
- Audit event requirement: Appointment creation event.
- Relevant notification: Appointment created or changed.

## 8. Doctor Creating a Follow-Up

- Starting condition: A doctor identifies a follow-up need.
- User action: The doctor creates a follow-up with a due date.
- System response: The system stores the follow-up and tracks its status.
- Required validation: Due date and required details are present.
- Success state: The follow-up is pending and visible in the queue.
- Failure state: Follow-up creation is rejected.
- Permission requirement: Authorized doctor.
- Audit event requirement: Follow-up creation event.
- Relevant notification: Follow-up due or overdue.

## 9. Administrator Verifying a Doctor

- Starting condition: A doctor account requires verification.
- User action: The administrator reviews evidence and verifies or rejects the doctor.
- System response: The system updates doctor verification status.
- Required validation: Administrator permission and evidence review.
- Success state: The doctor becomes eligible for assignment.
- Failure state: Verification remains pending or is rejected.
- Permission requirement: Administrator.
- Audit event requirement: Doctor verification event.
- Relevant notification: Verification status changed.

## 10. Administrator Assigning a Patient

- Starting condition: A patient needs assignment to a doctor.
- User action: The administrator selects a verified doctor and assigns the patient.
- System response: The system validates and records the assignment.
- Required validation: Doctor is verified. Assignment rules are satisfied.
- Success state: The doctor can access the patient within scope.
- Failure state: Assignment is rejected.
- Permission requirement: Administrator.
- Audit event requirement: Patient assignment event.
- Relevant notification: Assignment updated.

## 11. Administrator Monitoring Operational Activity

- Starting condition: Operational data exists.
- User action: The administrator opens dashboards or audit views.
- System response: The system shows permitted aggregate metrics and audit events.
- Required validation: Administrator permission.
- Success state: The administrator views operational status.
- Failure state: Access is denied.
- Permission requirement: Administrator.
- Audit event requirement: Audit review access event where required.
- Relevant notification: None.

## Exceptional Scenarios

### Patient Cancels an Upload

- Starting condition: Upload is in progress.
- User action: The patient cancels.
- System response: The system stops the upload and does not process the file.
- Required validation: Cancellation request from the owner.
- Success state: No partial file is processed.
- Failure state: Cancellation cannot be completed.
- Permission requirement: Report owner.
- Audit event requirement: Upload cancellation event.
- Relevant notification: Upload cancelled.

### Consent Is Withdrawn

- Starting condition: Processing consent exists.
- User action: The patient withdraws consent.
- System response: The system records withdrawal and blocks further processing.
- Required validation: Authenticated owner.
- Success state: No new AI processing occurs.
- Failure state: Withdrawal is not recorded.
- Permission requirement: Report owner.
- Audit event requirement: Consent withdrawal event.
- Relevant notification: Processing restricted.

### OCR Fails

- Starting condition: A scanned or image report is being processed.
- User action: None.
- System response: The system marks OCR as failed and shows a clear status.
- Required validation: File exists and processing was authorized.
- Success state: Failure is visible. Manual review may follow.
- Failure state: Silent failure.
- Permission requirement: System process with user ownership checks.
- Audit event requirement: OCR failure event.
- Relevant notification: Processing failed.

### AI Service Is Unavailable

- Starting condition: Real AI processing is requested.
- User action: None.
- System response: The system states that automated AI analysis is unavailable. It does not fabricate findings.
- Required validation: Consent and authorization are present.
- Success state: Status is clear and safe.
- Failure state: Fabricated or unclear result.
- Permission requirement: System process with user ownership checks.
- Audit event requirement: AI service failure event.
- Relevant notification: Processing unavailable.

### Doctor Rejects or Requests Additional Information

- Starting condition: A doctor is reviewing a report.
- User action: The doctor records a rejection or information request.
- System response: The system stores the decision and updates status.
- Required validation: Authorized doctor and valid decision.
- Success state: Next steps are visible.
- Failure state: Decision is not saved.
- Permission requirement: Assigned doctor.
- Audit event requirement: Doctor review event.
- Relevant notification: Review completed.

### Patient Is Reassigned

- Starting condition: An assignment change is requested.
- User action: Administrator reassigns the patient.
- System response: The system updates assignment and preserves history.
- Required validation: Administrator permission and assignment rules.
- Success state: New doctor gains authorized access.
- Failure state: Assignment is not changed.
- Permission requirement: Administrator.
- Audit event requirement: Patient assignment event.
- Relevant notification: Assignment updated.

### Unauthorized User Attempts Access

- Starting condition: A user requests a protected resource.
- User action: The user attempts access.
- System response: The system denies access.
- Required validation: Authentication and authorization.
- Success state: Protected data remains secure.
- Failure state: Unauthorized access succeeds.
- Permission requirement: Role-based authorization.
- Audit event requirement: Rejected sensitive operation event.
- Relevant notification: None or security alert.

### Referral Is Cancelled

- Starting condition: A referral exists.
- User action: An authorized user cancels it.
- System response: The system records cancellation and preserves history.
- Required validation: Authorization and valid status transition.
- Success state: Referral status is cancelled.
- Failure state: Cancellation is rejected.
- Permission requirement: Authorized doctor or administrator where permitted.
- Audit event requirement: Referral cancellation event.
- Relevant notification: Referral updated.

### Follow-Up Becomes Overdue

- Starting condition: A follow-up has a due date in the past.
- User action: None.
- System response: The system marks the follow-up as overdue.
- Required validation: Due date comparison.
- Success state: Overdue status is visible in the queue.
- Failure state: Overdue status is missed.
- Permission requirement: System process with authorized viewers.
- Audit event requirement: Status change event.
- Relevant notification: Follow-up overdue.
