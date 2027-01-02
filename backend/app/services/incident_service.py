from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.models.security_incident import SecurityIncident
from app.models.user import User
from app.services.auth_service import record_audit

INCIDENT_SEVERITIES = {"low", "medium", "high", "critical"}
INCIDENT_STATUSES = {"open", "investigating", "resolved", "closed"}


def create_incident(
    db: Session,
    *,
    incident_type: str,
    severity: str = "medium",
    description: str | None = None,
    reported_by: User | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> SecurityIncident:
    if severity not in INCIDENT_SEVERITIES:
        raise ValueError("Invalid severity")
    incident = SecurityIncident(
        incident_type=incident_type.strip()[:100],
        severity=severity,
        description=(description or "").strip()[:2000] or None,
        reported_by=reported_by.id if reported_by else None,
        status="open",
    )
    db.add(incident)
    db.commit()
    db.refresh(incident)
    record_audit(
        db,
        action="incident.created",
        actor=reported_by,
        target_type="security_incident",
        target_id=incident.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={"incident_type": incident.incident_type, "severity": severity},
    )
    return incident


def list_incidents(
    db: Session,
    *,
    status: str | None = None,
    severity: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[SecurityIncident], int]:
    query = db.query(SecurityIncident)
    if status:
        query = query.filter(SecurityIncident.status == status)
    if severity:
        query = query.filter(SecurityIncident.severity == severity)
    total = query.count()
    items = (
        query.order_by(SecurityIncident.detected_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return items, total


def get_incident(db: Session, incident_id: str) -> SecurityIncident | None:
    return db.query(SecurityIncident).filter(SecurityIncident.id == incident_id).first()


def update_incident_status(
    db: Session,
    incident: SecurityIncident,
    admin: User,
    *,
    status: str,
    resolution_note: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> SecurityIncident:
    if status not in INCIDENT_STATUSES:
        raise ValueError("Invalid status")
    old_status = incident.status
    incident.status = status
    if status in {"resolved", "closed"}:
        incident.resolved_at = datetime.now(UTC)
        incident.resolved_by = admin.id
    if resolution_note:
        incident.audit_trail = (incident.audit_trail or "") + f"\n{resolution_note}"[:4000]
    db.commit()
    db.refresh(incident)
    record_audit(
        db,
        action="incident.status_changed",
        actor=admin,
        target_type="security_incident",
        target_id=incident.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={"old_status": old_status, "new_status": status},
    )
    return incident


def incident_to_dict(incident: SecurityIncident) -> dict:
    return {
        "id": incident.id,
        "incident_type": incident.incident_type,
        "severity": incident.severity,
        "description": incident.description,
        "detected_at": incident.detected_at.isoformat() if incident.detected_at else None,
        "reported_by": incident.reported_by,
        "status": incident.status,
        "resolved_at": incident.resolved_at.isoformat() if incident.resolved_at else None,
        "resolved_by": incident.resolved_by,
        "audit_trail": incident.audit_trail,
    }
