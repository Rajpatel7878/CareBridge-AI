"""Persistence helpers for AI analysis history."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.ai_analysis_record import AIAnalysisRecord


def latest_analysis(db: Session, report_id: str) -> AIAnalysisRecord | None:
    return (
        db.query(AIAnalysisRecord)
        .filter(AIAnalysisRecord.report_id == report_id)
        .order_by(AIAnalysisRecord.created_at.desc())
        .first()
    )


def latest_completed_analysis(db: Session, report_id: str) -> AIAnalysisRecord | None:
    return (
        db.query(AIAnalysisRecord)
        .filter(
            AIAnalysisRecord.report_id == report_id,
            AIAnalysisRecord.analysis_status == "COMPLETED",
        )
        .order_by(AIAnalysisRecord.created_at.desc())
        .first()
    )


def list_analysis_history(
    db: Session, report_id: str, limit: int = 20, offset: int = 0
) -> tuple[list[AIAnalysisRecord], int]:
    query = db.query(AIAnalysisRecord).filter(AIAnalysisRecord.report_id == report_id)
    total = query.count()
    items = (
        query.order_by(AIAnalysisRecord.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return items, total


def analysis_to_dict(record: AIAnalysisRecord) -> dict:
    """Serialize an analysis record with explicit source/separation labels."""
    from app.services.ai import prompts

    result = record.structured_result
    return {
        "id": record.id,
        "report_id": record.report_id,
        "patient_id": record.patient_id,
        "requested_by": record.requested_by,
        "provider": record.model_provider,
        "model": record.model_name,
        "analysis_mode": record.analysis_mode,
        "simulated": record.analysis_mode == "simulated",
        "status": record.analysis_status,
        "structured_result": result,
        "input_hash": record.input_hash,
        "error_category": record.error_category,
        "duration_ms": record.duration_ms,
        "prompt_version": record.prompt_version,
        "schema_version": record.schema_version,
        "consent_record_id": record.consent_record_id,
        "processing_record_id": record.processing_record_id,
        "created_at": record.created_at,
        "completed_at": record.completed_at,
        "ai_label": prompts.AI_LABEL,
        "ai_disclaimer": prompts.AI_FULL_DISCLAIMER,
        "extracted_text_label": prompts.EXTRACTED_LABEL,
        "simulated_label": prompts.SIMULATED_LABEL
        if record.analysis_mode == "simulated"
        else None,
    }
