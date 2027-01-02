"""Patient API endpoints for CareBridge AI API v1."""

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_csrf
from app.core.database import get_db
from app.models.appointment import Appointment
from app.models.consent_record import ConsentRecord
from app.models.follow_up import FollowUp
from app.models.medical_report import MedicalReport
from app.models.notification import Notification
from app.models.patient_profile import PatientProfile
from app.models.referral import Referral
from app.models.user import User

router = APIRouter(tags=["patients"])


def _request_meta(request: Request | None) -> tuple[str | None, str | None]:
    if request is None:
        return None, None
    ip = request.client.host if request.client else None
    return ip, request.headers.get("user-agent")


@router.get("/me")
def patient_me(
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    """GET /api/v1/patients/me - Get current patient profile."""
    if user.role != "patient":
        raise HTTPException(status_code=403, detail="Forbidden")
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
    if profile is None:
        raise HTTPException(status_code=404, detail="Patient profile not found")
    return {
        "id": profile.id,
        "full_name": profile.full_name,
        "contact_phone": profile.contact_phone,
        "address": profile.address,
        "user_id": profile.user_id,
        "email": user.email,
        "role": user.role,
        "status": user.status,
        "email_verified": user.email_verified,
    }


@router.get("/{patient_id}")
def patient_detail(
    patient_id: str = Path(max_length=36),
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    """GET /api/v1/patients/{patient_id} - Get patient profile by ID."""
    profile = db.query(PatientProfile).filter(PatientProfile.id == patient_id).first()
    if profile is None:
        raise HTTPException(status_code=404, detail="Patient profile not found")
    if user.role == "patient" and user.id != profile.user_id:
        raise HTTPException(
            status_code=403, detail="Forbidden: access to another patient's record"
        )
    if user.role == "doctor":
        from app.models.doctor_patient_assignment import DoctorPatientAssignment
        from app.models.doctor_profile import DoctorProfile

        doctor_profile = (
            db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
        )
        if not doctor_profile or doctor_profile.verification_status != "verified":
            raise HTTPException(status_code=403, detail="Doctor not verified")
        assignment = (
            db.query(DoctorPatientAssignment)
            .filter(
                DoctorPatientAssignment.doctor_id == doctor_profile.id,
                DoctorPatientAssignment.patient_id == profile.id,
                DoctorPatientAssignment.status == "active",
            )
            .first()
        )
        if not assignment:
            raise HTTPException(
                status_code=403, detail="Forbidden: patient not assigned to this doctor"
            )
    if user.role not in ("patient", "doctor", "admin"):
        raise HTTPException(status_code=403, detail="Forbidden")
    return {
        "id": profile.id,
        "full_name": profile.full_name,
        "contact_phone": profile.contact_phone,
        "address": profile.address,
        "user_id": profile.user_id,
    }


@router.patch("/me")
def patient_update_me(
    payload: dict,
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    """PATCH /api/v1/patients/me - Update current patient profile."""
    if user.role != "patient":
        raise HTTPException(status_code=403, detail="Forbidden")
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
    if profile is None:
        raise HTTPException(status_code=404, detail="Patient profile not found")
    if "full_name" in payload:
        value = payload["full_name"]
        if value is not None and not isinstance(value, str):
            raise HTTPException(status_code=400, detail="full_name must be a string")
        profile.full_name = value[:200] if isinstance(value, str) else value
    if "contact_phone" in payload:
        value = payload["contact_phone"]
        if value is not None and not isinstance(value, str):
            raise HTTPException(
                status_code=400, detail="contact_phone must be a string"
            )
        profile.contact_phone = value[:50] if isinstance(value, str) else value
    if "address" in payload:
        value = payload["address"]
        if value is not None and not isinstance(value, str):
            raise HTTPException(status_code=400, detail="address must be a string")
        profile.address = value[:500] if isinstance(value, str) else value
    db.commit()
    db.refresh(profile)
    return {
        "id": profile.id,
        "full_name": profile.full_name,
        "contact_phone": profile.contact_phone,
        "address": profile.address,
        "user_id": profile.user_id,
    }


@router.get("/me/summary")
def patient_summary(
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    """GET /api/v1/patients/me/summary - Get patient summary."""
    if user.role != "patient":
        raise HTTPException(status_code=403, detail="Forbidden")
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
    if profile is None:
        raise HTTPException(status_code=404, detail="Patient profile not found")
    from app.models.appointment import Appointment
    from app.models.medical_report import MedicalReport

    report_count = (
        db.query(MedicalReport).filter(MedicalReport.patient_id == profile.id).count()
    )
    appointment_count = (
        db.query(Appointment).filter(Appointment.patient_id == profile.id).count()
    )
    unread_notifications = (
        db.query(Notification)
        .filter(
            Notification.recipient_user_id == user.id, Notification.read_at.is_(None)
        )
        .count()
    )
    return {
        "patient_id": profile.id,
        "full_name": profile.full_name,
        "report_count": report_count,
        "appointment_count": appointment_count,
        "unread_notifications": unread_notifications,
    }


@router.get("/me/activity")
def patient_activity(
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    """GET /api/v1/patients/me/activity - Patient activity timeline."""
    if user.role != "patient":
        raise HTTPException(status_code=403, detail="Forbidden")
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Patient profile not found")

    activities = []

    # Reports
    reports = (
        db.query(MedicalReport).filter(MedicalReport.patient_id == profile.id).all()
    )
    for r in reports:
        activities.append(
            {
                "id": f"report-{r.id}",
                "type": "report_submitted",
                "title": "Report submitted",
                "description": f"Report '{r.original_filename}' uploaded",
                "timestamp": r.uploaded_at,
            }
        )

    # Consents
    consents = (
        db.query(ConsentRecord).filter(ConsentRecord.patient_id == profile.id).all()
    )
    for c in consents:
        if c.status == "granted":
            activities.append(
                {
                    "id": f"consent-{c.id}",
                    "type": "consent_granted",
                    "title": "Consent granted",
                    "description": f"Consent for '{c.consent_type}' granted",
                    "timestamp": c.granted_at or c.created_at,
                }
            )
        elif c.status == "withdrawn":
            activities.append(
                {
                    "id": f"consent-withdrawn-{c.id}",
                    "type": "consent_withdrawn",
                    "title": "Consent withdrawn",
                    "description": f"Consent for '{c.consent_type}' withdrawn",
                    "timestamp": c.withdrawn_at or c.created_at,
                }
            )

    # Referrals
    referrals = db.query(Referral).filter(Referral.patient_id == profile.id).all()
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
        db.query(Appointment).filter(Appointment.patient_id == profile.id).all()
    )
    for a in appointments:
        activities.append(
            {
                "id": f"appointment-{a.id}",
                "type": "appointment_scheduled",
                "title": "Appointment scheduled",
                "description": f"Appointment with doctor, status: {a.appointment_status}",
                "timestamp": a.scheduled_at,
            }
        )

    # Follow-ups
    follow_ups = db.query(FollowUp).filter(FollowUp.patient_id == profile.id).all()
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


@router.get("/me/export")
def patient_export_me(
    include_document_text: bool = Query(default=False),
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    """GET /api/v1/patients/me/export - Export the patient's own data.

    Stored binary documents are never included. Extracted text is only
    included when include_document_text=true is explicitly requested.
    """
    if user.role != "patient":
        raise HTTPException(status_code=403, detail="Forbidden")
    from app.services.privacy_service import (
        PrivacyWorkflowError,
        export_patient_data,
    )

    try:
        payload = export_patient_data(
            db, user, include_document_text=include_document_text
        )
    except PrivacyWorkflowError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    safe_name = f"carebridge-export-{user.id[:8]}.json"
    return JSONResponse(
        content=payload,
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="{safe_name}"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        },
    )


@router.post("/me/deletion-requests", status_code=201)
def patient_create_deletion_request(
    payload: dict | None = None,
    request: Request = None,
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    """POST /api/v1/patients/me/deletion-requests - Request account deletion.

    Duplicate open requests return the existing request with status 200.
    """
    if user.role != "patient":
        raise HTTPException(status_code=403, detail="Forbidden")
    from app.services.privacy_service import (
        PrivacyWorkflowError,
        create_deletion_request,
        deletion_request_to_dict,
    )

    reason = (payload or {}).get("reason")
    if reason is not None and not isinstance(reason, str):
        raise HTTPException(status_code=400, detail="reason must be a string")
    ip, ua = _request_meta(request)
    try:
        req, created = create_deletion_request(
            db, user, reason=reason, ip_address=ip, user_agent=ua
        )
    except PrivacyWorkflowError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    data = deletion_request_to_dict(req)
    data["duplicate"] = not created
    return JSONResponse(status_code=201 if created else 200, content=data)


@router.get("/me/deletion-requests")
def patient_list_deletion_requests(
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    """GET /api/v1/patients/me/deletion-requests - Current patient's requests."""
    if user.role != "patient":
        raise HTTPException(status_code=403, detail="Forbidden")
    from app.models.deletion_request import DeletionRequest
    from app.services.privacy_service import deletion_request_to_dict

    items = (
        db.query(DeletionRequest)
        .filter(DeletionRequest.user_id == user.id)
        .order_by(DeletionRequest.requested_at.desc())
        .all()
    )
    return {"items": [deletion_request_to_dict(r) for r in items], "total": len(items)}


# ---------- Patient grievances ----------


@router.post("/me/grievance-tickets", status_code=201)
def patient_submit_grievance(
    payload: dict,
    request: Request,
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    """POST /api/v1/patients/me/grievance-tickets - Submit a grievance."""
    if user.role != "patient":
        raise HTTPException(status_code=403, detail="Forbidden")
    subject = payload.get("subject")
    description = payload.get("description")
    if not subject or not description:
        raise HTTPException(status_code=400, detail="subject and description required")
    priority = payload.get("priority", "normal")
    from app.services.grievance_service import submit_grievance, ticket_to_dict

    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    try:
        ticket = submit_grievance(
            db,
            user,
            subject=subject,
            description=description,
            priority=priority,
            ip_address=ip,
            user_agent=ua,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ticket_to_dict(ticket)


@router.get("/me/grievance-tickets")
def patient_list_grievances(
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    """GET /api/v1/patients/me/grievance-tickets - List own grievances."""
    if user.role != "patient":
        raise HTTPException(status_code=403, detail="Forbidden")
    from app.services.grievance_service import list_patient_tickets, ticket_to_dict

    tickets = list_patient_tickets(db, user)
    return {"items": [ticket_to_dict(t) for t in tickets], "total": len(tickets)}


@router.get("/me/grievance-tickets/{ticket_id}")
def patient_get_grievance(
    ticket_id: str = Path(max_length=36),
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    """GET /api/v1/patients/me/grievance-tickets/{ticket_id} - Retrieve one own grievance."""
    if user.role != "patient":
        raise HTTPException(status_code=403, detail="Forbidden")
    from app.services.grievance_service import get_patient_ticket, ticket_to_dict

    try:
        ticket = get_patient_ticket(db, user, ticket_id)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return ticket_to_dict(ticket)
