"""Clinical Note API endpoints for CareBridge AI API v1."""

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_csrf
from app.core.database import get_db
from app.models.clinical_note import ClinicalNote
from app.models.doctor_patient_assignment import DoctorPatientAssignment
from app.models.doctor_profile import DoctorProfile
from app.models.patient_profile import PatientProfile
from app.models.user import User

router = APIRouter(tags=["clinical_notes"])


@router.post("", status_code=201)
def create_clinical_note(
    payload: dict,
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    """POST /api/v1/clinical-notes - Create a clinical note (doctor only)."""
    if user.role != "doctor":
        raise HTTPException(status_code=403, detail="Forbidden")
    doctor_profile = (
        db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
    )
    if not doctor_profile or doctor_profile.verification_status != "verified":
        raise HTTPException(status_code=403, detail="Doctor not verified")

    patient_id = payload.get("patient_id")
    note_text = payload.get("note")

    if not patient_id:
        raise HTTPException(status_code=400, detail="patient_id is required")
    if not note_text:
        raise HTTPException(status_code=400, detail="note is required")

    patient = db.query(PatientProfile).filter(PatientProfile.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    # Verify assignment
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

    note = ClinicalNote(
        patient_id=patient_id,
        doctor_id=doctor_profile.id,
        note=note_text,
    )
    db.add(note)
    db.commit()
    db.refresh(note)

    from app.services.auth_service import record_audit

    record_audit(
        db,
        action="clinical_note.created",
        actor=user,
        target_type="clinical_note",
        target_id=note.id,
        metadata={"patient_id": patient_id},
    )

    return {
        "id": note.id,
        "patient_id": note.patient_id,
        "doctor_id": note.doctor_id,
        "note": note.note,
        "created_at": note.created_at,
        "updated_at": note.updated_at,
    }


@router.get("")
def list_clinical_notes(
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    patient_id: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    """GET /api/v1/clinical-notes - List clinical notes."""
    if user.role == "doctor":
        doctor_profile = (
            db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
        )
        if not doctor_profile or doctor_profile.verification_status != "verified":
            raise HTTPException(status_code=403, detail="Doctor not verified")
        if patient_id:
            # Verify assignment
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
                raise HTTPException(status_code=403, detail="Forbidden")
            query = db.query(ClinicalNote).filter(
                ClinicalNote.doctor_id == doctor_profile.id,
                ClinicalNote.patient_id == patient_id,
            )
        else:
            query = db.query(ClinicalNote).filter(
                ClinicalNote.doctor_id == doctor_profile.id,
            )
    elif user.role == "patient":
        profile = (
            db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
        )
        if not profile:
            raise HTTPException(status_code=404, detail="Patient profile not found")
        query = db.query(ClinicalNote).filter(ClinicalNote.patient_id == profile.id)
    elif user.role == "admin":
        if patient_id:
            query = db.query(ClinicalNote).filter(ClinicalNote.patient_id == patient_id)
        else:
            query = db.query(ClinicalNote)
    else:
        raise HTTPException(status_code=403, detail="Forbidden")

    total = query.count()
    notes = query.offset(offset).limit(limit).all()
    return {
        "items": [
            {
                "id": n.id,
                "patient_id": n.patient_id,
                "doctor_id": n.doctor_id,
                "note": n.note,
                "created_at": n.created_at,
                "updated_at": n.updated_at,
            }
            for n in notes
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/{note_id}")
def get_clinical_note(
    note_id: str = Path(max_length=36),
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    """GET /api/v1/clinical-notes/{note_id} - Get a clinical note."""
    note = db.query(ClinicalNote).filter(ClinicalNote.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Clinical note not found")

    if user.role == "doctor":
        doctor_profile = (
            db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
        )
        if not doctor_profile or doctor_profile.verification_status != "verified":
            raise HTTPException(status_code=403, detail="Doctor not verified")
        if note.doctor_id != doctor_profile.id:
            raise HTTPException(status_code=403, detail="Forbidden")
    elif user.role == "patient":
        profile = (
            db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
        )
        if not profile or note.patient_id != profile.id:
            raise HTTPException(status_code=403, detail="Forbidden")
    elif user.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")

    return {
        "id": note.id,
        "patient_id": note.patient_id,
        "doctor_id": note.doctor_id,
        "note": note.note,
        "created_at": note.created_at,
        "updated_at": note.updated_at,
    }
