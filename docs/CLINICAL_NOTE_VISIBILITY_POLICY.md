# Clinical Note Visibility Policy

## Who can create notes
Only verified doctors (role=doctor, verification_status=verified) with an active DoctorPatientAssignment to the patient.

## Who can read notes
- The authoring doctor (notes where doctor_id matches).
- The patient who owns the record (notes where patient_id matches their profile).
- Administrators (all notes).

## Who can update notes
No update endpoint exists. Notes are append-only; new notes are created instead of overwriting. Historical versions preserved by accumulation.

## Patient visibility
Patients can view their own notes via GET /api/v1/clinical-notes (filtered by patient_id=own profile).

## Administrator visibility
Administrators can list all notes or filter by patient_id.

## Association
Clinical notes are associated with patient_profiles and doctor_profiles. They are not directly associated with reports or appointments, but may reference them in free text.

## Doctor-authored vs system-generated
Clinical notes are doctor-authored only. System-generated information (audit events, AI analysis) is stored in separate tables (audit_events, ai_analysis_records) and never presented as doctor statements.

## Enforcement
Backend authorization enforced in backend/app/api/v1/endpoints/clinical_notes.py for create/list/detail. Cross-doctor isolation returns 403. Unverified doctors blocked.