"""Patient data export, deletion-request workflow, and deletion execution.

All functions operate on synthetic or real records supplied through the
session.  Deletion is selective: mandatory audit records and consent history
are preserved, while clinical content and stored files are removed.
"""

from __future__ import annotations

import logging
import secrets
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.models.ai_analysis_record import AIAnalysisRecord
from app.models.appointment import Appointment
from app.models.audit_event import AuditEvent
from app.models.clinical_note import ClinicalNote
from app.models.consent_record import ConsentRecord
from app.models.deletion_request import DeletionRequest
from app.models.doctor_patient_assignment import DoctorPatientAssignment
from app.models.doctor_review import DoctorReview
from app.models.document_processing_record import DocumentProcessingRecord
from app.models.follow_up import FollowUp
from app.models.medical_report import MedicalReport
from app.models.notification import Notification
from app.models.operational_priority_assessment import OperationalPriorityAssessment
from app.models.patient_profile import PatientProfile
from app.models.referral import Referral
from app.models.report_extraction import ReportExtraction
from app.models.retention_hold import RetentionHold
from app.models.session import SessionRecord
from app.models.user import User
from app.services import storage_service
from app.services.auth_service import record_audit

logger = logging.getLogger(__name__)

EXPORT_FORMAT_VERSION = "carebridge-export-v1"

DELETION_OPEN_STATUSES = ("pending", "approved")


class PrivacyWorkflowError(Exception):
    """Base error for privacy workflow failures."""


class DeletionRequestConflict(PrivacyWorkflowError):
    """The request is not in a valid state for the operation."""


class PatientHasRetentionHold(PrivacyWorkflowError):
    """An active legal/retention hold blocks deletion."""


class StorageDeletionError(PrivacyWorkflowError):
    """One or more stored files could not be removed."""

    def __init__(self, failed_keys: list[str]):
        self.failed_keys = failed_keys
        super().__init__("Failed to delete one or more stored files")


def _iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.isoformat()


def _get_patient_profile(db: Session, user: User) -> PatientProfile:
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
    if profile is None:
        raise PrivacyWorkflowError("Patient profile not found")
    return profile


# ---------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------


