# Acceptance Criteria - CareBridge AI

## Common Structure

Feature:
User role:
Preconditions:
User action:
Expected result:
Failure behavior:
Permission checks:
Audit requirement:
Acceptance tests:

## Patient Profile

Feature: Patient profile management
User role: Patient
Preconditions: Patient account exists
User action: Update permitted profile fields
Expected result: Profile is saved and displayed
Failure behavior: Validation errors are shown and no partial save occurs
Permission checks: Patient can edit only own profile
Audit requirement: Profile change event
Acceptance tests: Update valid profile; reject invalid field; reject cross-user edit

## Report Upload

Feature: Report upload
User role: Patient
Preconditions: Patient is authenticated
User action: Upload a supported report file
Expected result: Upload is recorded and status is shown
Failure behavior: Upload is rejected with clear reason
Permission checks: Patient can upload only to own profile
Audit requirement: Upload event
Acceptance tests: Upload valid PDF; reject unsupported file; reject oversized file; cancel upload

## Consent

Feature: Processing consent
User role: Patient
Preconditions: Report uploaded and processing proposed
User action: Accept or withdraw consent
Expected result: Consent decision is recorded with timestamp
Failure behavior: Decision is not recorded and processing remains blocked
Permission checks: Only report owner can consent
Audit requirement: Consent creation and withdrawal events
Acceptance tests: Accept consent; withdraw consent; verify processing blocked after withdrawal

## PDF Extraction

Feature: PDF text extraction
User role: System with patient ownership
Preconditions: Consent exists and file is readable
User action: Process report
Expected result: Extracted text is stored and linked to original file
Failure behavior: Extraction failure is visible
Permission checks: Only authorized users can view extraction
Audit requirement: Processing event
Acceptance tests: Extract readable PDF; handle empty extraction; handle corrupt file

## OCR

Feature: OCR for scanned reports
User role: System with patient ownership
Preconditions: Consent exists and file is scanned or image-based
User action: Process report
Expected result: OCR result is stored or failure is shown
Failure behavior: OCR failure status is recorded
Permission checks: Only authorized users can view OCR result
Audit requirement: OCR event
Acceptance tests: OCR scanned PDF; handle unreadable scan; handle OCR service failure

## AI Explanation

Feature: Labelled AI explanation
User role: Patient and doctor
Preconditions: Extraction exists and consent allows AI processing
User action: View report details
Expected result: AI explanation appears separately from extracted facts and shows uncertainty
Failure behavior: System states AI analysis is unavailable without fabricating findings
Permission checks: Only authorized users can view AI explanation
Audit requirement: AI processing and access events
Acceptance tests: Show labelled explanation; show unavailable message; verify no fabricated patient-specific finding

## Doctor Review

Feature: Doctor review
User role: Doctor
Preconditions: Doctor is assigned to patient
User action: Record review decision
Expected result: Review decision and notes are saved
Failure behavior: Review is not saved and error is shown
Permission checks: Only assigned doctor can review
Audit requirement: Review event
Acceptance tests: Save review; reject unauthorized doctor; request additional information

## Referral

Feature: Referral management
User role: Doctor
Preconditions: Doctor is assigned to patient
User action: Create or update referral
Expected result: Referral is recorded with valid status
Failure behavior: Referral is rejected with validation message
Permission checks: Only authorized doctor can manage referral
Audit requirement: Referral events
Acceptance tests: Create referral; cancel referral; reject invalid status transition

## Appointment

Feature: Appointment management
User role: Doctor or authorized workflow
Preconditions: Patient record exists
User action: Create or update appointment
Expected result: Appointment is recorded with valid status
Failure behavior: Appointment is rejected with validation message
Permission checks: Only authorized user can manage appointment
Audit requirement: Appointment events
Acceptance tests: Schedule appointment; cancel appointment; reject invalid status transition

## Follow-Up

Feature: Follow-up management
User role: Doctor
Preconditions: Patient record exists
User action: Create follow-up with due date
Expected result: Follow-up is tracked and overdue status can be detected
Failure behavior: Follow-up is rejected with validation message
Permission checks: Only authorized doctor can manage follow-up
Audit requirement: Follow-up events
Acceptance tests: Create follow-up; mark complete; detect overdue

## Admin Assignment

Feature: Patient assignment
User role: Administrator
Preconditions: Doctor is verified
User action: Assign patient to doctor
Expected result: Assignment is recorded and scope is updated
Failure behavior: Assignment is rejected with validation message
Permission checks: Only administrator can assign
Audit requirement: Assignment event
Acceptance tests: Assign patient; reassign patient; reject unverified doctor

## Operational Priority

Feature: Operational priority
User role: Doctor or administrator
Preconditions: Workflow items exist
User action: View queue or override priority with reason
Expected result: Priority explanation and history are shown
Failure behavior: Override without reason is rejected
Permission checks: Only authorized users can override
Audit requirement: Priority override event
Acceptance tests: View priority factors; override with reason; reject override without reason

## Audit Log

Feature: Audit log review
User role: Administrator
Preconditions: Audit events exist
User action: Review audit events
Expected result: Permitted audit events are displayed
Failure behavior: Access is denied
Permission checks: Only permitted roles can review audit events
Audit requirement: Audit access event where required
Acceptance tests: View permitted events; deny unauthorized access; verify no silent edits

## Population Analytics

Feature: Population analytics
User role: Administrator
Preconditions: Aggregate data exists
User action: View dashboard
Expected result: Aggregate metrics are displayed without unnecessary PII
Failure behavior: Access is denied
Permission checks: Only permitted roles can view analytics
Audit requirement: Analytics access event where required
Acceptance tests: View aggregate metrics; deny unauthorized access; verify no patient identifiers

## Language Switching

Feature: Language switching
User role: Any user
Preconditions: User is authenticated or using public pages
User action: Switch language
Expected result: User-facing content changes to selected language
Failure behavior: Fallback language is used
 Permission checks: Language preference belongs to user
Audit requirement: Preference change event if stored
Acceptance tests: Switch to Hindi; switch to English; verify no record changes

## Authentication

Feature: Authentication
User role: All users
Preconditions: Account exists
User action: Log in or log out
Expected result: Session is created or ended securely
Failure behavior: Authentication fails without exposing details
Permission checks: Credentials are validated
Audit requirement: Authentication events where appropriate
Acceptance tests: Successful login; failed login; logout

## Authorization

Feature: Authorization
User role: All users
Preconditions: User is authenticated
User action: Access protected resource
Expected result: Access is granted only within role scope
Failure behavior: Access is denied
Permission checks: Role and scope are enforced
Audit requirement: Rejected sensitive operation event
Acceptance tests: Allow in-scope access; deny out-of-scope access; deny unauthenticated access
