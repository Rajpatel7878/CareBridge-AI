# Patient Consent Workflow - CareBridge AI Phase 8

## Overview
This document describes the consent management workflow for patient reports.

## Consent Principles
1. No consent is silently assumed
2. Consent is explicit and purpose-specific
3. Consent decisions are preserved (never silently overwritten)
4. Withdrawal is recorded as a new event
5. Historical consent records are immutable

## Consent Model
ConsentRecord fields:
- id: Unique identifier
- patient_id: Patient who granted consent (nullable for history preservation)
- report_id: Related report (nullable for history preservation)
- consent_type: Type of consent (e.g., "ai_processing", "data_sharing")
- purpose: Purpose description
- status: "granted" or "withdrawn"
- granted_at: Timestamp when granted
- withdrawn_at: Timestamp when withdrawn (if withdrawn)
- withdrawal_reason: Reason for withdrawal
- recorded_by: User who recorded the consent
- policy_version: Version of consent policy
- created_at: Record creation timestamp

## Consent Workflow

### Granting Consent
1. Patient selects consent purpose
2. Patient reviews consent text
3. Patient submits explicit consent
4. Backend creates ConsentRecord with status="granted"
5. granted_at timestamp recorded
6. Audit event recorded

### Withdrawing Consent
1. Patient views consent history
2. Patient selects consent to withdraw
3. Patient provides optional reason
4. Backend updates status to "withdrawn"
5. withdrawn_at timestamp recorded
6. withdrawal_reason recorded
7. Audit event recorded
8. Historical record preserved (not deleted)

### Consent History
- All consent records preserved regardless of status
- Patient can view all past consent decisions
- Withdrawal does not delete original grant record
- Consent history is append-only (no silent overwrites)

## API Endpoints
- POST /api/v1/consents - Create consent (patient only)
- POST /api/v1/consents/{id}/withdraw - Withdraw consent (patient only)
- GET /api/v1/patients/me/consents - List patient's consents
- GET /api/v1/reports/{id}/consents - List report's consents

## Consent Types
- ai_processing: Consent for AI processing of report content
- data_sharing: Consent for sharing data with healthcare providers
- research: Consent for research use

## Future Considerations
- Gemini AI integration must independently verify consent
- External AI transmission requires explicit consent
- Consent versioning for policy changes
- Consent expiration dates
- Bulk consent management