def export_patient_data(
    db: Session,
    user: User,
    *,
    include_document_text: bool = False,
) -> dict:
    """Return a complete personal-data export for the authenticated patient.

    Stored binary documents are never included.  Extracted text is only
    included when *include_document_text* is explicitly true.
    """
    if user.role != "patient":
        raise PrivacyWorkflowError("Only patients may export their own data")
    profile = _get_patient_profile(db, user)

    reports = (
        db.query(MedicalReport)
        .filter(MedicalReport.patient_id == profile.id)
        .order_by(MedicalReport.uploaded_at.asc())
        .all()
    )
    report_ids = [r.id for r in reports]

    ai_analyses = (
        db.query(AIAnalysisRecord)
        .filter(AIAnalysisRecord.report_id.in_(report_ids))
        .order_by(AIAnalysisRecord.created_at.asc())
        .all()
        if report_ids
        else []
    )
    analyses_by_report: dict[str, list[dict]] = {}
    for a in ai_analyses:
        analyses_by_report.setdefault(a.report_id, []).append(
            {
                "id": a.id,
                "analysis_status": a.analysis_status,
                "model_provider": a.model_provider,
                "model_name": a.model_name,
                "analysis_mode": a.analysis_mode,
                "structured_result": a.structured_result,
                "input_hash": a.input_hash,
                "error_category": a.error_category,
                "prompt_version": a.prompt_version,
                "schema_version": a.schema_version,
                "created_at": _iso(a.created_at),
                "completed_at": _iso(a.completed_at),
            }
        )

    report_items = []
    for r in reports:
        extraction = (
            db.query(ReportExtraction)
            .filter(ReportExtraction.report_id == r.id)
            .first()
        )
        processing = (
            db.query(DocumentProcessingRecord)
            .filter(DocumentProcessingRecord.report_id == r.id)
            .first()
        )
        item = {
            "id": r.id,
            "original_filename": r.original_filename,
            "mime_type": r.mime_type,
            "file_size": r.file_size,
            "file_hash": r.file_hash,
            "document_type": r.document_type,
            "description": r.description,
            "upload_status": r.upload_status,
            "review_status": r.review_status,
            "uploaded_at": _iso(r.uploaded_at),
            "updated_at": _iso(r.updated_at),
            "processing": (
                {
                    "extraction_method": processing.extraction_method,
                    "ocr_status": processing.ocr_status,
                    "ai_status": processing.ai_status,
                    "review_status": processing.review_status,
                    "failure_reason": processing.failure_reason,
                    "error_code": processing.error_code,
                    "processing_started_at": _iso(processing.processing_started_at),
                    "processing_completed_at": _iso(processing.processing_completed_at),
                }
                if processing
                else None
            ),
            "extraction": (
                {
                    "extraction_method": extraction.extraction_method,
                    "page_count": extraction.page_count,
                    "language_hint": extraction.language_hint,
                    "confidence": extraction.confidence,
                    "extracted_text_included": bool(include_document_text),
                    **(
                        {"extracted_text": extraction.extracted_text}
                        if include_document_text
                        else {}
                    ),
                }
                if extraction
                else None
            ),
            "ai_analyses": analyses_by_report.get(r.id, []),
        }
        report_items.append(item)

    consents = (
        db.query(ConsentRecord)
        .filter(ConsentRecord.patient_id == profile.id)
        .order_by(ConsentRecord.created_at.asc())
        .all()
    )
    appointments = (
        db.query(Appointment)
        .filter(Appointment.patient_id == profile.id)
        .order_by(Appointment.created_at.asc())
        .all()
    )
    referrals = (
        db.query(Referral)
        .filter(Referral.patient_id == profile.id)
        .order_by(Referral.created_at.asc())
        .all()
    )
    follow_ups = (
        db.query(FollowUp)
        .filter(FollowUp.patient_id == profile.id)
        .order_by(FollowUp.created_at.asc())
        .all()
    )
    clinical_notes = (
        db.query(ClinicalNote)
        .filter(ClinicalNote.patient_id == profile.id)
        .order_by(ClinicalNote.created_at.asc())
        .all()
    )
    notifications = (
        db.query(Notification)
        .filter(Notification.recipient_user_id == user.id)
        .order_by(Notification.created_at.asc())
        .all()
    )
    assignments = (
        db.query(DoctorPatientAssignment)
        .filter(DoctorPatientAssignment.patient_id == profile.id)
        .order_by(DoctorPatientAssignment.assigned_at.asc())
        .all()
    )
    audit_events = (
        db.query(AuditEvent)
        .filter(AuditEvent.actor_id == user.id)
        .order_by(AuditEvent.created_at.asc())
        .all()
    )

    return {
        "export_format_version": EXPORT_FORMAT_VERSION,
        "exported_at": _iso(datetime.now(UTC)),
        "include_document_text": include_document_text,
        "account": {
            "id": user.id,
            "email": user.email,
            "role": user.role,
            "status": user.status,
            "email_verified": user.email_verified,
            "created_at": _iso(user.created_at),
            "updated_at": _iso(user.updated_at),
            "last_login_at": _iso(user.last_login_at),
        },
        "profile": {
            "id": profile.id,
            "full_name": profile.full_name,
            "contact_phone": profile.contact_phone,
            "address": profile.address,
            "created_at": _iso(profile.created_at),
            "updated_at": _iso(profile.updated_at),
        },
        "consents": [
            {
                "id": c.id,
                "report_id": c.report_id,
                "consent_type": c.consent_type,
                "purpose": c.purpose,
                "status": c.status,
                "granted_at": _iso(c.granted_at),
                "withdrawn_at": _iso(c.withdrawn_at),
                "withdrawal_reason": c.withdrawal_reason,
                "policy_version": c.policy_version,
                "created_at": _iso(c.created_at),
            }
            for c in consents
        ],
        "reports": report_items,
        "appointments": [
            {
                "id": a.id,
                "doctor_id": a.doctor_id,
                "title": a.title,
                "scheduled_at": _iso(a.scheduled_at),
                "duration_minutes": a.duration_minutes,
                "appointment_status": a.appointment_status,
                "appointment_type": a.appointment_type,
                "notes": a.notes,
                "location": a.location,
                "created_at": _iso(a.created_at),
                "cancelled_at": _iso(a.cancelled_at),
            }
            for a in appointments
        ],
        "referrals": [
            {
                "id": r.id,
                "reason": r.reason,
                "destination": r.destination,
                "status": r.status,
                "created_at": _iso(r.created_at),
                "completed_at": _iso(r.completed_at),
            }
            for r in referrals
        ],
        "follow_ups": [
            {
                "id": f.id,
                "title": f.title,
                "due_at": _iso(f.due_at),
                "status": f.status,
                "notes": f.notes,
                "created_at": _iso(f.created_at),
                "completed_at": _iso(f.completed_at),
            }
            for f in follow_ups
        ],
        "clinical_notes": [
            {
                "id": n.id,
                "note": n.note,
                "created_at": _iso(n.created_at),
                "updated_at": _iso(n.updated_at),
            }
            for n in clinical_notes
        ],
        "notifications": [
            {
                "id": n.id,
                "notification_type": n.notification_type,
                "title": n.title,
                "message": n.message,
                "read_at": _iso(n.read_at),
                "created_at": _iso(n.created_at),
            }
            for n in notifications
        ],
        "care_assignments": [
            {
                "id": a.id,
                "doctor_id": a.doctor_id,
                "status": a.status,
                "assigned_at": _iso(a.assigned_at),
            }
            for a in assignments
        ],
        "audit_events": [
            {
                "id": e.id,
                "action": e.action,
                "target_type": e.target_type,
                "target_id": e.target_id,
                "outcome": e.outcome,
                "created_at": _iso(e.created_at),
            }
            for e in audit_events
        ],
    }


