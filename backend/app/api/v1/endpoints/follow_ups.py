"""Follow-up API endpoints for CareBridge AI API v1."""

from datetime import UTC

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_csrf
from app.core.database import get_db
from app.models.doctor_patient_assignment import DoctorPatientAssignment
from app.models.doctor_profile import DoctorProfile
from app.models.follow_up import FollowUp
from app.models.patient_profile import PatientProfile
from app.models.user import User

router = APIRouter(tags=["follow-ups"])


@router.get("/")
def list_follow_ups(
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    status: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    """GET /api/v1/follow-ups - List follow-ups."""
    if user.role == "patient":
        profile = (
            db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
        )
        if not profile:
            raise HTTPException(status_code=404, detail="Patient profile not found")
        query = db.query(FollowUp).filter(FollowUp.patient_id == profile.id)
    elif user.role == "doctor":
        doctor_profile = (
            db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
        )
        if not doctor_profile:
            raise HTTPException(status_code=404, detail="Doctor profile not found")
        query = db.query(FollowUp).filter(FollowUp.doctor_id == doctor_profile.id)
    elif user.role == "admin":
        query = db.query(FollowUp)
    else:
        raise HTTPException(status_code=403, detail="Forbidden")

    if status:
        query = query.filter(FollowUp.status == status)
    total = query.count()
    follow_ups = query.offset(offset).limit(limit).all()
    return {
        "items": [
            {
                "id": f.id,
                "patient_id": f.patient_id,
                "doctor_id": f.doctor_id,
                "title": f.title,
                "due_at": f.due_at,
                "status": f.status,
                "notes": f.notes,
                "created_at": f.created_at,
                "completed_at": f.completed_at,
            }
            for f in follow_ups
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.post("/", status_code=201)
def create_follow_up(
    payload: dict,
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    """POST /api/v1/follow-ups - Create a follow-up."""
    if user.role not in ("doctor", "admin"):
        raise HTTPException(status_code=403, detail="Forbidden")

    patient_id = payload.get("patient_id")
    if not patient_id:
        raise HTTPException(status_code=400, detail="patient_id required")

    patient = db.query(PatientProfile).filter(PatientProfile.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    doctor_id = None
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
        doctor_id = doctor_profile.id
    elif user.role == "admin":
        doctor_id = payload.get("doctor_id")

    title = payload.get("title")
    if not title:
        raise HTTPException(status_code=400, detail="title required")
    due_at = payload.get("due_at")
    if not due_at:
        raise HTTPException(status_code=400, detail="due_at required")

    from datetime import datetime as dt_module

    if isinstance(due_at, str):
        due_at = dt_module.fromisoformat(due_at)

    follow_up = FollowUp(
        patient_id=patient_id,
        doctor_id=doctor_id,
        related_report_id=payload.get("related_report_id"),
        related_referral_id=payload.get("related_referral_id"),
        title=title,
        due_at=due_at,
        status=payload.get("status", "pending"),
        notes=payload.get("notes"),
    )
    db.add(follow_up)
    db.commit()
    db.refresh(follow_up)

    from app.services.auth_service import record_audit

    record_audit(
        db,
        action="followup.created",
        actor=user,
        target_type="followup",
        target_id=follow_up.id,
        metadata={"patient_id": patient_id},
    )

    from app.services.operational_priority_service import safe_reassess_patient

    safe_reassess_patient(db, patient_id, "follow_up_created", actor=user)

    return {
        "id": follow_up.id,
        "patient_id": follow_up.patient_id,
        "doctor_id": follow_up.doctor_id,
        "title": follow_up.title,
        "due_at": follow_up.due_at,
        "status": follow_up.status,
        "notes": follow_up.notes,
        "created_at": follow_up.created_at,
    }


@router.get("/{follow_up_id}")
def get_follow_up(
    follow_up_id: str = Path(max_length=36),
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    """GET /api/v1/follow-ups/{follow_up_id} - Get follow-up by ID."""
    follow_up = db.query(FollowUp).filter(FollowUp.id == follow_up_id).first()
    if not follow_up:
        raise HTTPException(status_code=404, detail="Follow-up not found")
    # Access control
    if user.role == "patient":
        profile = (
            db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
        )
        if not profile or follow_up.patient_id != profile.id:
            raise HTTPException(status_code=403, detail="Forbidden")
    elif user.role == "doctor":
        doctor_profile = (
            db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
        )
        if not doctor_profile or follow_up.doctor_id != doctor_profile.id:
            raise HTTPException(status_code=403, detail="Forbidden")
    elif user.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    return {
        "id": follow_up.id,
        "patient_id": follow_up.patient_id,
        "doctor_id": follow_up.doctor_id,
        "title": follow_up.title,
        "due_at": follow_up.due_at,
        "status": follow_up.status,
        "notes": follow_up.notes,
        "created_at": follow_up.created_at,
        "completed_at": follow_up.completed_at,
    }


@router.patch("/{follow_up_id}")
def update_follow_up(
    follow_up_id: str = Path(max_length=36),
    payload: dict | None = None,
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    """PATCH /api/v1/follow-ups/{follow_up_id} - Update follow-up."""
    follow_up = db.query(FollowUp).filter(FollowUp.id == follow_up_id).first()
    if not follow_up:
        raise HTTPException(status_code=404, detail="Follow-up not found")
    # Access control
    if user.role == "patient":
        profile = (
            db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
        )
        if not profile or follow_up.patient_id != profile.id:
            raise HTTPException(status_code=403, detail="Forbidden")
    elif user.role == "doctor":
        doctor_profile = (
            db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
        )
        if not doctor_profile or follow_up.doctor_id != doctor_profile.id:
            raise HTTPException(status_code=403, detail="Forbidden")
    elif user.role not in ("admin",):
        raise HTTPException(status_code=403, detail="Forbidden")

    if payload:
        if "title" in payload:
            follow_up.title = payload["title"]
        if "due_at" in payload:
            due_at = payload["due_at"]
            if isinstance(due_at, str):
                from datetime import datetime as _dt

                due_at = _dt.fromisoformat(due_at)
            follow_up.due_at = due_at
        if "status" in payload:
            follow_up.status = payload["status"]
        if "notes" in payload:
            follow_up.notes = payload["notes"]
        if payload.get("status") == "completed" and not follow_up.completed_at:
            from datetime import datetime

            follow_up.completed_at = datetime.now(UTC)
    db.commit()
    db.refresh(follow_up)

    from app.services.operational_priority_service import safe_reassess_patient

    trigger = "follow_up_updated"
    if payload and payload.get("status") == "completed":
        trigger = "follow_up_completed"
    elif payload and payload.get("status") == "cancelled":
        trigger = "follow_up_cancelled"
    safe_reassess_patient(db, follow_up.patient_id, trigger, actor=user)
    return {
        "id": follow_up.id,
        "title": follow_up.title,
        "due_at": follow_up.due_at,
        "status": follow_up.status,
        "notes": follow_up.notes,
        "completed_at": follow_up.completed_at,
    }
