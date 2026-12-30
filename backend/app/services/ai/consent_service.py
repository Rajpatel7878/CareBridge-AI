"""Explicit, revocable AI-processing consent. Patient-only grant."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.models.consent_record import ConsentRecord
from app.models.medical_report import MedicalReport
from app.models.patient_profile import PatientProfile
from app.models.user import User
from app.services.ai.exceptions import (
    AIConsentRequired,
    AIConsentWithdrawn,
    AIPermissionError,
)
from app.services.auth_service import record_audit

AI_CONSENT_TYPE = "external_ai_processing"
AI_CONSENT_PURPOSE = (
    "Allow CareBridge AI to send extracted report text to the external AI "
    "provider (Google Gemini) to produce a labelled explanation."
)
AI_POLICY_VERSION = "ai-consent-v1"


def _latest_ai_consent(db: Session, report: MedicalReport) -> ConsentRecord | None:
    return (
        db.query(ConsentRecord)
        .filter(
            ConsentRecord.report_id == report.id,
            ConsentRecord.patient_id == report.patient_id,
            ConsentRecord.consent_type == AI_CONSENT_TYPE,
        )
        .order_by(ConsentRecord.created_at.desc())
        .first()
    )


def get_ai_consent_state(db: Session, report: MedicalReport) -> dict:
    """Return required / granted / withdrawn based on the latest AI consent."""
    latest = _latest_ai_consent(db, report)
    history_count = (
        db.query(ConsentRecord)
        .filter(
            ConsentRecord.report_id == report.id,
            ConsentRecord.patient_id == report.patient_id,
            ConsentRecord.consent_type == AI_CONSENT_TYPE,
        )
        .count()
    )
    if latest is None:
        status = "required"
    elif latest.status == "granted" and latest.withdrawn_at is None:
        status = "granted"
    elif latest.status == "withdrawn" or latest.withdrawn_at is not None:
        status = "withdrawn"
    else:
        status = "required"
    return {
        "status": status,
        "consent_type": AI_CONSENT_TYPE,
        "purpose": AI_CONSENT_PURPOSE,
        "policy_version": AI_POLICY_VERSION,
        "history_count": history_count,
        "current": _serialize_consent(latest),
    }


def _serialize_consent(consent: ConsentRecord | None) -> dict | None:
    if consent is None:
        return None
    return {
        "id": consent.id,
        "consent_type": consent.consent_type,
        "purpose": consent.purpose,
        "status": consent.status,
        "granted_at": consent.granted_at,
        "withdrawn_at": consent.withdrawn_at,
        "withdrawal_reason": consent.withdrawal_reason,
        "policy_version": consent.policy_version,
        "created_at": consent.created_at,
    }


def grant_ai_consent(
    db: Session, report: MedicalReport, user: User
) -> tuple[ConsentRecord, bool]:
    """Grant explicit AI consent for one report. Only the owning patient may."""
    if user.role != "patient":
        raise AIPermissionError(
            "Only the patient may grant AI-processing consent.", code="forbidden"
        )
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
    if profile is None or report.patient_id != profile.id:
        raise AIPermissionError()

    state = get_ai_consent_state(db, report)
    if state["status"] == "granted" and state["current"]:
        existing = (
            db.query(ConsentRecord)
            .filter(ConsentRecord.id == state["current"]["id"])
            .first()
        )
        if existing is not None:
            return existing, False

    consent = ConsentRecord(
        patient_id=profile.id,
        report_id=report.id,
        consent_type=AI_CONSENT_TYPE,
        purpose=AI_CONSENT_PURPOSE,
        status="granted",
        granted_at=datetime.now(UTC),
        recorded_by=user.id,
        policy_version=AI_POLICY_VERSION,
    )
    db.add(consent)
    db.commit()
    db.refresh(consent)
    record_audit(
        db,
        action="consent.granted",
        actor=user,
        target_type="consent",
        target_id=consent.id,
        metadata={
            "consent_type": AI_CONSENT_TYPE,
            "report_id": report.id,
            "policy_version": AI_POLICY_VERSION,
        },
    )
    return consent, True


def withdraw_ai_consent(
    db: Session, report: MedicalReport, user: User, reason: str | None = None
) -> list[ConsentRecord]:
    """Withdraw active AI consents. History is preserved, never erased."""
    if user.role != "patient":
        raise AIPermissionError(
            "Only the patient may withdraw AI-processing consent.", code="forbidden"
        )
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
    if profile is None or report.patient_id != profile.id:
        raise AIPermissionError()
    active = (
        db.query(ConsentRecord)
        .filter(
            ConsentRecord.report_id == report.id,
            ConsentRecord.patient_id == profile.id,
            ConsentRecord.consent_type == AI_CONSENT_TYPE,
            ConsentRecord.status == "granted",
            ConsentRecord.withdrawn_at.is_(None),
        )
        .all()
    )
    if not active:
        raise AIConsentRequired(
            "There is no active AI-processing consent to withdraw.",
            code="consent_not_active",
        )
    now = datetime.now(UTC)
    for consent in active:
        consent.status = "withdrawn"
        consent.withdrawn_at = now
        consent.withdrawal_reason = (reason or "Withdrawn by patient")[:500]
        record_audit(
            db,
            action="consent.withdrawn",
            actor=user,
            target_type="consent",
            target_id=consent.id,
            metadata={
                "consent_type": AI_CONSENT_TYPE,
                "report_id": report.id,
            },
        )
    db.commit()
    return active


def assert_ai_consent(db: Session, report: MedicalReport) -> ConsentRecord:
    state = get_ai_consent_state(db, report)
    if state["status"] == "withdrawn":
        raise AIConsentWithdrawn()
    if state["status"] != "granted" or not state["current"]:
        raise AIConsentRequired()
    consent = (
        db.query(ConsentRecord)
        .filter(ConsentRecord.id == state["current"]["id"])
        .first()
    )
    if (
        consent is None
        or consent.status != "granted"
        or consent.withdrawn_at is not None
        or consent.consent_type != AI_CONSENT_TYPE
        or consent.report_id != report.id
        or consent.patient_id != report.patient_id
    ):
        raise AIConsentRequired()
    # Consent must be recorded by the patient account that owns the report.
    patient_profile = report.patient
    if patient_profile is None or consent.recorded_by is None:
        raise AIConsentRequired(code="consent_invalid")
    return consent
