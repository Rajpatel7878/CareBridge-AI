"""Assignment API endpoints for CareBridge AI API v1."""

from datetime import UTC

from fastapi import APIRouter, Depends, HTTPException, Path
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_csrf
from app.core.database import get_db
from app.models.doctor_patient_assignment import DoctorPatientAssignment
from app.models.doctor_profile import DoctorProfile
from app.models.patient_profile import PatientProfile
from app.models.user import User

router = APIRouter(tags=["assignments"])


@router.post("/", status_code=201)
def create_assignment(
    payload: dict,
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    """POST /api/v1/assignments - Create a new doctor-patient assignment (admin only)."""
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    patient_id = payload.get("patient_id")
    doctor_id = payload.get("doctor_id")
    if not patient_id:
        raise HTTPException(status_code=400, detail="patient_id required")
    if not doctor_id:
        raise HTTPException(status_code=400, detail="doctor_id required")

    patient = db.query(PatientProfile).filter(PatientProfile.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    doctor = db.query(DoctorProfile).filter(DoctorProfile.id == doctor_id).first()
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")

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

    from datetime import datetime

    assignment = DoctorPatientAssignment(
        patient_id=patient_id,
        doctor_id=doctor_id,
        assigned_by=user.id,
        status="active",
        assigned_at=datetime.now(UTC),
        effective_from=payload.get("effective_from"),
        effective_until=payload.get("effective_until"),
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
    return {
        "id": assignment.id,
        "patient_id": assignment.patient_id,
        "doctor_id": assignment.doctor_id,
        "assigned_by": assignment.assigned_by,
        "status": assignment.status,
        "assigned_at": assignment.assigned_at,
        "effective_from": assignment.effective_from,
        "effective_until": assignment.effective_until,
        "reason": assignment.reason,
    }


@router.get("/")
def list_assignments(
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    status: str | None = None,
    limit: int = 20,
    offset: int = 0,
):
    """GET /api/v1/assignments - List assignments."""
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    query = db.query(DoctorPatientAssignment)
    if status:
        query = query.filter(DoctorPatientAssignment.status == status)
    total = query.count()
    assignments = query.offset(offset).limit(min(limit, 100)).all()
    return {
        "items": [
            {
                "id": a.id,
                "patient_id": a.patient_id,
                "doctor_id": a.doctor_id,
                "assigned_by": a.assigned_by,
                "status": a.status,
                "assigned_at": a.assigned_at,
                "effective_from": a.effective_from,
                "effective_until": a.effective_until,
                "reason": a.reason,
            }
            for a in assignments
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/{assignment_id}")
def get_assignment(
    assignment_id: str = Path(max_length=36),
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    """GET /api/v1/assignments/{assignment_id} - Get assignment by ID."""
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    assignment = (
        db.query(DoctorPatientAssignment)
        .filter(DoctorPatientAssignment.id == assignment_id)
        .first()
    )
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    return {
        "id": assignment.id,
        "patient_id": assignment.patient_id,
        "doctor_id": assignment.doctor_id,
        "assigned_by": assignment.assigned_by,
        "status": assignment.status,
        "assigned_at": assignment.assigned_at,
        "effective_from": assignment.effective_from,
        "effective_until": assignment.effective_until,
        "reason": assignment.reason,
    }


@router.patch("/{assignment_id}")
def update_assignment(
    assignment_id: str = Path(max_length=36),
    payload: dict | None = None,
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    """PATCH /api/v1/assignments/{assignment_id} - Update assignment."""
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    assignment = (
        db.query(DoctorPatientAssignment)
        .filter(DoctorPatientAssignment.id == assignment_id)
        .first()
    )
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    if payload:
        if "status" in payload:
            assignment.status = payload["status"]
        if "reason" in payload:
            assignment.reason = payload["reason"]
        if "effective_until" in payload:
            assignment.effective_until = payload["effective_until"]
    db.commit()
    db.refresh(assignment)
    return {
        "id": assignment.id,
        "patient_id": assignment.patient_id,
        "doctor_id": assignment.doctor_id,
        "assigned_by": assignment.assigned_by,
        "status": assignment.status,
        "assigned_at": assignment.assigned_at,
        "effective_from": assignment.effective_from,
        "effective_until": assignment.effective_until,
        "reason": assignment.reason,
    }


@router.post("/{assignment_id}/terminate")
def terminate_assignment(
    assignment_id: str = Path(max_length=36),
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    """POST /api/v1/assignments/{assignment_id}/terminate - Terminate assignment."""
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    assignment = (
        db.query(DoctorPatientAssignment)
        .filter(DoctorPatientAssignment.id == assignment_id)
        .first()
    )
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    if assignment.status != "active":
        raise HTTPException(status_code=400, detail="Assignment is not active")
    assignment.status = "inactive"
    db.commit()
    db.refresh(assignment)
    from app.services.auth_service import record_audit

    record_audit(
        db,
        action="assignment.terminated",
        actor=user,
        target_type="assignment",
        target_id=assignment.id,
        metadata={
            "patient_id": assignment.patient_id,
            "doctor_id": assignment.doctor_id,
        },
    )
    return {
        "id": assignment.id,
        "status": assignment.status,
        "message": "Assignment terminated",
    }
