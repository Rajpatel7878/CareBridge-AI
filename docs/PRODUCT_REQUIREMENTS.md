# Product Requirements - CareBridge AI

## 1. Healthcare Coordination Problem

Healthcare teams often handle reports, referrals, appointments, and follow-ups across separate tools. Patients may not understand processing status. Doctors may lack a clear view of pending coordination work. Administrators may lack operational visibility. CareBridge AI addresses this by providing one coordination platform for patients, doctors, and administrators.

## 2. Users Affected

- Patients who need to upload reports and understand next steps.
- Doctors who review reports and coordinate care.
- Administrators who manage users, assignments, and operations.
- Care teams that need queue visibility and follow-up tracking.

## 3. How CareBridge AI Addresses the Problem

CareBridge AI provides:

- Patient profiles and report upload workflows.
- Explicit consent before document processing.
- PDF text extraction and OCR.
- Clearly labelled AI explanations.
- Doctor review and coordination actions.
- Referrals, appointments, and follow-ups.
- Administrative assignment management.
- Operational prioritization for pending work.
- Population-level operational analytics.
- English and Hindi language support.

## 4. Value Delivered to Patients

- Clear status for uploaded reports.
- Transparent consent choices.
- Access to extracted information and labelled AI explanations.
- Visibility into review, referral, appointment, and follow-up status.
- Simpler navigation of care coordination steps.

## 5. Value Delivered to Doctors

- A focused view of authorized patients.
- Review of extracted facts and labelled AI explanations.
- Ability to record professional decisions.
- Referral, appointment, and follow-up coordination.
- Queue visibility for pending work.

## 6. Value Delivered to Administrators

- User and doctor verification management.
- Patient-to-doctor assignment management.
- Operational workflow monitoring.
- Aggregate analytics with privacy limits.
- Audit event review.

## 7. Role of AI

AI supports report understanding by summarizing and explaining extracted content. AI must remain assistive. AI must not replace clinical judgment.

## 8. Limits of AI

AI must not:

- Diagnose diseases.
- Prescribe medication.
- Present unvalidated predictions as clinical facts.
- Invent medical values or reference ranges.
- Claim that a simulated response is a real AI analysis.
- Fabricate patient-specific findings when real AI processing is unavailable.

## 9. Care Coordination vs Clinical Decision-Making

Care coordination organizes information, tasks, referrals, appointments, and follow-ups. Clinical decision-making requires qualified medical professionals. CareBridge AI supports coordination. It does not make clinical decisions.

## 10. Current Prototype Objectives

- Demonstrate core workflows with synthetic data.
- Show consent-based processing.
- Show labelled simulated AI analysis for synthetic reports.
- Show doctor review and coordination actions.
- Show operational queue concepts.
- Show audit and notification concepts.

## 11. Future Production Objectives

- PostgreSQL persistence.
- Verified authentication and authorization.
- Secure document storage.
- Real AI integration with consent and governance.
- Monitoring, backup, and recovery.
- Privacy and legal review.
- Operational ownership.

## 12. Features Outside Project Scope

- Emergency triage.
- Independent diagnosis.
- Medication prescription.
- Real-time clinical monitoring.
- Automated treatment recommendations.
- Unvalidated clinical risk scoring.
- Direct integration with external hospital systems unless approved later.
