"""Admin API endpoints for CareBridge AI API v1."""

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles, verify_csrf
from app.core.config import settings
from app.core.database import get_db
from app.models.appointment import Appointment
from app.models.audit_event import AuditEvent
from app.models.consent_record import ConsentRecord
from app.models.doctor_patient_assignment import DoctorPatientAssignment
from app.models.doctor_profile import DoctorProfile
from app.models.follow_up import FollowUp
from app.models.medical_report import MedicalReport
from app.models.patient_profile import PatientProfile
from app.models.referral import Referral
from app.models.grievance_ticket import GrievanceTicket
from app.models.security_incident import SecurityIncident
from app.models.user import User

from app.services.grievance_service import ticket_to_dict

router = APIRouter(tags=["admin"])


def _admin(user):
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    return user


# ---------- Dashboard ----------


@router.get("/dashboard")
def admin_dashboard(
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    total_users = db.query(User).count()
    total_patients = db.query(PatientProfile).count()
    total_doctors = db.query(DoctorProfile).count()
    verified_doctors = (
        db.query(DoctorProfile)
        .filter(DoctorProfile.verification_status == "verified")
        .count()
    )
    pending_verifications = (
        db.query(DoctorProfile)
        .filter(DoctorProfile.verification_status == "pending")
        .count()
    )
    active_assignments = (
        db.query(DoctorPatientAssignment)
        .filter(DoctorPatientAssignment.status == "active")
        .count()
    )
    pending_reviews = (
        db.query(MedicalReport).filter(MedicalReport.review_status == "pending").count()
    )
    total_appointments = db.query(Appointment).count()
    pending_referrals = (
        db.query(Referral).filter(Referral.status.in_(["created", "pending"])).count()
    )
    pending_followups = db.query(FollowUp).filter(FollowUp.status == "pending").count()
    recent_events = (
        db.query(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(10).all()
    )
    return {
        "total_users": total_users,
        "total_patients": total_patients,
        "total_doctors": total_doctors,
        "verified_doctors": verified_doctors,
        "pending_verifications": pending_verifications,
        "active_assignments": active_assignments,
        "pending_report_reviews": pending_reviews,
        "total_appointments": total_appointments,
        "pending_referrals": pending_referrals,
        "pending_followups": pending_followups,
        "recent_audit_events": [
            {
                "id": e.id,
                "action": e.action,
                "actor_role": e.actor_role,
                "target_type": e.target_type,
                "target_id": e.target_id,
                "outcome": e.outcome,
                "created_at": e.created_at,
            }
            for e in recent_events
        ],
    }


# ---------- Users ----------


@router.get("/users")
def admin_users(
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    role: str | None = None,
    status: str | None = None,
    q: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    query = db.query(User)
    if role:
        query = query.filter(User.role == role)
    if status:
        query = query.filter(User.status == status)
    if q:
        query = query.filter(User.email.ilike(f"%{q}%"))
    total = query.count()
    users = query.offset(offset).limit(limit).all()
    return {
        "items": [
            {
                "id": u.id,
                "email": u.email,
                "role": u.role,
                "status": u.status,
                "email_verified": u.email_verified,
                "created_at": u.created_at,
                "updated_at": u.updated_at,
            }
            for u in users
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/users/{user_id}")
def admin_user_detail(
    user_id: str = Path(max_length=36),
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found")
    profile = None
    if u.role == "patient" and u.patient_profile:
        profile = {"full_name": u.patient_profile.full_name}
    if u.role == "doctor" and u.doctor_profile:
        profile = {
            "full_name": u.doctor_profile.full_name,
            "specialization": u.doctor_profile.specialization,
            "verification_status": u.doctor_profile.verification_status,
        }
    return {
        "id": u.id,
        "email": u.email,
        "role": u.role,
        "status": u.status,
        "email_verified": u.email_verified,
        "created_at": u.created_at,
        "updated_at": u.updated_at,
        "profile": profile,
    }


@router.patch("/users/{user_id}/status")
def admin_user_status(
    user_id: str = Path(max_length=36),
    payload: dict | None = None,
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found")
    if u.id == user.id:
        raise HTTPException(status_code=400, detail="Cannot modify own account status")
    new_status = (payload or {}).get("status")
    if new_status not in ("active", "inactive", "suspended"):
        raise HTTPException(status_code=400, detail="Invalid status")
    old = u.status
    u.status = new_status
    db.commit()
    from app.services.auth_service import record_audit

    record_audit(
        db,
        action="user.status_changed",
        actor=user,
        target_type="user",
        target_id=u.id,
        metadata={
            "old_status": old,
            "new_status": new_status,
            "reason": (payload or {}).get("reason"),
        },
    )
    return {"id": u.id, "status": u.status}


# ---------- Doctors ----------


@router.get("/doctors")
def admin_doctors(
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    verification_status: str | None = None,
    q: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    query = db.query(DoctorProfile)
    if verification_status:
        query = query.filter(DoctorProfile.verification_status == verification_status)
    if q:
        query = query.filter(DoctorProfile.full_name.ilike(f"%{q}%"))
    total = query.count()
    doctors = query.offset(offset).limit(limit).all()
    return {
        "items": [
            {
                "id": d.id,
                "full_name": d.full_name,
                "user_id": d.user_id,
                "verification_status": d.verification_status,
                "specialization": d.specialization,
                "license_number": d.license_number,
                "created_at": d.created_at,
                "verified_at": d.verified_at,
                "verified_by": d.verified_by,
            }
            for d in doctors
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/doctors/{doctor_id}")
def admin_doctor_detail(
    doctor_id: str = Path(max_length=36),
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    d = db.query(DoctorProfile).filter(DoctorProfile.id == doctor_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Doctor not found")
    return {
        "id": d.id,
        "full_name": d.full_name,
        "user_id": d.user_id,
        "verification_status": d.verification_status,
        "specialization": d.specialization,
        "license_number": d.license_number,
        "created_at": d.created_at,
        "verified_at": d.verified_at,
        "verified_by": d.verified_by,
    }


@router.post("/doctors/{doctor_id}/verify")
def admin_verify_doctor(
    doctor_id: str = Path(max_length=36),
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    d = db.query(DoctorProfile).filter(DoctorProfile.id == doctor_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Doctor not found")
    if d.verification_status == "verified":
        raise HTTPException(status_code=409, detail="Already verified")
    if d.verification_status == "rejected":
        # allow re-verify? keep simple: allow
        pass
    from datetime import UTC, datetime

    d.verification_status = "verified"
    d.verified_by = user.id
    d.verified_at = datetime.now(UTC)
    db.commit()
    from app.services.auth_service import record_audit

    record_audit(
        db, action="doctor.verified", actor=user, target_type="doctor", target_id=d.id
    )
    return {
        "id": d.id,
        "verification_status": d.verification_status,
        "verified_at": d.verified_at,
    }


@router.post("/doctors/{doctor_id}/reject")
def admin_reject_doctor(
    doctor_id: str = Path(max_length=36),
    payload: dict | None = None,
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    d = db.query(DoctorProfile).filter(DoctorProfile.id == doctor_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Doctor not found")
    reason = (payload or {}).get("reason")
    if not reason:
        raise HTTPException(status_code=400, detail="reason required")
    d.verification_status = "rejected"
    d.verified_by = user.id
    from datetime import UTC, datetime

    d.verified_at = datetime.now(UTC)
    db.commit()
    from app.services.auth_service import record_audit

    record_audit(
        db,
        action="doctor.rejected",
        actor=user,
        target_type="doctor",
        target_id=d.id,
        metadata={"reason": reason},
    )
    return {"id": d.id, "verification_status": d.verification_status, "reason": reason}


# ---------- Assignments ----------


@router.post("/assignments", status_code=201)
def admin_create_assignment(
    payload: dict,
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    patient_id = payload.get("patient_id")
    doctor_id = payload.get("doctor_id")
    if not patient_id or not doctor_id:
        raise HTTPException(status_code=400, detail="patient_id and doctor_id required")
    patient = db.query(PatientProfile).filter(PatientProfile.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    doctor = db.query(DoctorProfile).filter(DoctorProfile.id == doctor_id).first()
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")
    if doctor.verification_status != "verified":
        raise HTTPException(status_code=400, detail="Doctor not verified")
    # user active checks
    if patient.user.status != "active" or doctor.user.status != "active":
        raise HTTPException(status_code=400, detail="Inactive account")
    existing = (
        db.query(DoctorPatientAssignment)
        .filter(
            DoctorPatientAssignment.patient_id == patient_id,
            DoctorPatientAssignment.doctor_id == doctor_id,
            DoctorPatientAssignment.status == "active",
        )
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="Active assignment already exists")
    from datetime import UTC, datetime

    assignment = DoctorPatientAssignment(
        patient_id=patient_id,
        doctor_id=doctor_id,
        assigned_by=user.id,
        status="active",
        assigned_at=datetime.now(UTC),
        reason=payload.get("reason"),
    )
    db.add(assignment)
    db.commit()
    db.refresh(assignment)
    from app.services.auth_service import record_audit

    record_audit(
        db,
        action="assignment.created",
        actor=user,
        target_type="assignment",
        target_id=assignment.id,
        metadata={"patient_id": patient_id, "doctor_id": doctor_id},
    )
    from app.services.operational_priority_service import safe_reassess_patient

    safe_reassess_patient(db, patient_id, "assignment_changed", actor=user)
    return {
        "id": assignment.id,
        "patient_id": assignment.patient_id,
        "doctor_id": assignment.doctor_id,
        "status": assignment.status,
        "assigned_at": assignment.assigned_at,
    }


@router.post("/assignments/{assignment_id}/deactivate")
def admin_deactivate_assignment(
    assignment_id: str = Path(max_length=36),
    payload: dict | None = None,
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    a = (
        db.query(DoctorPatientAssignment)
        .filter(DoctorPatientAssignment.id == assignment_id)
        .first()
    )
    if not a:
        raise HTTPException(status_code=404, detail="Assignment not found")
    if a.status != "active":
        raise HTTPException(status_code=400, detail="Assignment not active")
    a.status = "inactive"
    db.commit()
    from app.services.auth_service import record_audit

    record_audit(
        db,
        action="assignment.deactivated",
        actor=user,
        target_type="assignment",
        target_id=a.id,
        metadata={"reason": (payload or {}).get("reason")},
    )
    from app.services.operational_priority_service import safe_reassess_patient

    safe_reassess_patient(db, a.patient_id, "assignment_changed", actor=user)
    return {"id": a.id, "status": a.status}


# ---------- Audit ----------


@router.get("/audit-events")
def admin_audit_events(
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    action: str | None = None,
    actor_id: str | None = None,
    target_type: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    query = db.query(AuditEvent)
    if action:
        query = query.filter(AuditEvent.action == action)
    if actor_id:
        query = query.filter(AuditEvent.actor_id == actor_id)
    if target_type:
        query = query.filter(AuditEvent.target_type == target_type)
    total = query.count()
    events = (
        query.order_by(AuditEvent.created_at.desc()).offset(offset).limit(limit).all()
    )
    return {
        "items": [
            {
                "id": e.id,
                "actor_id": e.actor_id,
                "actor_role": e.actor_role,
                "action": e.action,
                "target_type": e.target_type,
                "target_id": e.target_id,
                "outcome": e.outcome,
                "created_at": e.created_at,
            }
            for e in events
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


# ---------- Operations ----------


@router.get("/operations")
def admin_operations(
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    return {
        "report_count": db.query(MedicalReport).count(),
        "pending_report_reviews": db.query(MedicalReport)
        .filter(MedicalReport.review_status == "pending")
        .count(),
        "referral_status_counts": {
            s: db.query(Referral).filter(Referral.status == s).count()
            for s in ["created", "accepted", "completed", "cancelled", "rejected"]
        },
        "appointment_status_counts": {
            s: db.query(Appointment).filter(Appointment.appointment_status == s).count()
            for s in ["scheduled", "completed", "cancelled"]
        },
        "followup_status_counts": {
            s: db.query(FollowUp).filter(FollowUp.status == s).count()
            for s in ["pending", "completed", "overdue"]
        },
        "assignment_counts": {
            "active": db.query(DoctorPatientAssignment)
            .filter(DoctorPatientAssignment.status == "active")
            .count(),
            "inactive": db.query(DoctorPatientAssignment)
            .filter(DoctorPatientAssignment.status == "inactive")
            .count(),
        },
        "consent_counts": {
            "granted": db.query(ConsentRecord)
            .filter(ConsentRecord.status == "granted")
            .count(),
            "withdrawn": db.query(ConsentRecord)
            .filter(ConsentRecord.status == "withdrawn")
            .count(),
        },
        "grievance_counts": {
            "open": db.query(GrievanceTicket).filter(GrievanceTicket.status == "open").count(),
            "resolved": db.query(GrievanceTicket).filter(GrievanceTicket.status == "resolved").count(),
        },
    }


# ---------- Settings (read-only) ----------


@router.get("/settings")
def admin_settings(
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    return {
        "app_name": settings.app_name,
        "app_version": settings.app_version,
        "environment": settings.environment,
        "cookie_secure": settings.cookie_secure,
        "cookie_samesite": settings.cookie_samesite,
        "max_upload_size_mb": settings.max_upload_size_mb,
        "allowed_mime_types": settings.allowed_mime_types,
        "note": "Read-only configuration overview. Secrets are environment-managed.",
    }


# ---------- Grievance tickets ----------


@router.get("/grievance-tickets")
def admin_grievance_tickets(
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    status: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    query = db.query(GrievanceTicket)
    if status:
        query = query.filter(GrievanceTicket.status == status)
    total = query.count()
    items = (
        query.order_by(GrievanceTicket.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return {
        "items": [ticket_to_dict(r) for r in items],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.post("/grievance-tickets", status_code=201)
def admin_submit_grievance(
    payload: dict,
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    """Allow admin to create a grievance on behalf of a patient."""
    patient_id = payload.get("patient_id")
    subject = payload.get("subject")
    description = payload.get("description")
    priority = payload.get("priority", "normal")
    if not patient_id or not subject or not description:
        raise HTTPException(status_code=400, detail="patient_id, subject and description required")
    patient = db.query(PatientProfile).filter(PatientProfile.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    from app.services.grievance_service import submit_grievance
    from app.services.auth_service import record_audit

    patient_user = patient.user
    if patient_user is None:
        raise HTTPException(status_code=404, detail="Patient user not found")
    try:
        ticket = submit_grievance(
            db,
            patient_user,
            subject=subject,
            description=description,
            priority=priority,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ticket_to_dict(ticket)


# ---------- Grievance ticket admin management ----------


@router.get("/grievance-tickets/{ticket_id}")
def admin_grievance_ticket_detail(
    ticket_id: str = Path(max_length=36),
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    ticket = db.query(GrievanceTicket).filter(GrievanceTicket.id == ticket_id).first()
    if ticket is None:
        raise HTTPException(status_code=404, detail="Grievance not found")
    return ticket_to_dict(ticket)


@router.patch("/grievance-tickets/{ticket_id}/status")
def admin_grievance_ticket_status(
    ticket_id: str = Path(max_length=36),
    payload: dict | None = None,
    request: Request = None,
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    from app.services.grievance_service import update_ticket_status

    ticket = db.query(GrievanceTicket).filter(GrievanceTicket.id == ticket_id).first()
    if ticket is None:
        raise HTTPException(status_code=404, detail="Grievance not found")
    status_value = (payload or {}).get("status")
    if status_value is None:
        raise HTTPException(status_code=400, detail="status required")
    ip = request.client.host if request and request.client else None
    ua = request.headers.get("user-agent") if request else None
    try:
        ticket = update_ticket_status(
            db,
            ticket,
            user,
            status=status_value,
            assigned_to=(payload or {}).get("assigned_to"),
            resolution=(payload or {}).get("resolution"),
            ip_address=ip,
            user_agent=ua,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ticket_to_dict(ticket)



# ---------- Security incidents (admin only) ----------


@router.get("/security-incidents")
def admin_list_incidents(
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    status: str | None = None,
    severity: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    from app.services.incident_service import incident_to_dict, list_incidents

    items, total = list_incidents(db, status=status, severity=severity, limit=limit, offset=offset)
    return {
        "items": [incident_to_dict(i) for i in items],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.post("/security-incidents", status_code=201)
def admin_create_incident(
    payload: dict,
    request: Request,
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    from app.services.incident_service import create_incident, incident_to_dict

    incident_type = payload.get("incident_type")
    if not incident_type:
        raise HTTPException(status_code=400, detail="incident_type required")
    severity = payload.get("severity", "medium")
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    try:
        incident = create_incident(
            db,
            incident_type=incident_type,
            severity=severity,
            description=payload.get("description"),
            reported_by=user,
            ip_address=ip,
            user_agent=ua,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return incident_to_dict(incident)


@router.get("/security-incidents/{incident_id}")
def admin_get_incident(
    incident_id: str = Path(max_length=36),
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    from app.services.incident_service import get_incident, incident_to_dict

    incident = get_incident(db, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return incident_to_dict(incident)


@router.patch("/security-incidents/{incident_id}/status")
def admin_update_incident_status(
    incident_id: str = Path(max_length=36),
    payload: dict | None = None,
    request: Request = None,
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    from app.services.incident_service import (
        get_incident,
        incident_to_dict,
        update_incident_status,
    )

    incident = get_incident(db, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    status_value = (payload or {}).get("status")
    if status_value is None:
        raise HTTPException(status_code=400, detail="status required")
    ip = request.client.host if request and request.client else None
    ua = request.headers.get("user-agent") if request else None
    try:
        incident = update_incident_status(
            db,
            incident,
            user,
            status=status_value,
            resolution_note=(payload or {}).get("resolution_note"),
            ip_address=ip,
            user_agent=ua,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return incident_to_dict(incident)


# ---------- Patient deletion requests ----------


def _deletion_error(exc) -> HTTPException:
    from app.services.privacy_service import (
        DeletionRequestConflict,
        PatientHasRetentionHold,
        StorageDeletionError,
    )

    if isinstance(exc, DeletionRequestConflict):
        return HTTPException(status_code=409, detail=str(exc))
    if isinstance(exc, PatientHasRetentionHold):
        return HTTPException(status_code=409, detail=str(exc))
    if isinstance(exc, StorageDeletionError):
        return HTTPException(status_code=500, detail=str(exc))
    return HTTPException(status_code=500, detail="Deletion failed")


@router.get("/deletion-requests")
def admin_deletion_requests(
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    status: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    from app.services.privacy_service import (
        deletion_request_to_dict,
        list_deletion_requests,
    )

    items, total = list_deletion_requests(db, status=status, limit=limit, offset=offset)
    return {
        "items": [deletion_request_to_dict(r) for r in items],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.post("/deletion-requests/{request_id}/approve")
def admin_approve_deletion_request(
    request_id: str = Path(max_length=36),
    payload: dict | None = None,
    request: Request = None,
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    from app.models.deletion_request import DeletionRequest
    from app.services.privacy_service import (
        PrivacyWorkflowError,
        approve_deletion_request,
        deletion_request_to_dict,
    )

    req = db.query(DeletionRequest).filter(DeletionRequest.id == request_id).first()
    if req is None:
        raise HTTPException(status_code=404, detail="Deletion request not found")
    ip = request.client.host if request and request.client else None
    ua = request.headers.get("user-agent") if request else None
    try:
        req = approve_deletion_request(
            db,
            req,
            user,
            note=(payload or {}).get("note"),
            ip_address=ip,
            user_agent=ua,
        )
    except PrivacyWorkflowError as exc:
        raise _deletion_error(exc) from exc
    return deletion_request_to_dict(req)


@router.post("/deletion-requests/{request_id}/reject")
def admin_reject_deletion_request(
    request_id: str = Path(max_length=36),
    payload: dict | None = None,
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    from app.models.deletion_request import DeletionRequest
    from app.services.privacy_service import (
        DeletionRequestConflict,
        deletion_request_to_dict,
        reject_deletion_request,
    )

    req = db.query(DeletionRequest).filter(DeletionRequest.id == request_id).first()
    if req is None:
        raise HTTPException(status_code=404, detail="Deletion request not found")
    try:
        req = reject_deletion_request(db, req, user, note=(payload or {}).get("note"))
    except DeletionRequestConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return deletion_request_to_dict(req)
