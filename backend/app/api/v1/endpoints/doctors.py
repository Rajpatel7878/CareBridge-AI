"""Doctor API endpoints for CareBridge AI API v1."""

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_csrf
from app.core.database import get_db
from app.models.appointment import Appointment
from app.models.doctor_patient_assignment import DoctorPatientAssignment
from app.models.doctor_profile import DoctorProfile
from app.models.doctor_review import DoctorReview
from app.models.follow_up import FollowUp
from app.models.notification import Notification
from app.models.referral import Referral
from app.models.user import User

router = APIRouter(tags=["doctors"])


@router.get("/me")
def doctor_me(
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    """GET /api/v1/doctors/me - Get current doctor profile."""
    if user.role != "doctor":
        raise HTTPException(status_code=403, detail="Forbidden")
    profile = db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
    if profile is None:
        raise HTTPException(status_code=404, detail="Doctor profile not found")
    return {
        "id": profile.id,
        "full_name": profile.full_name,
        "user_id": profile.user_id,
        "verification_status": profile.verification_status,
        "specialization": profile.specialization,
        "license_number": profile.license_number,
        "email": user.email,
        "role": user.role,
        "status": user.status,
    }


@router.get("/{doctor_id}")
def doctor_detail(
    doctor_id: str = Path(max_length=36),
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    """GET /api/v1/doctors/{doctor_id} - Get doctor profile by ID."""
    profile = db.query(DoctorProfile).filter(DoctorProfile.id == doctor_id).first()
    if profile is None:
        raise HTTPException(status_code=404, detail="Doctor profile not found")
    if user.role == "patient":
        raise HTTPException(status_code=403, detail="Forbidden")
    if user.role == "doctor" and user.id != profile.user_id:
        raise HTTPException(status_code=403, detail="Forbidden")
    return {
        "id": profile.id,
        "full_name": profile.full_name,
        "user_id": profile.user_id,
        "verification_status": profile.verification_status,
        "specialization": profile.specialization,
    }


@router.patch("/me")
def doctor_update_me(
    payload: dict,
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    """PATCH /api/v1/doctors/me - Update current doctor profile."""
    if user.role != "doctor":
        raise HTTPException(status_code=403, detail="Forbidden")
    profile = db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
    if profile is None:
        raise HTTPException(status_code=404, detail="Doctor profile not found")
    for field in ("full_name", "specialization", "license_number"):
        if field in payload:
            value = payload[field]
            if value is not None and not isinstance(value, str):
                raise HTTPException(status_code=400, detail=f"{field} must be a string")
            if isinstance(value, str):
                value = value[:200]
            setattr(profile, field, value)
    db.commit()
    db.refresh(profile)
    return {
        "id": profile.id,
        "full_name": profile.full_name,
        "user_id": profile.user_id,
        "verification_status": profile.verification_status,
    }


@router.get("/me/assigned-patients")
def doctor_assigned_patients(
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    """GET /api/v1/doctors/me/assigned-patients - List patients assigned to current doctor."""
    if user.role != "doctor":
        raise HTTPException(status_code=403, detail="Forbidden")
    from app.models.patient_profile import PatientProfile

    doctor_profile = (
        db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
    )
    if not doctor_profile or doctor_profile.verification_status != "verified":
        raise HTTPException(status_code=403, detail="Doctor not verified")

    assignments = (
        db.query(DoctorPatientAssignment)
        .filter(
            DoctorPatientAssignment.doctor_id == doctor_profile.id,
            DoctorPatientAssignment.status == "active",
        )
        .all()
    )
    patient_ids = [a.patient_id for a in assignments]
    patients = (
        db.query(PatientProfile).filter(PatientProfile.id.in_(patient_ids)).all()
        if patient_ids
        else []
    )
    return [
        {"id": p.id, "full_name": p.full_name, "user_id": p.user_id} for p in patients
    ]


@router.get("/me/activity")
def doctor_activity(
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    """GET /api/v1/doctors/me/activity - Doctor activity timeline."""
    if user.role != "doctor":
        raise HTTPException(status_code=403, detail="Forbidden")
    doctor_profile = (
        db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
    )
    if not doctor_profile or doctor_profile.verification_status != "verified":
        raise HTTPException(status_code=403, detail="Doctor not verified")

    activities = []

    # Reviews
    reviews = (
        db.query(DoctorReview).filter(DoctorReview.doctor_id == doctor_profile.id).all()
    )
    for r in reviews:
        activities.append(
            {
                "id": f"review-{r.id}",
                "type": "review_completed",
                "title": "Review completed",
                "description": f"Reviewed report, status: {r.review_status}",
                "timestamp": r.reviewed_at or r.created_at,
            }
        )

    # Referrals
    referrals = (
        db.query(Referral)
        .filter(Referral.referring_doctor_id == doctor_profile.id)
        .all()
    )
    for ref in referrals:
        activities.append(
            {
                "id": f"referral-{ref.id}",
                "type": "referral_created",
                "title": "Referral created",
                "description": f"Referral status: {ref.status}",
                "timestamp": ref.created_at,
            }
        )

    # Appointments
    appointments = (
        db.query(Appointment).filter(Appointment.doctor_id == doctor_profile.id).all()
    )
    for a in appointments:
        activities.append(
            {
                "id": f"appointment-{a.id}",
                "type": "appointment_scheduled",
                "title": "Appointment scheduled",
                "description": f"Appointment: {a.title}, status: {a.appointment_status}",
                "timestamp": a.scheduled_at or a.created_at,
            }
        )

    # Follow-ups
    follow_ups = (
        db.query(FollowUp).filter(FollowUp.doctor_id == doctor_profile.id).all()
    )
    for f in follow_ups:
        activities.append(
            {
                "id": f"followup-{f.id}",
                "type": "followup_created",
                "title": "Follow-up created",
                "description": f"Follow-up: {f.title}, status: {f.status}",
                "timestamp": f.created_at,
            }
        )

    # Notifications
    notifications = (
        db.query(Notification)
        .filter(
            Notification.recipient_user_id == user.id,
            Notification.read_at.is_(None),
        )
        .all()
    )
    for n in notifications:
        activities.append(
            {
                "id": f"notification-{n.id}",
                "type": "notification",
                "title": n.title,
                "description": n.message or "",
                "timestamp": n.created_at,
            }
        )

    # Sort by timestamp descending
    activities.sort(key=lambda x: x["timestamp"], reverse=True)

    total = len(activities)
    paginated = activities[offset : offset + limit]

    return {
        "items": paginated,
        "total": total,
        "limit": limit,
        "offset": offset,
    }
