from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import (
    get_current_user,
    require_roles,
    verify_csrf,
)
from app.core.database import get_db
from app.models.doctor_profile import DoctorProfile
from app.models.patient_profile import PatientProfile
from app.models.user import User

router = APIRouter(prefix="/protected", tags=["protected"])


@router.get("/patient-only")
def patient_only(user: User = Depends(require_roles("patient"))):  # noqa: B008
    return {"ok": True, "role": user.role, "user_id": user.id}


@router.get("/doctor-only")
def doctor_only(user: User = Depends(require_roles("doctor"))):  # noqa: B008
    # unverified doctors blocked from doctor-only ops
    profile = user.doctor_profile
    if profile is None or profile.verification_status != "verified":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Doctor not verified"
        )
    return {"ok": True, "role": user.role, "user_id": user.id}


@router.get("/admin-only")
def admin_only(user: User = Depends(require_roles("admin"))):  # noqa: B008
    return {"ok": True, "role": user.role, "user_id": user.id}


@router.get("/patient/{patient_user_id}")
def patient_resource(
    patient_user_id: str,
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    # Object-level: patient can only access own; doctor only if assigned; admin allowed.
    if user.role == "patient":
        if user.id != patient_user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden"
            )
        return {"ok": True, "patient_user_id": patient_user_id}
    if user.role == "doctor":
        profile = (
            db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
        )
        patient_profile = (
            db.query(PatientProfile)
            .filter(PatientProfile.user_id == patient_user_id)
            .first()
        )
        if profile is None or patient_profile is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Not found"
            )
        # assignment check via a simple in-memory? We don't have assignments table implemented.
        # For Phase 5, doctor access requires verified status; assignment enforcement documented.
        if profile.verification_status != "verified":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Doctor not verified"
            )
        return {"ok": True, "patient_user_id": patient_user_id, "doctor": user.id}
    if user.role == "admin":
        return {"ok": True, "patient_user_id": patient_user_id}
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")


@router.post("/admin-action", status_code=status.HTTP_204_NO_CONTENT)
def admin_action(
    user: User = Depends(require_roles("admin")),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    return None
