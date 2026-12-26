# Role-Based Access Control - CareBridge AI

## Roles

Three distinct roles in v1: `patient`, `doctor`, `admin`. A user has exactly one role.

### Patient

**Capabilities**:
- Access own profile
- Access own report records
- Access own appointments
- Access own referrals
- Access own follow-ups
- Access own notifications

**Restrictions**:
- Cannot access another patient's records
- Cannot access doctor-only functions
- Cannot access administrator functions
- Cannot change own role
- Cannot mark themselves as verified doctor

### Doctor

**Capabilities**:
- Access own profile
- View patients assigned to them
- Access permitted reports of assigned patients
- Doctor-specific coordination functions (future)

**Restrictions**:
- Cannot access unassigned patients' records
- Cannot access administrator functions
- Cannot change own verification status
- Cannot assign themselves patients
- Cannot escalate own privileges

### Administrator

**Capabilities**:
- Manage users within policy
- Verify doctors with evidence
- Manage doctor assignments
- View permitted aggregate analytics
- Review audit events

**Restrictions**:
- Do not automatically receive unlimited access to medical report contents
- Separate user-management permissions from clinical data access
- Least privilege principle

## Authorization Design

### Backend Dependencies

```python
# app/api/deps.py
def require_roles(*roles: str) -> Callable:
    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(403, "Forbidden")
        return user
    return checker
```

Usage:

```python
@router.get("/patients/{patient_id}", dependencies=[Depends(verify_csrf)])
def patient_resource(..., user: User = Depends(require_roles("patient"))):
    ...

@router.get("/doctors/assigned", dependencies=[Depends(verify_csrf)])
def doctor_assigned(...,
    user: User = Depends(require_roles("doctor")),
):
    ...
```

### Role-Change Gate

- Role changes admin-only and audited
- Users cannot self-assign privileged roles during registration
- Registration allowlist: only `patient` and `doctor`; `admin` blocked for self-registration

## Object-Level Authorization (Separate Doc)

Role checks alone are insufficient; see `docs/OBJECT_LEVEL_AUTHORIZATION.md`.

## Patient Data Isolation

Every patient-owned query filters by `patient_id`. No cross-patient joins without explicit authorization.

## Doctor Assignment Restrictions

- Only verified doctors can be assigned (enforced in service layer)
- Assignment changes admin-only
- Patient must have active assignment to doctor to allow doctor access

## Audit Requirement

All role-verified access and role-changes are logged as audit events.

## Test Scenarios

- Patient accesses own profile → 200
- Patient accesses another patient's profile → 403
- Doctor accesses assigned patient → 200 (if verified and assigned)
- Doctor accesses unassigned patient → 403
- Patient cannot access doctor routes → 403 (frontend redirect + backend 403)
- Non-admin cannot access admin operations → 403
- Privileged role escalation blocked → 403 (registration role allowlist)