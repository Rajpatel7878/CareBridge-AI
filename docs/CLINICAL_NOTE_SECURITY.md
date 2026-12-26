# Clinical Note Security - CareBridge AI Phase 9

## Overview
This document describes the security controls for clinical notes.

## Note Creation
- Only verified doctors can create clinical notes
- Endpoint: POST /api/v1/clinical-notes
- Required: patient_id, doctor_id, note text
- Validation: Active DoctorPatientAssignment required
- Doctor must own the patient record

## Note Retrieval
- Doctors can retrieve their own notes
- Patients can view notes for their own records
- Endpoint: GET /api/v1/clinical-notes, GET /api/v1/clinical-notes/{id}
- Authorization enforced at API layer

## Security Controls
- No raw patient data exposed in API responses beyond necessary
- No password hashes, session tokens, or storage paths
- Audit events recorded for all note creation and retrieval
- Note content validated for length and required fields
- No AI-generated content presented as doctor statements

## Note History Preservation
- All notes preserved (append-only behavior)
- No silent overwrites
- Timestamp and author recorded for each note
- Audit trail maintained

## Endpoints
- POST /api/v1/clinical-notes - Create note
- GET /api/v1/clinical-notes - List notes (doctor + patient)
- GET /api/v1/clinical-notes/{id} - Get note