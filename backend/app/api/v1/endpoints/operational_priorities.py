"""Phase 13 operational priority API endpoints.

All routes require authentication. Global administrative queue operations are
admin-only. Doctors only see assessments for patients under active assignments.
Patients are rejected. Priority is operational, never clinical risk.
"""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles, verify_csrf
from app.core.database import get_db
from app.models.audit_event import AuditEvent
from app.models.doctor_patient_assignment import DoctorPatientAssignment
from app.models.doctor_profile import DoctorProfile
from app.models.operational_priority_assessment import OperationalPriorityAssessment
from app.models.patient_profile import PatientProfile
from app.models.user import User
from app.schemas.operational_priority import PriorityOverrideRequest, RecalculateRequest
from app.services import operational_priority_service as svc

router = APIRouter(tags=["operational-priorities"])


def _patient_name(db: Session, patient_id: str) -> str | None:
    profile = db.query(PatientProfile).filter(PatientProfile.id == patient_id).first()
    return profile.full_name if profile else None


def _queue_item(db: Session, assessment: OperationalPriorityAssessment) -> dict:
    data = svc.serialize_assessment(assessment)
    data["patient_name"] = _patient_name(db, assessment.patient_id)
    return data


def _parse_date(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date filter")


def _queue_response(
    db: Session,
    assessments: list[OperationalPriorityAssessment],
    limit: int,
    offset: int,
    patient_ids: list[str] | None = None,
) -> dict:
    total = len(assessments)
    page = assessments[offset : offset + limit]
    return {
        "items": [_queue_item(db, a) for a in page],
        "total": total,
        "limit": limit,
        "offset": offset,
        "summary": svc.priority_summary(db, patient_ids=patient_ids),
        "priority_levels": list(svc.PRIORITY_LEVELS),
        "not_clinical": True,
        "disclaimer": (
            "Operational priority reflects administrative workflow urgency only. "
            "It is not clinical decision support, a clinical risk score or medical advice."
        ),
    }


# ---------- Admin global queue ----------


@router.get("/admin/operational-priorities/summary")
def admin_priority_summary(
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    return svc.priority_summary(db)


@router.get("/admin/operational-priorities")
def admin_priority_queue(
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    priority_level: str | None = None,
    assessment_status: str | None = None,
    patient_id: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    if priority_level and priority_level not in svc.PRIORITY_LEVELS:
        raise HTTPException(status_code=400, detail="Invalid priority level filter")
    if assessment_status and assessment_status not in svc.ASSESSMENT_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid status filter")
    patient_ids = [patient_id] if patient_id else None
    rows = svc.current_queue(
        db,
        patient_ids=patient_ids,
        priority_level=priority_level,
        assessment_status=assessment_status,
        date_from=_parse_date(date_from),
        date_to=_parse_date(date_to),
    )
    return _queue_response(db, rows, limit, offset)


@router.post("/admin/operational-priorities/recalculate")
def admin_recalculate_priorities(
    payload: RecalculateRequest | None = None,
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    patient_id = payload.patient_id if payload else None
    if patient_id:
        patient = (
            db.query(PatientProfile).filter(PatientProfile.id == patient_id).first()
        )
        if patient is None:
            raise HTTPException(status_code=404, detail="Patient not found")
    return svc.recalculate_priorities(
        db, actor=user, trigger="manual_recalculation", patient_id=patient_id
    )


@router.get("/admin/operational-priorities/{assessment_id}")
def admin_priority_detail(
    assessment_id: str = Path(max_length=36),
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    assessment = (
        db.query(OperationalPriorityAssessment)
        .filter(OperationalPriorityAssessment.id == assessment_id)
        .first()
    )
    if assessment is None:
        raise HTTPException(status_code=404, detail="Assessment not found")
    return _queue_item(db, assessment)


@router.post("/admin/operational-priorities/{assessment_id}/override")
def admin_priority_override(
    assessment_id: str = Path(max_length=36),
    payload: PriorityOverrideRequest = None,  # validated below
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    if payload is None:
        raise HTTPException(status_code=422, detail="Request body required")
    try:
        assessment, previous = svc.override_priority(
            db,
            assessment_id,
            payload.new_priority_level,
            payload.reason,
            user,
        )
    except svc.OverrideError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    data = _queue_item(db, assessment)
    data["previous_assessment_id"] = previous.id
    data["previous_priority_level"] = previous.priority_level
    return data


@router.get("/admin/operational-priorities/{assessment_id}/history")
def admin_priority_history(
    assessment_id: str = Path(max_length=36),
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    assessment = (
        db.query(OperationalPriorityAssessment)
        .filter(OperationalPriorityAssessment.id == assessment_id)
        .first()
    )
    if assessment is None:
        raise HTTPException(status_code=404, detail="Assessment not found")
    rows = (
        db.query(OperationalPriorityAssessment)
        .filter(OperationalPriorityAssessment.patient_id == assessment.patient_id)
        .order_by(
            OperationalPriorityAssessment.assessed_at.desc(),
            OperationalPriorityAssessment.created_at.desc(),
            OperationalPriorityAssessment.id.desc(),
        )
        .all()
    )
    ids = [r.id for r in rows]
    total = len(rows)
    page = rows[offset : offset + limit]
    page_ids = [r.id for r in page]
    events = (
        db.query(AuditEvent)
        .filter(
            AuditEvent.target_type == "operational_priority",
            AuditEvent.target_id.in_(page_ids if page_ids else ["-"]),
        )
        .order_by(AuditEvent.created_at.desc())
        .all()
    )
    return {
        "assessment_id": assessment_id,
        "patient_id": assessment.patient_id,
        "items": [_queue_item(db, r) for r in page],
        "total_history": total,
        "history_ids": ids,
        "limit": limit,
        "offset": offset,
        "audit_events": [
            {
                "id": e.id,
                "actor_id": e.actor_id,
                "actor_role": e.actor_role,
                "action": e.action,
                "target_type": e.target_type,
                "target_id": e.target_id,
                "outcome": e.outcome,
                "metadata": e.metadata_json,
                "created_at": e.created_at,
            }
            for e in events
        ],
    }


# ---------- Doctor queue (assigned patients only) ----------


@router.get("/doctors/me/operational-priorities")
def doctor_priority_queue(
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    priority_level: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    if user.role != "doctor":
        raise HTTPException(status_code=403, detail="Forbidden")
    doctor_profile = (
        db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
    )
    if not doctor_profile or doctor_profile.verification_status != "verified":
        raise HTTPException(status_code=403, detail="Doctor not verified")
    if priority_level and priority_level not in svc.PRIORITY_LEVELS:
        raise HTTPException(status_code=400, detail="Invalid priority level filter")
    assignments = (
        db.query(DoctorPatientAssignment)
        .filter(
            DoctorPatientAssignment.doctor_id == doctor_profile.id,
            DoctorPatientAssignment.status == "active",
        )
        .all()
    )
    patient_ids = sorted({a.patient_id for a in assignments})
    rows = svc.current_queue(
        db,
        patient_ids=patient_ids,
        priority_level=priority_level,
        date_from=_parse_date(date_from),
        date_to=_parse_date(date_to),
    )
    return _queue_response(db, rows, limit, offset, patient_ids=patient_ids)


# ---------- Patient access explicitly forbidden ----------


@router.get("/patients/me/operational-priorities")
def patient_priority_queue(
    user: User = Depends(get_current_user),  # noqa: B008
):
    if user.role != "patient":
        raise HTTPException(status_code=403, detail="Forbidden")
    raise HTTPException(status_code=403, detail="Forbidden")
