"""Phase 12 AI report-understanding endpoints (backend-only provider access)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_csrf
from app.core import config as cfg
from app.core.database import get_db
from app.core.rate_limiter import RateLimitUnavailableError, get_rate_limiter
from app.models.doctor_patient_assignment import DoctorPatientAssignment
from app.models.doctor_profile import DoctorProfile
from app.models.medical_report import MedicalReport
from app.models.patient_profile import PatientProfile
from app.models.user import User
from app.services.ai import consent_service, prompts
from app.services.ai.exceptions import AIError
from app.services.ai.repository import (
    analysis_to_dict,
    latest_analysis,
    list_analysis_history,
)
from app.services.ai.service import run_ai_analysis
from app.services.auth_service import record_audit
from app.services.document_processing import process_report_extraction

router = APIRouter(tags=["ai"])


def _get_report_for_read(db: Session, user: User, report_id: str) -> MedicalReport:
    """Authorize report access for AI/extraction reads.

    Patient: own report only. Doctor: verified and actively assigned.
    Admin: no AI/extraction content access (least privilege).
    """
    report = db.query(MedicalReport).filter(MedicalReport.id == report_id).first()
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    if user.role == "patient":
        profile = (
            db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
        )
        if profile is None or report.patient_id != profile.id:
            raise HTTPException(status_code=403, detail="Forbidden")
        return report
    if user.role == "doctor":
        doctor_profile = (
            db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
        )
        if doctor_profile is None or doctor_profile.verification_status != "verified":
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
        if assignment is None:
            raise HTTPException(status_code=403, detail="Forbidden")
        return report
    raise HTTPException(status_code=403, detail="Forbidden")


def _require_patient_owner(db: Session, user: User, report_id: str) -> MedicalReport:
    if user.role != "patient":
        raise HTTPException(status_code=403, detail="Forbidden")
    report = db.query(MedicalReport).filter(MedicalReport.id == report_id).first()
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
    if profile is None or report.patient_id != profile.id:
        raise HTTPException(status_code=403, detail="Forbidden")
    return report


def _ai_error_response(exc: AIError) -> HTTPException:
    return HTTPException(
        status_code=exc.http_status,
        detail={"code": exc.code, "message": exc.user_message},
    )


def _processing_to_dict(report: MedicalReport, include_text: bool = False) -> dict:
    record = report.processing_record
    extraction = report.extraction
    data = {
        "report_id": report.id,
        "processing_status": record.ocr_status if record else "pending",
        "ocr_status": record.ocr_status if record else "pending",
        "ai_status": record.ai_status if record else "pending",
        "extraction_method": record.extraction_method if record else None,
        "error_code": record.error_code if record else None,
        "failure_reason": record.failure_reason if record else None,
        "processing_started_at": record.processing_started_at if record else None,
        "processing_completed_at": record.processing_completed_at if record else None,
        "has_extraction": extraction is not None and bool(extraction.extracted_text),
        "page_count": extraction.page_count if extraction else None,
        "extracted_text_label": prompts.EXTRACTED_LABEL,
    }
    if include_text:
        data["extracted_text"] = extraction.extracted_text if extraction else None
        data["extraction_method"] = (
            extraction.extraction_method if extraction else data["extraction_method"]
        )
    return data


@router.post("/reports/{report_id}/processing/extract")
def extract_report(
    report_id: str = Path(max_length=36),
    request: Request = None,
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    """POST /api/v1/reports/{id}/processing/extract - Extract text (patient owner)."""
    report = _require_patient_owner(db, user, report_id)
    record = process_report_extraction(db, report, actor=user)
    record_audit(
        db,
        action="report.extraction_requested",
        actor=user,
        target_type="report",
        target_id=report.id,
        ip_address=request.client.host if request and request.client else None,
        metadata={"ocr_status": record.ocr_status},
    )
    db.refresh(report)
    return _processing_to_dict(report, include_text=True)


@router.get("/reports/{report_id}/processing")
def get_report_processing(
    report_id: str = Path(max_length=36),
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    """GET /api/v1/reports/{id}/processing - Extraction status and extracted text."""
    report = _get_report_for_read(db, user, report_id)
    return _processing_to_dict(report, include_text=True)


@router.get("/reports/{report_id}/ai/consent")
def get_ai_consent(
    report_id: str = Path(max_length=36),
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    """GET /api/v1/reports/{id}/ai/consent - AI consent status."""
    report = _get_report_for_read(db, user, report_id)
    state = consent_service.get_ai_consent_state(db, report)
    return {
        **state,
        "grantable": user.role == "patient"
        and report.patient_id == _patient_id(db, user),
    }


def _patient_id(db: Session, user: User) -> str | None:
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
    return profile.id if profile else None


@router.post("/reports/{report_id}/ai/consent", status_code=201)
def grant_ai_consent(
    report_id: str = Path(max_length=36),
    payload: dict | None = None,
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    """POST /api/v1/reports/{id}/ai/consent - Grant explicit AI consent (patient)."""
    report = _require_patient_owner(db, user, report_id)
    if not payload or payload.get("agree") is not True:
        raise HTTPException(
            status_code=400,
            detail="Explicit agreement (agree: true) is required.",
        )
    try:
        consent, created = consent_service.grant_ai_consent(db, report, user)
    except AIError as exc:
        raise _ai_error_response(exc) from exc
    return {
        "created": created,
        "consent": {
            "id": consent.id,
            "consent_type": consent.consent_type,
            "purpose": consent.purpose,
            "status": consent.status,
            "granted_at": consent.granted_at,
            "policy_version": consent.policy_version,
        },
        **consent_service.get_ai_consent_state(db, report),
    }


@router.post("/reports/{report_id}/ai/consent/withdraw")
def withdraw_ai_consent(
    report_id: str = Path(max_length=36),
    payload: dict | None = None,
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    """POST /api/v1/reports/{id}/ai/consent/withdraw - Withdraw AI consent."""
    report = _require_patient_owner(db, user, report_id)
    reason = payload.get("reason") if payload else None
    try:
        consent_service.withdraw_ai_consent(db, report, user, reason=reason)
    except AIError as exc:
        raise _ai_error_response(exc) from exc
    return consent_service.get_ai_consent_state(db, report)


@router.post("/reports/{report_id}/ai/analyze")
def analyze_report(
    report_id: str = Path(max_length=36),
    payload: dict | None = None,
    request: Request = None,
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    """POST /api/v1/reports/{id}/ai/analyze - Request AI explanation (patient)."""
    report = _require_patient_owner(db, user, report_id)
    settings = cfg.settings
    try:
        allowed = get_rate_limiter().check(
            f"ai_analyze:{user.id}",
            settings.ai_rate_limit_requests,
            settings.ai_rate_limit_window_seconds,
        )
    except RateLimitUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "rate_limit_unavailable",
                "message": "Service unavailable.",
            },
        ) from exc
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail={
                "code": "rate_limited",
                "message": "Too many AI requests. Please wait and try again.",
            },
        )
    force = bool(payload.get("force")) if payload else False
    try:
        record, reused = run_ai_analysis(
            db,
            report,
            user,
            force=force,
            ip_address=request.client.host if request and request.client else None,
            user_agent=request.headers.get("user-agent") if request else None,
        )
    except AIError as exc:
        raise _ai_error_response(exc) from exc
    data = analysis_to_dict(record)
    data["reused"] = reused
    return data


@router.get("/reports/{report_id}/ai/analysis")
def get_latest_ai_analysis(
    report_id: str = Path(max_length=36),
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    """GET /api/v1/reports/{id}/ai/analysis - Latest AI analysis."""
    _get_report_for_read(db, user, report_id)
    record = latest_analysis(db, report_id)
    if record is None:
        raise HTTPException(status_code=404, detail="No AI analysis found")
    return analysis_to_dict(record)


@router.get("/reports/{report_id}/ai/analysis/history")
def get_ai_analysis_history(
    report_id: str = Path(max_length=36),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    """GET /api/v1/reports/{id}/ai/analysis/history - Analysis history."""
    _get_report_for_read(db, user, report_id)
    items, total = list_analysis_history(db, report_id, limit=limit, offset=offset)
    return {
        "items": [analysis_to_dict(item) for item in items],
        "total": total,
        "limit": limit,
        "offset": offset,
    }
