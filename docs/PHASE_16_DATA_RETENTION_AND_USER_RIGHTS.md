# Phase 16 — Data Retention and User Rights

## Overview

This document reviews existing data-retention behavior and identifies missing policies for CareBridge AI. Retention periods are not invented; unknown periods are marked as "pending legal approval."

## Retention and deletion by data category

### Patient accounts

- **Existing behavior**: User account created on registration; status field (`active`/`inactive`). No account deletion endpoint observed. SQLAlchemy cascade deletes sessions, profiles on `User` deletion, but no endpoint triggers it.
- **Retention policy**: Not defined. Pending legal approval.
- **Deletion on request**: Not implemented.
- **Gap**: No user-initiated account closure.

### Medical reports

- **Existing behavior**: Reports persist indefinitely. `MedicalReport` linked to `PatientProfile` via FK with `ondelete="CASCADE"`. Deleting a patient profile (if implemented) would cascade-delete reports.
- **Retention policy**: Not defined. Pending legal approval.
- **Deletion on request**: Not implemented (no endpoint).
- **Gap**: No mechanism to delete a report after upload.

### Extracted text

- **Existing behavior**: `ReportExtraction` linked to `MedicalReport` via FK with `ondelete="CASCADE"`. Deleted when report is deleted (if implemented).
- **Retention policy**: Same as medical reports. Pending legal approval.
- **Deletion on request**: Not implemented.

### AI analysis

- **Existing behavior**: `AIAnalysisRecord` persists indefinitely, even after consent withdrawal (historical preservation). Linked to `MedicalReport` via FK with `ondelete="CASCADE"`.
- **Retention policy**: Not defined. Pending legal approval.
- **Deletion on request**: Not implemented.
- **Gap**: Patient cannot request removal of AI analysis history.

### Consent records

- **Existing behavior**: Consent records are never deleted; withdrawn consents retain status "withdrawn" with `withdrawn_at` timestamp. This is intentional for audit purposes.
- **Retention policy**: Indefinite (audit trail). Pending legal approval for maximum retention.
- **Deletion on request**: Not implemented (and should not be, for audit integrity).
- **Gap**: No documented retention maximum.

### Clinical notes (doctor reviews)

- **Existing behavior**: `DoctorReview` linked to `MedicalReport` via FK with `ondelete="CASCADE"`. Persists indefinitely.
- **Retention policy**: Not defined. Pending legal approval.
- **Deletion on request**: Not implemented.

### Appointments

- **Existing behavior**: `Appointment` persists indefinitely. Linked to `PatientProfile` and `DoctorProfile` via FKs.
- **Retention policy**: Not defined. Pending legal approval.
- **Deletion on request**: Not implemented.

### Referrals

- **Existing behavior**: `Referral` persists indefinitely.
- **Retention policy**: Not defined. Pending legal approval.
- **Deletion on request**: Not implemented.

### Follow-ups

- **Existing behavior**: `FollowUp` persists indefinitely.
- **Retention policy**: Not defined. Pending legal approval.
- **Deletion on request**: Not implemented.

### Notifications

- **Existing behavior**: `Notification` persists indefinitely; `read_at` nullable. No cleanup observed.
- **Retention policy**: Not defined. Pending legal approval.
- **Deletion on request**: Not implemented.

### Audit records

- **Existing behavior**: `AuditEvent` persists indefinitely. No cleanup observed.
- **Retention policy**: Not defined. Pending legal approval (CERT-In may require 180 days minimum).
- **Deletion on request**: Should not be deletable by users (audit integrity). Admin-only access.
- **Gap**: No documented retention maximum or archival policy.

### Logs

- **Existing behavior**: Application logs written to stdout; no rotation or retention configured.
- **Retention policy**: Not defined. Pending legal approval (CERT-In may require 180 days).
- **Deletion on request**: N/A (logs are operational, not user-facing).

### Backups

- **Existing behavior**: No backup procedure scripted. Docker volume `postgres_data` is the only persistence mechanism.
- **Retention policy**: Not defined. Pending legal approval.
- **Deletion on request**: N/A.

## User rights handling

### Account closure

- **Status**: Not implemented. No endpoint to close or deactivate a user account. Status field exists (`active`/`inactive`) but only admins can change it via `/api/v1/admin/users/{user_id}/status`.
- **Gap**: Patient cannot self-close account.

### Access and correction requests

- **Status**: Partially implemented. Patients can read their own profile (`GET /api/v1/patients/me`) and update limited fields (`PATCH /api/v1/patients/me`). No full data export endpoint.
- **Gap**: No comprehensive "download my data" endpoint covering reports, extractions, AI analyses, consent history, appointments, etc.

### Consent withdrawal

- **Status**: Implemented for AI processing. Patient can grant and withdraw consent via dedicated endpoints. Withdrawal preserves history.
- **Gap**: No mechanism to withdraw from general data processing (only AI-specific consent exists).

### Data deletion requests

- **Status**: Not implemented. No endpoint to delete user data on request.
- **Gap**: Critical for regulatory compliance (DPDP Act right to erasure).

### Legal or clinical retention requirements

- **Status**: Unknown. No legal retention periods defined in code or documentation. Medical records may have clinical retention requirements (e.g., for malpractice defense, continuity of care).
- **Gap**: Must be defined with legal and clinical input before production.

### Backup expiration

- **Status**: Not implemented. No backup procedure or expiration policy.
- **Gap**: Critical for data protection.

### Audit-history preservation

- **Status**: Audit events are append-only in application code. No update/delete endpoints observed.
- **Gap**: Database-level protection (read-only user, append-only table) not configured. Backup of audit logs not documented.

### Data export requests

- **Status**: Not implemented. No endpoint to export user data in a machine-readable format.
- **Gap**: Critical for regulatory compliance (DPDP Act right to access).

## Summary of gaps

| Gap | Severity | Owner |
|-----|----------|-------|
| No data retention policy defined | High | Legal + Product |
| No account closure endpoint | Medium | Engineering |
| No data export endpoint | High | Engineering |
| No data deletion endpoint | High | Engineering |
| No backup/restore procedure | High | DevOps |
| No audit log retention policy | Medium | Legal + DevOps |
| No consent withdrawal for general processing | Medium | Product + Legal |
| No log retention policy | Medium | DevOps + Legal |

## Recommendations

1. **Do not implement destructive deletion** without an approved retention policy. Mark all retention periods as "pending legal approval."
2. **Implement data subject access** (export) and erasure endpoints once legal requirements are defined.
3. **Document backup and restore procedures** with encryption and expiration.
4. **Add account closure** endpoint with cascade deletion (respecting clinical retention requirements).
5. **Engage legal counsel** to define retention periods for each data category, especially medical records and audit logs.
6. **Do not claim** that the system supports user rights until verified by implementation and testing.