# ---------------------------------------------------------------------------
# Deletion requests
# ---------------------------------------------------------------------------


def create_deletion_request(
    db: Session,
    user: User,
    *,
    reason: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[DeletionRequest, bool]:
    """Create (or return the existing) open deletion request for a patient.

    Returns (request, created).  Duplicate open requests are returned without
    creating another row.
    """
    if user.role != "patient":
        raise PrivacyWorkflowError("Only patients may request deletion")
    profile = _get_patient_profile(db, user)

    existing = (
        db.query(DeletionRequest)
        .filter(
            DeletionRequest.user_id == user.id,
            DeletionRequest.status.in_(DELETION_OPEN_STATUSES),
        )
        .order_by(DeletionRequest.requested_at.desc())
        .first()
    )
    if existing is not None:
        return existing, False

    request = DeletionRequest(
        patient_id=profile.id,
        user_id=user.id,
        status="pending",
        reason=(reason or "").strip()[:2000] or None,
    )
    db.add(request)
    db.commit()
    db.refresh(request)
    record_audit(
        db,
        action="deletion.requested",
        actor=user,
        target_type="deletion_request",
        target_id=request.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={"status": request.status},
    )
    return request, True


def list_deletion_requests(
    db: Session,
    *,
    status: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[DeletionRequest], int]:
    query = db.query(DeletionRequest)
    if status:
        query = query.filter(DeletionRequest.status == status)
    total = query.count()
    items = (
        query.order_by(DeletionRequest.requested_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return items, total


def deletion_request_to_dict(r: DeletionRequest) -> dict:
    return {
        "id": r.id,
        "patient_id": r.patient_id,
        "user_id": r.user_id,
        "status": r.status,
        "reason": r.reason,
        "requested_at": _iso(r.requested_at),
        "reviewed_by": r.reviewed_by,
        "reviewed_at": _iso(r.reviewed_at),
        "review_note": r.review_note,
        "completed_at": _iso(r.completed_at),
        "deleted_summary": r.deleted_summary,
    }


def reject_deletion_request(
    db: Session,
    request: DeletionRequest,
    admin: User,
    *,
    note: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> DeletionRequest:
    if request.status != "pending":
        raise DeletionRequestConflict("Only pending requests can be rejected")
    request.status = "rejected"
    request.reviewed_by = admin.id
    request.reviewed_at = datetime.now(UTC)
    request.review_note = (note or "")[:500] or None
    db.commit()
    db.refresh(request)
    record_audit(
        db,
        action="deletion.rejected",
        actor=admin,
        target_type="deletion_request",
        target_id=request.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={"note": request.review_note},
    )
    return request


def approve_deletion_request(
    db: Session,
    request: DeletionRequest,
    admin: User,
    *,
    note: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> DeletionRequest:
    """Approve a pending request and delete eligible patient data.

    The database changes run in one transaction.  Stored files are removed
    before the commit; if file removal fails, the database transaction is
    rolled back and the request is marked failed.
    """
    if request.status != "pending":
        raise DeletionRequestConflict("Only pending requests can be approved")

    profile = None
    if request.patient_id:
        profile = (
            db.query(PatientProfile)
            .filter(PatientProfile.id == request.patient_id)
            .first()
        )
    user = None
    if request.user_id:
        user = db.query(User).filter(User.id == request.user_id).first()

    # Active retention/legal holds block deletion.
    active_hold = None
    if profile is not None:
        active_hold = (
            db.query(RetentionHold)
            .filter(
                RetentionHold.active.is_(True),
                RetentionHold.patient_id == profile.id,
            )
            .first()
        )
    if active_hold is not None:
        raise PatientHasRetentionHold(
            "An active retention hold blocks deletion for this patient"
        )

    summary: dict = {"storage_files_requested": 0, "storage_files_deleted": 0}
    try:
        if profile is not None:
            report_ids = [
                r_id
                for (r_id,) in db.query(MedicalReport.id)
                .filter(MedicalReport.patient_id == profile.id)
                .all()
            ]
            storage_keys = (
                [
                    key
                    for (key,) in db.query(MedicalReport.storage_key)
                    .filter(MedicalReport.id.in_(report_ids))
                    .all()
                ]
                if report_ids
                else []
            )
            summary["storage_files_requested"] = len(storage_keys)
            failed_keys: list[str] = []
            for key in storage_keys:
                try:
                    if storage_service.delete_file(key):
                        summary["storage_files_deleted"] += 1
                except Exception:  # noqa: BLE001 - collect and report failures
                    logger.warning("Stored file deletion failed during request")
                    failed_keys.append(key)
            if failed_keys:
                raise StorageDeletionError(failed_keys)

            counts: dict[str, int] = {}

            def _delete(query, name: str) -> None:
                counts[name] = query.delete(synchronize_session=False)

            if report_ids:
                _delete(
                    db.query(DoctorReview).filter(
                        DoctorReview.report_id.in_(report_ids)
                    ),
                    "doctor_reviews",
                )
            _delete(
                db.query(AIAnalysisRecord).filter(
                    (AIAnalysisRecord.patient_id == profile.id)
                    | (AIAnalysisRecord.report_id.in_(report_ids))
                    if report_ids
                    else (AIAnalysisRecord.patient_id == profile.id)
                ),
                "ai_analysis_records",
            )
            _delete(
                db.query(FollowUp).filter(FollowUp.patient_id == profile.id),
                "follow_ups",
            )
            _delete(
                db.query(Appointment).filter(Appointment.patient_id == profile.id),
                "appointments",
            )
            _delete(
                db.query(Referral).filter(Referral.patient_id == profile.id),
                "referrals",
            )
            _delete(
                db.query(ClinicalNote).filter(ClinicalNote.patient_id == profile.id),
                "clinical_notes",
            )
            if report_ids:
                _delete(
                    db.query(ReportExtraction).filter(
                        ReportExtraction.report_id.in_(report_ids)
                    ),
                    "report_extractions",
                )
                _delete(
                    db.query(DocumentProcessingRecord).filter(
                        DocumentProcessingRecord.report_id.in_(report_ids)
                    ),
                    "document_processing_records",
                )

            # Preserve consent history: detach from deleted records and mark
            # granted consents withdrawn so no future processing is allowed.
            now = datetime.now(UTC)
            consents = (
                db.query(ConsentRecord)
                .filter(ConsentRecord.patient_id == profile.id)
                .all()
            )
            counts["consents_preserved"] = len(consents)
            for c in consents:
                if c.status == "granted" and c.withdrawn_at is None:
                    c.status = "withdrawn"
                    c.withdrawn_at = now
                    c.withdrawal_reason = "Account deletion approved"
                c.report_id = None
                c.patient_id = None
                c.recorded_by = None

            if report_ids:
                _delete(
                    db.query(MedicalReport).filter(MedicalReport.id.in_(report_ids)),
                    "medical_reports",
                )
            _delete(
                db.query(OperationalPriorityAssessment).filter(
                    OperationalPriorityAssessment.patient_id == profile.id
                ),
                "operational_priority_assessments",
            )
            _delete(
                db.query(DoctorPatientAssignment).filter(
                    DoctorPatientAssignment.patient_id == profile.id
                ),
                "doctor_patient_assignments",
            )
            db.query(RetentionHold).filter(
                RetentionHold.patient_id == profile.id,
                RetentionHold.active.is_(False),
            ).update({RetentionHold.patient_id: None}, synchronize_session=False)

            _delete(
                db.query(PatientProfile).filter(PatientProfile.id == profile.id),
                "patient_profiles",
            )
            summary.update(counts)

        if user is not None:
            notifications_deleted = (
                db.query(Notification)
                .filter(Notification.recipient_user_id == user.id)
                .delete(synchronize_session=False)
            )
            sessions_deleted = (
                db.query(SessionRecord)
                .filter(SessionRecord.user_id == user.id)
                .delete(synchronize_session=False)
            )
            summary["notifications_deleted"] = notifications_deleted
            summary["sessions_deleted"] = sessions_deleted
            # Anonymize the account so it cannot be used or directly identified.
            user.email = f"deleted+{user.id}@invalid.local"
            user.password_hash = f"!deleted!{secrets.token_hex(16)}"
            user.status = "deleted"
            user.email_verified = False
            user.last_login_at = None

        request.status = "completed"
        request.reviewed_by = admin.id
        request.reviewed_at = datetime.now(UTC)
        request.completed_at = datetime.now(UTC)
        request.review_note = (note or "")[:500] or None
        request.deleted_summary = summary
        db.commit()
        db.refresh(request)
    except StorageDeletionError as exc:
        db.rollback()
        _mark_failed(
            db,
            request,
            admin,
            "storage_deletion_failed",
            ip_address,
            user_agent,
            {"failed_storage_keys": len(exc.failed_keys)},
        )
        raise
    except Exception:
        db.rollback()
        _mark_failed(
            db,
            request,
            admin,
            "deletion_failed",
            ip_address,
            user_agent,
            None,
        )
        raise

    record_audit(
        db,
        action="deletion.completed",
        actor=admin,
        target_type="deletion_request",
        target_id=request.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={"summary": summary},
    )
    return request


def _mark_failed(
    db: Session,
    request: DeletionRequest,
    admin: User,
    error_code: str,
    ip_address: str | None,
    user_agent: str | None,
    metadata: dict | None,
) -> None:
    fresh = db.query(DeletionRequest).filter(DeletionRequest.id == request.id).first()
    if fresh is None:
        return
    fresh.status = "failed"
    fresh.reviewed_by = admin.id
    fresh.reviewed_at = datetime.now(UTC)
    fresh.review_note = error_code[:500]
    db.commit()
    record_audit(
        db,
        action="deletion.failed",
        actor=admin,
        target_type="deletion_request",
        target_id=fresh.id,
        outcome="failure",
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={"error_code": error_code, **(metadata or {})},
    )
