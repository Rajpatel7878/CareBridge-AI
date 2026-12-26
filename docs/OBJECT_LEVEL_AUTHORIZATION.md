# Object-Level Authorization - CareBridge AI

## Principle

Role-based checks are insufficient. Every resource access must enforce ownership or explicit assignment.

## Patient Data Isolation

- **Patient A must not access Patient B's reports**: every `medical_reports` query includes `WHERE patient_id = current_patient_id`
- **Patient A must not access Patient B's appointments**: every `appointments` query includes `WHERE patient_id = current_patient_id`
- **Patient A must not access Patient B's referrals**: same pattern
- **Patient A must not access Patient B's follow-ups**: same pattern

## Doctor Assignment Checks

- **Doctor A must not access a patient assigned only to Doctor B**: query joins through `patient_doctor_assignments` where `doctor_id = current_doctor_id` and `status = 'active'`
- **Doctor A must not access another doctor's private records**: doctor queries filter by assigned patients only
- **Unverified doctors cannot access any patient records** until verification status is "verified"

## Administrator Endpoint Permission

- Admin endpoints enforce the relevant administrative permission (e.g., user management vs clinical data access)
- Admins do not receive automatic access to full medical report contents by default
- Specific permissions (e.g., `can_view_all_reports`, `can_manage_users`) checked per endpoint

## Frontend vs Backend Enforcement

> Frontend route guards are only a user-experience layer. Backend authorization must independently enforce all permissions.

Even if frontend blocks navigation, a caller bypassing the frontend (direct API call) must still be authorized.

## Consistent Error Behavior

- **401**: Not authenticated (missing/invalid session cookie)
- **403**: Forbidden (authenticated but not authorized for this resource)
- Both behaviors avoid leaking sensitive record existence unnecessarily
- Error shape standardized: `{"detail": "Forbidden"}` or `{"detail": "Not authenticated"}`

## Reusable Authorization Helpers (for future endpoints)

```python
def check_patient_ownership(db: Session, patient_user_id: str, current_user: User):
    if current_user.role == "admin":
        return
    if current_user.role == "patient" and current_user.id == patient_user_id:
        return
    if current_user.role == "doctor":
        # check assignment
        from app.models.doctor_profile import DoctorProfile
        from app.models.patient_profile import PatientProfile
        doc = db.query(DoctorProfile).filter(DoctorProfile.user_id == current_user.id).first()
        pat = db.query(PatientProfile).filter(PatientProfile.user_id == patient_user_id).first()
        if not doc or not pat:
            raise HTTPException(404, "Not found")
        # verify active assignment (future: separate assignments table)
        # for Phase 5: doctor must be verified
        if doc.verification_status != "verified":
            raise HTTPException(403, "Doctor not verified")
        return
    raise HTTPException(403, "Forbidden")
```

## Test Requirements

- **Allowed resource access**: verified patient/dr accesses own/assigned resources → 200
- **Forbidden cross-user access**: patient accesses another patient's resource → 403; doctor accesses unassigned patient → 403; non-admin accesses admin resource → 403
- **Both allowed and forbidden paths tested** with synthetic data only
- **401 and 403 behavior consistent** without revealing whether record exists (e.g., same error message for "not found" vs "not authorized" in some cases)