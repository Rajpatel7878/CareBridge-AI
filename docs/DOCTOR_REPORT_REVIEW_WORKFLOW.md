# Doctor Report Review Workflow - CareBridge AI Phase 9

## Overview
This document describes the doctor report review workflow.

## Review Process

### 1. Report List
- Doctor views reports for assigned patients
- Endpoint: GET /api/v1/doctors/me/reports
- Filters: review_status, upload_status
- Shows: filename, upload date, upload status, review status

### 2. Report Detail
- Doctor opens a specific report
- Endpoint: GET /api/v1/reports/{id}
- Shows: metadata, patient info, processing status
- Download: GET /api/v1/reports/{id}/download

### 3. Create Review
- Doctor adds review notes and status
- Endpoint: POST /api/v1/reports/{id}/reviews
- Fields: review_status, clinical_notes
- Requires: verified doctor, active assignment
- Audit event recorded

### 4. Review History
- All reviews preserved (append-only)
- Endpoint: GET /api/v1/reports/{id}/reviews
- Shows: review status, notes, reviewer, timestamp

## Review Fields
- review_status: pending, reviewed, needs_followup
- clinical_notes: Doctor-authored text
- reviewed_at: Timestamp of review
- doctor_id: Reviewing doctor
- report_id: Reviewed report

## Security Controls
- Only verified doctors can create reviews
- Only assigned doctors can review reports
- Patient cannot create reviews
- Review history is immutable (no silent overwrites)
- Audit events recorded for all review actions

## Doctor Notes vs AI Content
- Doctor notes are clearly labeled "Doctor-authored clinical notes"
- AI content (future) will be separately labeled
- Never mix AI-generated content with doctor statements
- Doctor notes stored in DoctorReview.clinical_notes field