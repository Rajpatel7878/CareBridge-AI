from __future__ import annotations

import secrets
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.models.grievance_ticket import GrievanceTicket
from app.models.patient_profile import PatientProfile
from app.models.user import User
from app.services.auth_service import record_audit

GRIEVANCE_STATUSES = {"open", "in_progress", "resolved", "closed", "escalated"}


def _get_patient_profile(db: Session, user: User) -> PatientProfile:
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
    if profile is None:
        raise ValueError("Patient profile not found")
    return profile


def submit_grievance(
    db: Session,
    user: User,
    *,
    subject: str,
    description: str,
    priority: str = "normal",
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> GrievanceTicket:
    if user.role != "patient":
        raise PermissionError("Only patients may submit grievances")
    profile = _get_patient_profile(db, user)
    reference = "GRV-" + secrets.token_hex(4).upper()
    ticket = GrievanceTicket(
        reference=reference,
        patient_id=profile.id,
        user_id=user.id,
        subject=subject.strip()[:200],
        description=description.strip(),
        priority=priority if priority in {"low", "normal", "high", "urgent"} else "normal",
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    record_audit(
        db,
        action="grievance.submitted",
        actor=user,
        target_type="grievance",
        target_id=ticket.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={"reference": reference, "priority": ticket.priority},
    )
    return ticket


def get_patient_ticket(db: Session, user: User, ticket_id: str) -> GrievanceTicket:
    if user.role != "patient":
        raise PermissionError("Forbidden")
    profile = _get_patient_profile(db, user)
    ticket = (
        db.query(GrievanceTicket)
        .filter(GrievanceTicket.id == ticket_id, GrievanceTicket.patient_id == profile.id)
        .first()
    )
    if ticket is None:
        raise ValueError("Grievance not found")
    return ticket


def list_patient_tickets(db: Session, user: User) -> list[GrievanceTicket]:
    if user.role != "patient":
        raise PermissionError("Forbidden")
    profile = _get_patient_profile(db, user)
    return (
        db.query(GrievanceTicket)
        .filter(GrievanceTicket.patient_id == profile.id)
        .order_by(GrievanceTicket.created_at.desc())
        .all()
    )


def list_all_tickets(
    db: Session,
    *,
    status: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[GrievanceTicket], int]:
    query = db.query(GrievanceTicket)
    if status:
        query = query.filter(GrievanceTicket.status == status)
    total = query.count()
    items = query.order_by(GrievanceTicket.created_at.desc()).offset(offset).limit(limit).all()
    return items, total


def update_ticket_status(
    db: Session,
    ticket: GrievanceTicket,
    admin: User,
    *,
    status: str,
    assigned_to: str | None = None,
    resolution: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> GrievanceTicket:
    if status not in GRIEVANCE_STATUSES:
        raise ValueError("Invalid status")
    old_status = ticket.status
    ticket.status = status
    if assigned_to is not None:
        ticket.assigned_to = assigned_to
    if resolution is not None:
        ticket.resolution = resolution
    ticket.updated_at = datetime.now(UTC)
    if status in {"resolved", "closed"}:
        ticket.resolved_at = datetime.now(UTC)
    db.commit()
    db.refresh(ticket)
    record_audit(
        db,
        action="grievance.status_changed",
        actor=admin,
        target_type="grievance",
        target_id=ticket.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={"old_status": old_status, "new_status": status},
    )
    return ticket


def ticket_to_dict(ticket: GrievanceTicket) -> dict:
    return {
        "id": ticket.id,
        "reference": ticket.reference,
        "patient_id": ticket.patient_id,
        "user_id": ticket.user_id,
        "subject": ticket.subject,
        "description": ticket.description,
        "status": ticket.status,
        "priority": ticket.priority,
        "assigned_to": ticket.assigned_to,
        "resolution": ticket.resolution,
        "created_at": ticket.created_at.isoformat() if ticket.created_at else None,
        "updated_at": ticket.updated_at.isoformat() if ticket.updated_at else None,
        "resolved_at": ticket.resolved_at.isoformat() if ticket.resolved_at else None,
    }