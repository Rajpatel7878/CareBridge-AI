"""Consent API endpoints for CareBridge AI API v1."""

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_csrf
from app.core.database import get_db
from app.models.consent_record import ConsentRecord
from app.models.doctor_patient_assignment import DoctorPatientAssignment
from app.models.doctor_profile import DoctorProfile
from app.models.medical_report import MedicalReport
from app.models.patient_profile import PatientProfile
from app.models.user import User

router = APIRouter(tags=["consents"])


@router.post("/consents", status_code=201)
def create_consent(
    payload: dict,
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    """POST /api/v1/consents - Create a consent record (patient only)."""
    if user.role != "patient":
        raise HTTPException(status_code=403, detail="Forbidden")
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Patient profile not found")

    consent_type = payload.get("consent_type")
    purpose = payload.get("purpose")
    report_id = payload.get("report_id")
    policy_version = payload.get("policy_version")

    if not consent_type:
        raise HTTPException(status_code=400, detail="consent_type is required")
    if not purpose:
        raise HTTPException(status_code=400, detail="purpose is required")

    # Validate report ownership if report_id provided
    if report_id:
        report = db.query(MedicalReport).filter(MedicalReport.id == report_id).first()
        if not report:
            raise HTTPException(status_code=404, detail="Report not found")
        if report.patient_id != profile.id:
            raise HTTPException(status_code=403, detail="Forbidden")

    import datetime

    consent = ConsentRecord(
        patient_id=profile.id,
        report_id=report_id,
        consent_type=consent_type,
        purpose=purpose,
        status="granted",
        granted_at=datetime.datetime.now(datetime.UTC),
        recorded_by=user.id,
        policy_version=policy_version,
    )
    db.add(consent)
    db.commit()
    db.refresh(consent)

    from app.services.auth_service import record_audit

    record_audit(
        db,
        action="consent.granted",
        actor=user,
        target_type="consent",
        target_id=consent.id,
        metadata={"consent_type": consent_type, "report_id": report_id},
    )

    return {
        "id": consent.id,
        "patient_id": consent.patient_id,
        "report_id": consent.report_id,
        "consent_type": consent.consent_type,
        "purpose": consent.purpose,
        "status": consent.status,
        "granted_at": consent.granted_at,
        "withdrawn_at": consent.withdrawn_at,
        "withdrawal_reason": consent.withdrawal_reason,
        "policy_version": consent.policy_version,
        "created_at": consent.created_at,
    }


@router.post("/consents/{consent_id}/withdraw")
def withdraw_consent(
    consent_id: str,
    payload: dict | None = None,
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    """POST /api/v1/consents/{consent_id}/withdraw - Withdraw a consent."""
    if user.role != "patient":
        raise HTTPException(status_code=403, detail="Forbidden")
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Patient profile not found")

    consent = db.query(ConsentRecord).filter(ConsentRecord.id == consent_id).first()
    if not consent:
        raise HTTPException(status_code=404, detail="Consent not found")
    if consent.patient_id != profile.id:
        raise HTTPException(status_code=403, detail="Forbidden")
    if consent.status == "withdrawn":
        raise HTTPException(status_code=409, detail="Consent already withdrawn")

    reason = payload.get("reason") if payload else None

    import datetime

    consent.status = "withdrawn"
    consent.withdrawn_at = datetime.datetime.now(datetime.UTC)
    consent.withdrawal_reason = reason
    db.commit()
    db.refresh(consent)

    from app.services.auth_service import record_audit

    record_audit(
        db,
        action="consent.withdrawn",
        actor=user,
        target_type="consent",
        target_id=consent.id,
        metadata={"reason": reason},
    )

    return {
        "id": consent.id,
        "patient_id": consent.patient_id,
        "report_id": consent.report_id,
        "consent_type": consent.consent_type,
        "purpose": consent.purpose,
        "status": consent.status,
        "granted_at": consent.granted_at,
        "withdrawn_at": consent.withdrawn_at,
        "withdrawal_reason": consent.withdrawal_reason,
        "policy_version": consent.policy_version,
        "created_at": consent.created_at,
    }


@router.get("/patients/me/consents")
def patient_consents(
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    """GET /api/v1/patients/me/consents - List current patient's consent records."""
    if user.role != "patient":
        raise HTTPException(status_code=403, detail="Forbidden")
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Patient profile not found")
    query = db.query(ConsentRecord).filter(ConsentRecord.patient_id == profile.id)
    total = query.count()
    consents = query.offset(offset).limit(limit).all()
    return {
        "items": [
            {
                "id": c.id,
                "patient_id": c.patient_id,
                "report_id": c.report_id,
                "consent_type": c.consent_type,
                "purpose": c.purpose,
                "status": c.status,
                "granted_at": c.granted_at,
                "withdrawn_at": c.withdrawn_at,
                "withdrawal_reason": c.withdrawal_reason,
                "policy_version": c.policy_version,
                "created_at": c.created_at,
            }
            for c in consents
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/reports/{report_id}/consents")
def report_consents(
    report_id: str = Path(max_length=36),
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    """GET /api/v1/reports/{report_id}/consents - List consent records for a report."""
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
            raise HTTPException(status_code=403, detail="Forbidden")
    elif user.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")

    query = db.query(ConsentRecord).filter(ConsentRecord.report_id == report_id)
    total = query.count()
    consents = query.offset(offset).limit(limit).all()
    return {
        "items": [
            {
                "id": c.id,
                "patient_id": c.patient_id,
                "report_id": c.report_id,
                "consent_type": c.consent_type,
                "purpose": c.purpose,
                "status": c.status,
                "granted_at": c.granted_at,
                "withdrawn_at": c.withdrawn_at,
                "withdrawal_reason": c.withdrawal_reason,
                "policy_version": c.policy_version,
                "created_at": c.created_at,
            }
            for c in consents
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
    }
