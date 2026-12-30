"""Appointment API endpoints for CareBridge AI API v1."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_csrf
from app.core.database import get_db
from app.models.appointment import Appointment
from app.models.doctor_patient_assignment import DoctorPatientAssignment
from app.models.doctor_profile import DoctorProfile
from app.models.patient_profile import PatientProfile
from app.models.referral import Referral
from app.models.user import User
from app.schemas.appointment import AppointmentCreate

router = APIRouter(tags=["appointments"])


@router.get("/")
def list_appointments(
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    status: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    """GET /api/v1/appointments - List appointments."""
    if user.role == "patient":
        profile = (
            db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
        )
        if not profile:
            raise HTTPException(status_code=404, detail="Patient profile not found")
        query = db.query(Appointment).filter(Appointment.patient_id == profile.id)
    elif user.role == "doctor":
        doctor_profile = (
            db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
        )
        if not doctor_profile:
            raise HTTPException(status_code=404, detail="Doctor profile not found")
        query = db.query(Appointment).filter(Appointment.doctor_id == doctor_profile.id)
    elif user.role == "admin":
        query = db.query(Appointment)
    else:
        raise HTTPException(status_code=403, detail="Forbidden")

    if status:
        query = query.filter(Appointment.appointment_status == status)
    total = query.count()
    appointments = query.offset(offset).limit(limit).all()
    return {
        "items": [
            {
                "id": a.id,
                "patient_id": a.patient_id,
                "doctor_id": a.doctor_id,
                "title": a.title,
                "scheduled_at": a.scheduled_at,
                "duration_minutes": a.duration_minutes,
                "appointment_status": a.appointment_status,
                "appointment_type": a.appointment_type,
                "notes": a.notes,
                "location": a.location,
                "created_at": a.created_at,
                "updated_at": a.updated_at,
                "cancelled_at": a.cancelled_at,
            }
            for a in appointments
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.post("/", status_code=201)
def create_appointment(
    payload: AppointmentCreate,
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    """POST /api/v1/appointments - Create a new appointment."""
    if user.role not in ("doctor", "admin"):
        raise HTTPException(status_code=403, detail="Forbidden")

    patient_id = payload.patient_id
    patient = db.query(PatientProfile).filter(PatientProfile.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    doctor_id = payload.doctor_id
    if doctor_id:
        doctor_profile = (
            db.query(DoctorProfile).filter(DoctorProfile.id == doctor_id).first()
        )
        if not doctor_profile:
            raise HTTPException(status_code=404, detail="Doctor not found")
        if user.role == "doctor":
            if user.id != doctor_profile.user_id:
                raise HTTPException(status_code=403, detail="Forbidden")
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
                    status_code=403,
                    detail="Forbidden: patient not assigned to this doctor",
                )
    else:
        doctor_id = None

    # Validate referral_id if provided
    if payload.referral_id:
        referral = db.query(Referral).filter(Referral.id == payload.referral_id).first()
        if not referral:
            raise HTTPException(status_code=404, detail="Referral not found")
        if user.role == "doctor" and referral.referred_doctor_id != doctor_id:
            raise HTTPException(
                status_code=400, detail="Referral does not match selected doctor"
            )

    from datetime import datetime as dt_module

    scheduled_at = payload.scheduled_at
    if isinstance(scheduled_at, str):
        scheduled_at = dt_module.fromisoformat(scheduled_at)

    appointment = Appointment(
        patient_id=patient_id,
        doctor_id=doctor_id,
        referral_id=payload.referral_id if payload.referral_id else None,
        title=payload.title,
        scheduled_at=scheduled_at,
        duration_minutes=payload.duration_minutes,
        appointment_type=payload.appointment_type,
        notes=payload.notes,
        location=payload.location,
    )
    db.add(appointment)
    db.commit()
    db.refresh(appointment)

    from app.services.auth_service import record_audit

    record_audit(
        db,
        action="appointment.created",
        actor=user,
        target_type="appointment",
        target_id=appointment.id,
        metadata={
            "patient_id": patient_id,
            "doctor_id": str(doctor_id) if doctor_id else None,
        },
    )
    from app.services.operational_priority_service import safe_reassess_patient

    safe_reassess_patient(db, patient_id, "appointment_created", actor=user)

    return {
        "id": appointment.id,
        "patient_id": appointment.patient_id,
        "doctor_id": str(appointment.doctor_id) if appointment.doctor_id else None,
        "title": appointment.title,
        "scheduled_at": appointment.scheduled_at,
        "duration_minutes": appointment.duration_minutes,
        "appointment_status": appointment.appointment_status,
        "appointment_type": appointment.appointment_type,
        "notes": appointment.notes,
        "location": appointment.location,
        "created_at": appointment.created_at,
    }


@router.get("/{appointment_id}")
def get_appointment(
    appointment_id: str = Path(max_length=36),
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    """GET /api/v1/appointments/{appointment_id} - Get appointment by ID."""
    appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found")
    # Access control
    if user.role == "patient":
        profile = (
            db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
        )
        if not profile or appointment.patient_id != profile.id:
            raise HTTPException(status_code=403, detail="Forbidden")
    elif user.role == "doctor":
        doctor_profile = (
            db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
        )
        if not doctor_profile or appointment.doctor_id != doctor_profile.id:
            raise HTTPException(status_code=403, detail="Forbidden")
    elif user.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    return {
        "id": appointment.id,
        "patient_id": appointment.patient_id,
        "doctor_id": str(appointment.doctor_id) if appointment.doctor_id else None,
        "title": appointment.title,
        "scheduled_at": appointment.scheduled_at,
        "duration_minutes": appointment.duration_minutes,
        "appointment_status": appointment.appointment_status,
        "appointment_type": appointment.appointment_type,
        "notes": appointment.notes,
        "location": appointment.location,
        "created_at": appointment.created_at,
        "updated_at": appointment.updated_at,
        "cancelled_at": appointment.cancelled_at,
    }


@router.patch("/{appointment_id}")
def update_appointment(
    appointment_id: str = Path(max_length=36),
    payload: dict | None = None,
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    """PATCH /api/v1/appointments/{appointment_id} - Update appointment."""
    appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found")
    # Access control
    if user.role == "patient":
        profile = (
            db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
        )
        if not profile or appointment.patient_id != profile.id:
            raise HTTPException(status_code=403, detail="Forbidden")
    elif user.role == "doctor":
        doctor_profile = (
            db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
        )
        if not doctor_profile or appointment.doctor_id != doctor_profile.id:
            raise HTTPException(status_code=403, detail="Forbidden")
    elif user.role not in ("admin",):
        raise HTTPException(status_code=403, detail="Forbidden")

    if payload:
        if payload.get("scheduled_at") is not None:
            scheduled_at = payload["scheduled_at"]
            if isinstance(scheduled_at, str):
                scheduled_at = datetime.fromisoformat(scheduled_at)
            appointment.scheduled_at = scheduled_at
        if "duration_minutes" in payload:
            appointment.duration_minutes = payload["duration_minutes"]
        if "appointment_status" in payload:
            appointment.appointment_status = payload["appointment_status"]
        if "notes" in payload:
            appointment.notes = payload["notes"]
        if "location" in payload:
            appointment.location = payload["location"]
    db.commit()
    db.refresh(appointment)
    from app.services.operational_priority_service import safe_reassess_patient

    trigger = (
        "appointment_completed"
        if payload and payload.get("appointment_status") == "completed"
        else "appointment_updated"
    )
    safe_reassess_patient(db, appointment.patient_id, trigger, actor=user)
    return {
        "id": appointment.id,
        "title": appointment.title,
        "scheduled_at": appointment.scheduled_at,
        "duration_minutes": appointment.duration_minutes,
        "appointment_status": appointment.appointment_status,
        "updated_at": appointment.updated_at,
    }


@router.post("/{appointment_id}/cancel")
def cancel_appointment(
    appointment_id: str = Path(max_length=36),
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    """POST /api/v1/appointments/{appointment_id}/cancel - Cancel appointment."""
    appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found")
    # Access control
    if user.role == "patient":
        profile = (
            db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
        )
        if not profile or appointment.patient_id != profile.id:
            raise HTTPException(status_code=403, detail="Forbidden")
    elif user.role in ("doctor", "admin"):
        doctor_profile = (
            db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
        )
        if not doctor_profile or appointment.doctor_id != doctor_profile.id:
            raise HTTPException(status_code=403, detail="Forbidden")
    else:
        raise HTTPException(status_code=403, detail="Forbidden")
    appointment.appointment_status = "cancelled"
    appointment.cancelled_at = datetime.now(UTC)
    db.commit()
    from app.services.auth_service import record_audit

    record_audit(
        db,
        action="appointment.cancelled",
        actor=user,
        target_type="appointment",
        target_id=appointment.id,
        metadata={
            "patient_id": appointment.patient_id,
            "doctor_id": str(appointment.doctor_id) if appointment.doctor_id else None,
        },
    )
    from app.services.operational_priority_service import safe_reassess_patient

    safe_reassess_patient(
        db, appointment.patient_id, "appointment_cancelled", actor=user
    )
    return {
        "id": appointment.id,
        "status": appointment.appointment_status,
        "cancelled_at": appointment.cancelled_at,
    }
