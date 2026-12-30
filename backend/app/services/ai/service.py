"""AI analysis orchestration: consent, extraction checks, validation, audit."""

from __future__ import annotations

import hashlib
import logging
import time
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core import config as cfg
from app.models.ai_analysis_record import AIAnalysisRecord
from app.models.medical_report import MedicalReport
from app.models.patient_profile import PatientProfile
from app.models.user import User
from app.services.ai import prompts
from app.services.ai.consent_service import assert_ai_consent
from app.services.ai.exceptions import (
    AIError,
    AIExtractionUnavailable,
    AIPermissionError,
)
from app.services.ai.provider import AIProvider, get_provider
from app.services.ai.repository import latest_completed_analysis
from app.services.ai.schemas import validate_ai_output
from app.services.auth_service import record_audit

logger = logging.getLogger(__name__)

# Validated state transitions for AI analysis records.
VALID_TRANSITIONS: dict[str, set[str]] = {
    "PENDING_CONSENT": {"QUEUED", "CANCELLED"},
    "QUEUED": {"PROCESSING", "FAILED", "CANCELLED"},
    "PROCESSING": {"COMPLETED", "FAILED", "CANCELLED"},
    "COMPLETED": set(),
    "FAILED": set(),
    "CANCELLED": set(),
}

USABLE_EXTRACTION_STATUSES = {"text_extracted", "ocr_extracted"}


def _set_status(record: AIAnalysisRecord, new_status: str) -> None:
    allowed = VALID_TRANSITIONS.get(record.analysis_status, set())
    if new_status not in allowed:
        raise AIError(
            f"Invalid analysis status transition: {record.analysis_status} -> {new_status}",
            code="invalid_transition",
        )
    record.analysis_status = new_status


def _usable_extraction(processing_record, extraction) -> bool:
    return (
        processing_record is not None
        and extraction is not None
        and processing_record.ocr_status in USABLE_EXTRACTION_STATUSES
        and bool(extraction.extracted_text and extraction.extracted_text.strip())
    )


def run_ai_analysis(
    db: Session,
    report: MedicalReport,
    user: User,
    *,
    provider: AIProvider | None = None,
    force: bool = False,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[AIAnalysisRecord, bool]:
    """Run one controlled analysis.

    Returns (record, reused). Configuration errors raise AIError before a record
    is created. Provider and validation failures are stored as FAILED records.
    """
    if user.role != "patient":
        raise AIPermissionError(
            "Only the patient may request AI analysis of their own report.",
            code="forbidden",
        )
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
    if profile is None or report.patient_id != profile.id:
        raise AIPermissionError()

    processing_record = report.processing_record
    extraction = report.extraction
    if not _usable_extraction(processing_record, extraction):
        raise AIExtractionUnavailable(
            detail=(
                "Text extraction has not completed successfully for this report. "
                "AI analysis cannot proceed."
            )
        )
    assert_ai_consent(db, report)

    settings = cfg.settings
    input_text = (extraction.extracted_text or "")[: settings.ai_max_input_chars]
    input_hash = hashlib.sha256(input_text.encode("utf-8")).hexdigest()

    # Resolve provider before creating a record so config failures stay clean.
    active_provider = provider or get_provider()

    if not force:
        previous = latest_completed_analysis(db, report.id)
        if (
            previous is not None
            and previous.input_hash == input_hash
            and previous.prompt_version == prompts.PROMPT_VERSION
            and previous.schema_version == prompts.SCHEMA_VERSION
            and previous.analysis_mode == active_provider.mode
        ):
            return previous, True

    consent = assert_ai_consent(db, report)
    record = AIAnalysisRecord(
        report_id=report.id,
        patient_id=report.patient_id,
        requested_by=user.id,
        processing_record_id=processing_record.id,
        consent_record_id=consent.id,
        model_provider=active_provider.provider_name,
        model_name=active_provider.model_name,
        analysis_mode=active_provider.mode,
        analysis_status="PENDING_CONSENT",
        input_hash=input_hash,
        prompt_version=prompts.PROMPT_VERSION,
        schema_version=prompts.SCHEMA_VERSION,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    _set_status(record, "QUEUED")
    db.commit()

    _set_status(record, "PROCESSING")
    processing_record.ai_status = "processing"
    db.commit()

    started = time.perf_counter()
    try:
        raw_output = active_provider.analyze(
            extracted_text=input_text, page_count=extraction.page_count
        )
        validated = validate_ai_output(
            raw_output,
            source_text=input_text,
            page_count=extraction.page_count,
            max_output_chars=settings.ai_max_output_chars,
        )
        result = validated.model_dump()
        result["ai_label"] = prompts.AI_LABEL
        result["safety_notice"] = prompts.SAFETY_NOTICE
        result["simulated"] = active_provider.mode == "simulated"
        if active_provider.mode == "simulated":
            result["simulated_label"] = prompts.SIMULATED_LABEL
        result["source_label"] = prompts.EXTRACTED_LABEL

        _set_status(record, "COMPLETED")
        record.structured_result = result
        record.error_category = None
        record.completed_at = datetime.now(UTC)
        record.duration_ms = int((time.perf_counter() - started) * 1000)
        processing_record.ai_status = "completed"
        db.commit()
        db.refresh(record)
        record_audit(
            db,
            action="ai.analysis.completed",
            actor=user,
            target_type="ai_analysis",
            target_id=record.id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={
                "report_id": report.id,
                "provider": active_provider.provider_name,
                "model": active_provider.model_name,
                "analysis_mode": active_provider.mode,
                "duration_ms": record.duration_ms,
                "prompt_version": prompts.PROMPT_VERSION,
                "schema_version": prompts.SCHEMA_VERSION,
            },
        )
        return record, False
    except AIError as exc:
        return _fail_analysis(
            db,
            record,
            processing_record,
            user,
            exc.code,
            started,
            ip_address,
            user_agent,
        )
    except Exception:
        logger.exception("Unexpected AI analysis failure")
        return _fail_analysis(
            db,
            record,
            processing_record,
            user,
            "internal_error",
            started,
            ip_address,
            user_agent,
        )


def _fail_analysis(
    db: Session,
    record: AIAnalysisRecord,
    processing_record,
    user: User,
    error_category: str,
    started: float,
    ip_address: str | None,
    user_agent: str | None,
) -> tuple[AIAnalysisRecord, bool]:
    _set_status(record, "FAILED")
    record.structured_result = None
    record.error_category = error_category[:50]
    record.completed_at = datetime.now(UTC)
    record.duration_ms = int((time.perf_counter() - started) * 1000)
    processing_record.ai_status = "failed"
    db.commit()
    db.refresh(record)
    record_audit(
        db,
        action="ai.analysis.failed",
        actor=user,
        target_type="ai_analysis",
        target_id=record.id,
        outcome="failure",
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={
            "report_id": record.report_id,
            "error_category": error_category,
            "provider": record.model_provider,
            "analysis_mode": record.analysis_mode,
        },
    )
    return record, False
