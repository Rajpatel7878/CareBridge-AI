"""Review API endpoints for CareBridge AI API v1."""

from datetime import UTC

from fastapi import APIRouter, Depends, HTTPException, Path
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_csrf
from app.core.database import get_db
from app.models.doctor_patient_assignment import DoctorPatientAssignment
from app.models.doctor_profile import DoctorProfile
from app.models.doctor_review import DoctorReview
from app.models.medical_report import MedicalReport
from app.models.user import User

router = APIRouter(tags=["reviews"])


@router.get("/reports/{report_id}/reviews")
def list_reviews(
    report_id: str = Path(max_length=36),
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    """GET /api/v1/reports/{report_id}/reviews - List reviews for a report."""
    report = db.query(MedicalReport).filter(MedicalReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    if user.role == "patient":
        from app.models.patient_profile import PatientProfile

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

    reviews = db.query(DoctorReview).filter(DoctorReview.report_id == report_id).all()
    return [
        {
            "id": r.id,
            "report_id": r.report_id,
            "doctor_id": r.doctor_id,
            "review_status": r.review_status,
            "clinical_notes": r.clinical_notes,
            "reviewed_at": r.reviewed_at,
            "created_at": r.created_at,
        }
        for r in reviews
    ]


@router.post("/reports/{report_id}/reviews", status_code=201)
def create_review(
    report_id: str = Path(max_length=36),
    payload: dict | None = None,
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    """POST /api/v1/reports/{report_id}/reviews - Create a review (doctor only)."""
    if user.role != "doctor":
        raise HTTPException(status_code=403, detail="Forbidden")
    report = db.query(MedicalReport).filter(MedicalReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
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

    clinical_notes = payload.get("clinical_notes") if payload else None
    review_status = payload.get("review_status", "reviewed") if payload else "reviewed"

    from datetime import datetime

    review = DoctorReview(
        report_id=report_id,
        doctor_id=doctor_profile.id,
        review_status=review_status,
        clinical_notes=clinical_notes,
        reviewed_at=datetime.now(UTC),
    )
    db.add(review)
    if review_status == "reviewed":
        report.review_status = "reviewed"
    db.commit()
    db.refresh(review)

    from app.services.auth_service import record_audit

    record_audit(
        db,
        action="review.created",
        actor=user,
        target_type="review",
        target_id=review.id,
        metadata={"report_id": report_id},
    )

    from app.services.operational_priority_service import safe_reassess_patient

    safe_reassess_patient(db, report.patient_id, "report_reviewed", actor=user)

    return {
        "id": review.id,
        "report_id": review.report_id,
        "doctor_id": review.doctor_id,
        "review_status": review.review_status,
        "clinical_notes": review.clinical_notes,
        "reviewed_at": review.reviewed_at,
        "created_at": review.created_at,
    }
