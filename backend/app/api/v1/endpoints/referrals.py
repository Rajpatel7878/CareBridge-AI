"""Referral API endpoints for CareBridge AI API v1."""

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_csrf
from app.core.database import get_db
from app.models.doctor_patient_assignment import DoctorPatientAssignment
from app.models.doctor_profile import DoctorProfile
from app.models.patient_profile import PatientProfile
from app.models.referral import Referral
from app.models.user import User

router = APIRouter(tags=["referrals"])


@router.get("/")
def list_referrals(
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    status: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    """GET /api/v1/referrals - List referrals for current user."""
    if user.role == "patient":
        profile = (
            db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
        )
        if not profile:
            raise HTTPException(status_code=404, detail="Patient profile not found")
        query = db.query(Referral).filter(Referral.patient_id == profile.id)
    elif user.role == "doctor":
        doctor_profile = (
            db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
        )
        if not doctor_profile:
            raise HTTPException(status_code=404, detail="Doctor profile not found")
        query = db.query(Referral).filter(
            (Referral.referring_doctor_id == doctor_profile.id)
            | (Referral.referred_doctor_id == doctor_profile.id)
        )
    elif user.role == "admin":
        query = db.query(Referral)
    else:
        raise HTTPException(status_code=403, detail="Forbidden")

    if status:
        query = query.filter(Referral.status == status)
    total = query.count()
    referrals = query.offset(offset).limit(limit).all()
    return {
        "items": [
            {
                "id": r.id,
                "patient_id": r.patient_id,
                "referring_doctor_id": r.referring_doctor_id,
                "referred_doctor_id": r.referred_doctor_id,
                "reason": r.reason,
                "destination": r.destination,
                "status": r.status,
                "created_at": r.created_at,
                "updated_at": r.updated_at,
                "completed_at": r.completed_at,
                "cancellation_reason": r.cancellation_reason,
            }
            for r in referrals
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.post("/", status_code=201)
def create_referral(
    payload: dict,
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    """POST /api/v1/referrals - Create a new referral."""
    if user.role not in ("doctor", "admin"):
        raise HTTPException(status_code=403, detail="Forbidden")

    patient_id = payload.get("patient_id")
    if not patient_id:
        raise HTTPException(status_code=400, detail="patient_id required")

    patient = db.query(PatientProfile).filter(PatientProfile.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    # Doctor access requires assignment
    if user.role == "doctor":
        doctor_profile = (
            db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
        )
        if not doctor_profile or doctor_profile.verification_status != "verified":
            raise HTTPException(status_code=403, detail="Doctor not verified")
        assignment = (
            db.query(DoctorPatientAssignment)
            .filter(
                DoctorPatientAssignment.doctor_id == doctor_profile.id,
                DoctorPatientAssignment.patient_id == patient_id,
                DoctorPatientAssignment.status == "active",
            )
            .first()
        )
        if not assignment:
            raise HTTPException(
                status_code=403, detail="Forbidden: patient not assigned to this doctor"
            )

    reason = payload.get("reason")
    if not reason:
        raise HTTPException(status_code=400, detail="reason required")

    referral = Referral(
        patient_id=patient_id,
        referring_doctor_id=doctor_profile.id
        if user.role == "doctor"
        else payload.get("referring_doctor_id"),
        referred_doctor_id=payload.get("referred_doctor_id"),
        reason=reason,
        destination=payload.get("destination"),
        status="created",
    )
    db.add(referral)
    db.commit()
    db.refresh(referral)

    from app.services.auth_service import record_audit

    record_audit(
        db,
        action="referral.created",
        actor=user,
        target_type="referral",
        target_id=referral.id,
        metadata={"patient_id": patient_id},
    )

    from app.services.operational_priority_service import safe_reassess_patient

    safe_reassess_patient(db, patient_id, "referral_created", actor=user)

    return {
        "id": referral.id,
        "patient_id": referral.patient_id,
        "referring_doctor_id": referral.referring_doctor_id,
        "referred_doctor_id": referral.referred_doctor_id,
        "reason": referral.reason,
        "destination": referral.destination,
        "status": referral.status,
        "created_at": referral.created_at,
    }


@router.get("/{referral_id}")
def get_referral(
    referral_id: str = Path(max_length=36),
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    """GET /api/v1/referrals/{referral_id} - Get referral by ID."""
    referral = db.query(Referral).filter(Referral.id == referral_id).first()
    if not referral:
        raise HTTPException(status_code=404, detail="Referral not found")
    # Access control
    if user.role == "patient":
        profile = (
            db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
        )
        if not profile or referral.patient_id != profile.id:
            raise HTTPException(status_code=403, detail="Forbidden")
    elif user.role == "doctor":
        doctor_profile = (
            db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
        )
        if not doctor_profile:
            raise HTTPException(status_code=403, detail="Forbidden")
        if (
            referral.referring_doctor_id != doctor_profile.id
            and referral.referred_doctor_id != doctor_profile.id
        ):
            raise HTTPException(status_code=403, detail="Forbidden")
    elif user.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    return {
        "id": referral.id,
        "patient_id": referral.patient_id,
        "referring_doctor_id": referral.referring_doctor_id,
        "referred_doctor_id": referral.referred_doctor_id,
        "reason": referral.reason,
        "destination": referral.destination,
        "status": referral.status,
        "created_at": referral.created_at,
        "updated_at": referral.updated_at,
        "completed_at": referral.completed_at,
        "cancellation_reason": referral.cancellation_reason,
    }


@router.patch("/{referral_id}")
def update_referral(
    referral_id: str = Path(max_length=36),
    payload: dict | None = None,
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    """PATCH /api/v1/referrals/{referral_id} - Update referral."""
    referral = db.query(Referral).filter(Referral.id == referral_id).first()
    if not referral:
        raise HTTPException(status_code=404, detail="Referral not found")
    # Access control
    if user.role == "doctor":
        doctor_profile = (
            db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
        )
        if not doctor_profile:
            raise HTTPException(status_code=403, detail="Forbidden")
        if (
            referral.referring_doctor_id != doctor_profile.id
            and referral.referred_doctor_id != doctor_profile.id
        ):
            raise HTTPException(status_code=403, detail="Forbidden")
    elif user.role not in ("admin",):
        raise HTTPException(status_code=403, detail="Forbidden")

    if payload:
        if "status" in payload:
            referral.status = payload["status"]
        if "destination" in payload:
            referral.destination = payload["destination"]
        if "cancellation_reason" in payload:
            referral.cancellation_reason = payload["cancellation_reason"]
    db.commit()
    db.refresh(referral)

    from app.services.operational_priority_service import safe_reassess_patient

    trigger = (
        "referral_completed"
        if payload and payload.get("status") == "completed"
        else "referral_updated"
    )
    safe_reassess_patient(db, referral.patient_id, trigger, actor=user)
    return {
        "id": referral.id,
        "patient_id": referral.patient_id,
        "status": referral.status,
        "destination": referral.destination,
    }
