"""Data retention workflow.

Destructive retention is disabled by default and requires explicit
configuration (RETENTION_DRY_RUN=false and RETENTION_DELETION_APPROVED=true).
Dry-run mode is the default.  Audit events and consent history are never
deleted by this service, and active RetentionHold rows protect records.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.core import config as cfg
from app.models.ai_analysis_record import AIAnalysisRecord
from app.models.consent_record import ConsentRecord
from app.models.doctor_review import DoctorReview
from app.models.document_processing_record import DocumentProcessingRecord
from app.models.follow_up import FollowUp
from app.models.medical_report import MedicalReport
from app.models.report_extraction import ReportExtraction
from app.models.retention_hold import RetentionHold
from app.models.user import User
from app.services import storage_service
from app.services.auth_service import record_audit

logger = logging.getLogger(__name__)


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _cutoff(days: int, now: datetime) -> datetime:
    return now - timedelta(days=days)


def _held_report_ids(db: Session) -> tuple[set[str], set[str]]:
    holds = db.query(RetentionHold).filter(RetentionHold.active.is_(True)).all()
    held_reports = {h.report_id for h in holds if h.report_id}
    held_patients = {h.patient_id for h in holds if h.patient_id}
    return held_reports, held_patients


def collect_candidates(db: Session, *, now: datetime | None = None) -> dict:
    """Identify expired records.  Never modifies data."""
    settings = cfg.settings
    now = _as_utc(now or datetime.now(UTC))

    clinical_cutoff = _cutoff(settings.retention_clinical_days, now)
    reports = (
        db.query(MedicalReport)
        .filter(MedicalReport.uploaded_at < clinical_cutoff)
        .all()
    )

    held_reports, held_patients = _held_report_ids(db)
    eligible_report_ids: list[str] = []
    protected_report_ids: list[str] = []
    candidate_patients = {r.patient_id for r in reports}
    for r in reports:
        if r.id in held_reports or r.patient_id in held_patients:
            protected_report_ids.append(r.id)
        else:
            eligible_report_ids.append(r.id)

    ai_ids: list[str] = []
    ai_protected: list[str] = []
    if settings.retention_ai_analysis_days > 0:
        ai_cutoff = _cutoff(settings.retention_ai_analysis_days, now)
        analyses = (
            db.query(
                AIAnalysisRecord.id,
                AIAnalysisRecord.report_id,
                MedicalReport.patient_id,
            )
            .join(MedicalReport, MedicalReport.id == AIAnalysisRecord.report_id)
            .filter(AIAnalysisRecord.created_at < ai_cutoff)
            .all()
        )
        for ai_id, report_id, patient_id in analyses:
            if report_id in held_reports or patient_id in held_patients:
                ai_protected.append(ai_id)
            else:
                ai_ids.append(ai_id)

    return {
        "now": now.isoformat(),
        "clinical_cutoff": clinical_cutoff.isoformat(),
        "eligible_report_ids": sorted(eligible_report_ids),
        "protected_report_ids": sorted(protected_report_ids),
        "eligible_ai_analysis_ids": sorted(ai_ids),
        "protected_ai_analysis_ids": sorted(ai_protected),
        "candidate_patient_count": len(candidate_patients),
        "holds_active": len(held_reports) + len(held_patients),
    }


def run_retention(
    db: Session,
    *,
    dry_run: bool | None = None,
    now: datetime | None = None,
    actor: User | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> dict:
    """Run one retention pass.

    Returns a summary dictionary.  When approval is missing, nothing is
    deleted and ``status`` is ``blocked_unapproved``.
    """
    settings = cfg.settings
    effective_dry_run = settings.retention_dry_run if dry_run is None else dry_run
    candidates = collect_candidates(db, now=now)

    summary: dict = {
        "status": "dry_run" if effective_dry_run else "applied",
        "dry_run": effective_dry_run,
        "approved": settings.retention_deletion_approved,
        "candidate_reports": len(candidates["eligible_report_ids"]),
        "protected_reports": len(candidates["protected_report_ids"]),
        "candidate_ai_analyses": len(candidates["eligible_ai_analysis_ids"]),
        "protected_ai_analyses": len(candidates["protected_ai_analysis_ids"]),
        "deleted_reports": 0,
        "deleted_ai_analyses": 0,
        "failed_reports": [],
        "failed_ai_analyses": [],
        "storage_files_deleted": 0,
    }

    if effective_dry_run:
        return summary

    if not settings.retention_deletion_approved:
        summary["status"] = "blocked_unapproved"
        logger.warning(
            "Retention apply requested but RETENTION_DELETION_APPROVED is not set"
        )
        return summary

    # Delete AI analyses older than the configured AI retention period.
    deleted_ai = 0
    for ai_id in candidates["eligible_ai_analysis_ids"]:
        record = db.query(AIAnalysisRecord).filter(AIAnalysisRecord.id == ai_id).first()
        if record is None:
            continue
        try:
            deletes = (
                db.query(AIAnalysisRecord)
                .filter(AIAnalysisRecord.id == ai_id)
                .delete(synchronize_session=False)
            )
            db.commit()
            deleted_ai += deletes
        except Exception:  # noqa: BLE001 - leave record for retry
            db.rollback()
            logger.warning("Retention AI analysis deletion failed; will retry")
            summary["failed_ai_analyses"].append(ai_id)
    summary["deleted_ai_analyses"] = deleted_ai

    # Delete expired reports and their dependent clinical records.
    for report_id in candidates["eligible_report_ids"]:
        report = db.query(MedicalReport).filter(MedicalReport.id == report_id).first()
        if report is None:
            continue
        try:
            try:
                if storage_service.delete_file(report.storage_key):
                    summary["storage_files_deleted"] += 1
            except Exception:  # noqa: BLE001 - keep row for retry
                logger.warning("Retention stored-file deletion failed; will retry")
                summary["failed_reports"].append(report_id)
                continue

            db.query(DoctorReview).filter(DoctorReview.report_id == report_id).delete(
                synchronize_session=False
            )
            db.query(AIAnalysisRecord).filter(
                AIAnalysisRecord.report_id == report_id
            ).delete(synchronize_session=False)
            db.query(ReportExtraction).filter(
                ReportExtraction.report_id == report_id
            ).delete(synchronize_session=False)
            db.query(DocumentProcessingRecord).filter(
                DocumentProcessingRecord.report_id == report_id
            ).delete(synchronize_session=False)
            db.query(FollowUp).filter(FollowUp.related_report_id == report_id).update(
                {FollowUp.related_report_id: None}, synchronize_session=False
            )
            # Preserve consent history but detach the deleted report.
            db.query(ConsentRecord).filter(ConsentRecord.report_id == report_id).update(
                {ConsentRecord.report_id: None}, synchronize_session=False
            )
            db.query(MedicalReport).filter(MedicalReport.id == report_id).delete(
                synchronize_session=False
            )
            db.commit()
            summary["deleted_reports"] += 1
        except Exception:  # noqa: BLE001 - leave record for retry
            db.rollback()
            logger.warning("Retention report deletion failed; will retry")
            summary["failed_reports"].append(report_id)

    record_audit(
        db,
        action="retention.applied",
        actor=actor,
        target_type="retention_run",
        target_id=None,
        outcome="success" if not summary["failed_reports"] else "partial_failure",
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={
            "deleted_reports": summary["deleted_reports"],
            "deleted_ai_analyses": summary["deleted_ai_analyses"],
            "failed_reports": len(summary["failed_reports"]),
            "failed_ai_analyses": len(summary["failed_ai_analyses"]),
            "protected_reports": summary["protected_reports"],
        },
    )
    summary["status"] = (
        "partial_failure"
        if (summary["failed_reports"] or summary["failed_ai_analyses"])
        else "applied"
    )
    return summary
