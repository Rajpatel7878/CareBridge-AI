"""Report API endpoints for CareBridge AI API v1."""

from fastapi import APIRouter, Depends, File, HTTPException, Path, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_csrf
from app.core.config import settings
from app.core.database import get_db
from app.models.doctor_patient_assignment import DoctorPatientAssignment
from app.models.doctor_profile import DoctorProfile
from app.models.medical_report import MedicalReport
from app.models.patient_profile import PatientProfile
from app.models.user import User
from app.services.storage_service import (
    generate_storage_key,
    guess_mime_type,
    read_file,
    save_uploaded_file,
)

router = APIRouter(tags=["reports"])


@router.get("/patients/me/reports")
def patient_reports(
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    """GET /api/v1/patients/me/reports - List current patient's reports."""
    if user.role != "patient":
        raise HTTPException(status_code=403, detail="Forbidden")
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Patient profile not found")
    query = db.query(MedicalReport).filter(MedicalReport.patient_id == profile.id)
    total = query.count()
    reports = query.offset(offset).limit(limit).all()
    return {
        "items": [
            {
                "id": r.id,
                "patient_id": r.patient_id,
                "original_filename": r.original_filename,
                "mime_type": r.mime_type,
                "file_size": r.file_size,
                "upload_status": r.upload_status,
                "review_status": r.review_status,
                "document_type": r.document_type,
                "description": r.description,
                "uploaded_at": r.uploaded_at,
            }
            for r in reports
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.post("/reports/upload", status_code=201)
def upload_report(
    file: UploadFile = File(...),  # noqa: B008
    document_type: str | None = None,
    description: str | None = None,
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    """POST /api/v1/reports/upload - Upload a medical report (patient only)."""
    if user.role != "patient":
        raise HTTPException(status_code=403, detail="Forbidden")
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Patient profile not found")

    # Validate file
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    # Check file size
    content = file.file.read()
    max_size = settings.max_upload_size_mb * 1024 * 1024
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Empty file")
    if len(content) > max_size:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size: {settings.max_upload_size_mb}MB",
        )

    # Validate MIME type
    mime_type = file.content_type or guess_mime_type(file.filename)
    if mime_type not in settings.allowed_mime_types:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {mime_type}. Allowed: {', '.join(settings.allowed_mime_types)}",
        )

    # Validate file signature (magic bytes)
    if not _validate_file_signature(content, mime_type):
        raise HTTPException(status_code=400, detail="Invalid file content")

    # Generate storage key and save file
    storage_key = generate_storage_key()
    try:
        save_uploaded_file(storage_key, content)
    except OSError:
        raise HTTPException(status_code=500, detail="Failed to store file")

    # Create database record
    import hashlib

    file_hash = hashlib.sha256(content).hexdigest()

    report = MedicalReport(
        patient_id=profile.id,
        uploaded_by=user.id,
        original_filename=file.filename,
        storage_key=storage_key,
        mime_type=mime_type,
        file_size=len(content),
        file_hash=file_hash,
        document_type=document_type,
        description=description,
        upload_status="uploaded",
        review_status="pending",
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    # Phase 11 prerequisite: run text extraction safely. Failure is recorded
    # in the processing record and never turns into a fake success.
    try:
        from app.services.document_processing import process_report_extraction

        process_report_extraction(db, report, actor=user)
        db.refresh(report)
    except Exception:  # noqa: BLE001 - upload must still succeed
        import logging

        logging.getLogger(__name__).warning("Report extraction failed during upload")

    # Phase 13: targeted operational priority reassessment (failure-safe).
    from app.services.operational_priority_service import safe_reassess_patient

    safe_reassess_patient(db, profile.id, "report_uploaded", actor=user)

    return {
        "id": report.id,
        "patient_id": report.patient_id,
        "original_filename": report.original_filename,
        "mime_type": report.mime_type,
        "file_size": report.file_size,
        "upload_status": report.upload_status,
        "review_status": report.review_status,
        "document_type": report.document_type,
        "description": report.description,
        "uploaded_at": report.uploaded_at,
    }


@router.get("/reports/{report_id}/download")
def download_report(
    report_id: str = Path(max_length=36),
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    """GET /api/v1/reports/{report_id}/download - Download report file."""
    report = db.query(MedicalReport).filter(MedicalReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    # Authorization
    if user.role == "patient":
        profile = (
            db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
        )
        if not profile or report.patient_id != profile.id:
            raise HTTPException(status_code=403, detail="Forbidden")
    elif user.role == "doctor":
        doctor_profile = (
            db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
        )
        if not doctor_profile or doctor_profile.verification_status != "verified":
            raise HTTPException(status_code=403, detail="Doctor not verified")
        assignment = (
            db.query(DoctorPatientAssignment)
            .filter(
                DoctorPatientAssignment.doctor_id == doctor_profile.id,
                DoctorPatientAssignment.patient_id == report.patient_id,
                DoctorPatientAssignment.status == "active",
            )
            .first()
        )
        if not assignment:
            raise HTTPException(status_code=403, detail="Forbidden")
    elif user.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")

    # Read file from storage
    content = read_file(report.storage_key)
    if content is None:
        raise HTTPException(status_code=404, detail="File not found")

    # Return file with safe content disposition
    import urllib.parse

    safe_filename = urllib.parse.quote(report.original_filename)
    return Response(
        content=content,
        media_type=report.mime_type,
        headers={
            "Content-Disposition": f'attachment; filename="{safe_filename}"',
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get("/reports/{report_id}")
def report_detail(
    report_id: str = Path(max_length=36),
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    """GET /api/v1/reports/{report_id} - Get report metadata by ID."""
    report = db.query(MedicalReport).filter(MedicalReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    if user.role == "patient":
        profile = (
            db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
        )
        if not profile or report.patient_id != profile.id:
            raise HTTPException(status_code=403, detail="Forbidden")
    elif user.role == "doctor":
        doctor_profile = (
            db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
        )
        if not doctor_profile or doctor_profile.verification_status != "verified":
            raise HTTPException(status_code=403, detail="Doctor not verified")
        assignment = (
            db.query(DoctorPatientAssignment)
            .filter(
                DoctorPatientAssignment.doctor_id == doctor_profile.id,
                DoctorPatientAssignment.patient_id == report.patient_id,
                DoctorPatientAssignment.status == "active",
            )
            .first()
        )
        if not assignment:
            raise HTTPException(
                status_code=403, detail="Forbidden: patient not assigned to this doctor"
            )
    elif user.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")

    return {
        "id": report.id,
        "patient_id": report.patient_id,
        "original_filename": report.original_filename,
        "mime_type": report.mime_type,
        "file_size": report.file_size,
        "upload_status": report.upload_status,
        "review_status": report.review_status,
        "document_type": report.document_type,
        "description": report.description,
        "uploaded_at": report.uploaded_at,
        "updated_at": report.updated_at,
    }


@router.get("/doctors/me/reports")
def doctor_reports(
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    """GET /api/v1/doctors/me/reports - List reports for patients assigned to current doctor."""
    if user.role != "doctor":
        raise HTTPException(status_code=403, detail="Forbidden")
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
    if not patient_ids:
        return {"items": [], "total": 0, "limit": limit, "offset": offset}
    query = db.query(MedicalReport).filter(MedicalReport.patient_id.in_(patient_ids))
    total = query.count()
    reports = query.offset(offset).limit(limit).all()
    return {
        "items": [
            {
                "id": r.id,
                "patient_id": r.patient_id,
                "original_filename": r.original_filename,
                "mime_type": r.mime_type,
                "file_size": r.file_size,
                "upload_status": r.upload_status,
                "review_status": r.review_status,
                "uploaded_at": r.uploaded_at,
            }
            for r in reports
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


def _validate_file_signature(content: bytes, mime_type: str) -> bool:
    """Validate file content signature (magic bytes)."""
    if len(content) < 4:
        return False

    # PDF
    if mime_type == "application/pdf":
        return content[:4] == b"%PDF"
    # JPEG
    if mime_type in ("image/jpeg", "image/jpg"):
        return content[:2] == b"\xff\xd8"
    # PNG
    if mime_type == "image/png":
        return content[:8] == b"\x89PNG\r\n\x1a\n"

    return True
