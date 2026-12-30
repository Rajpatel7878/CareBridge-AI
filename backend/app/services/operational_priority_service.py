"""Deterministic operational priority service (Phase 13).

Operational priority is an administrative coordination signal derived only from
documented workflow facts (pending review, overdue follow-up, pending referral,
scheduled appointment coordination). It is NOT a clinical risk score and never
uses AI output, diagnosis, demographics, or hidden model scores.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.core import config as cfg
from app.models.appointment import Appointment
from app.models.follow_up import FollowUp
from app.models.medical_report import MedicalReport
from app.models.operational_priority_assessment import OperationalPriorityAssessment
from app.models.patient_profile import PatientProfile
from app.models.referral import Referral
from app.models.user import User
from app.services.auth_service import record_audit

logger = logging.getLogger(__name__)

# Ordered from highest operational urgency to lowest.
PRIORITY_LEVELS: tuple[str, ...] = ("urgent", "high", "normal", "low")
PRIORITY_RANK: dict[str, int] = {
    level: idx for idx, level in enumerate(PRIORITY_LEVELS)
}
PRIORITY_LABELS: dict[str, str] = {
    "urgent": "Urgent operational attention",
    "high": "High operational attention",
    "normal": "Normal operational attention",
    "low": "Low operational attention",
}
PRIORITY_WEIGHTS: dict[str, int] = {
    "urgent": 100,
    "high": 50,
    "normal": 20,
    "low": 0,
}

# Assessment lifecycle statuses.
STATUS_ACTIVE = "active"
STATUS_OVERRIDDEN = "overridden"
STATUS_SUPERSEDED = "superseded"
ASSESSMENT_STATUSES: tuple[str, ...] = (
    STATUS_ACTIVE,
    STATUS_OVERRIDDEN,
    STATUS_SUPERSEDED,
)

# Rule identifiers (see docs/OPERATIONAL_PRIORITY_RULES.md).
RULE_NO_OPEN_TASKS = "OPR-000"
RULE_REPORT_AWAITING_REVIEW = "OPR-001"
RULE_REPORT_REVIEW_OVERDUE = "OPR-002"
RULE_FOLLOW_UP_OVERDUE = "OPR-003"
RULE_FOLLOW_UP_COORDINATION = "OPR-004"
RULE_APPOINTMENT_COORDINATION = "OPR-005"
RULE_APPOINTMENT_PAST_DUE = "OPR-006"
RULE_REFERRAL_AWAITING_ACTION = "OPR-007"
RULE_REFERRAL_PENDING_PAST_SLA = "OPR-008"
RULE_MANUAL_OVERRIDE = "OPR-OVERRIDE"
SYSTEM_RULE_SUFFIX = "-SYSTEM"

REASON_DESCRIPTIONS: dict[str, str] = {
    RULE_NO_OPEN_TASKS: "No open operational coordination tasks were found.",
    RULE_REPORT_AWAITING_REVIEW: (
        "Medical report is awaiting doctor review and administrative follow-up."
    ),
    RULE_REPORT_REVIEW_OVERDUE: (
        "Medical report has been awaiting doctor review beyond the configured "
        "operational SLA."
    ),
    RULE_FOLLOW_UP_OVERDUE: "Follow-up coordination is overdue.",
    RULE_FOLLOW_UP_COORDINATION: (
        "Follow-up requires administrative coordination and remains pending."
    ),
    RULE_APPOINTMENT_COORDINATION: (
        "Appointment coordination is pending within the configured coordination window."
    ),
    RULE_APPOINTMENT_PAST_DUE: (
        "Appointment coordination time has passed and the appointment remains "
        "marked scheduled."
    ),
    RULE_REFERRAL_AWAITING_ACTION: "Referral is pending and awaiting action.",
    RULE_REFERRAL_PENDING_PAST_SLA: (
        "Referral has been pending beyond the configured operational SLA."
    ),
    RULE_MANUAL_OVERRIDE: "Priority was manually overridden by an administrator.",
}


def _now() -> datetime:
    return datetime.now(UTC)


def _aware(value: datetime | None) -> datetime | None:
    """Normalise datetimes read back from SQLite (which may be naive UTC)."""
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def rule_id() -> str:
    return f"{cfg.settings.priority_rule_id}{SYSTEM_RULE_SUFFIX}"


def rule_version() -> str:
    return cfg.settings.priority_rule_version


def _reason(
    code: str,
    level: str,
    entity_type: str,
    entity_id: str | None = None,
    description: str | None = None,
    fact: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "code": code,
        "priority_level": level,
        "description": description or REASON_DESCRIPTIONS[code],
        "entity_type": entity_type,
        "entity_id": entity_id,
        "fact": fact or {},
    }


def evaluate_patient_priority(
    db: Session, patient_id: str, now: datetime | None = None
) -> dict[str, Any]:
    """Evaluate the deterministic operational priority for one patient.

    Pure read operation: it never writes to the database. Missing or inconsistent
    workflow records simply produce no matching reason.
    """
    now = _aware(now) or _now()
    settings = cfg.settings
    reasons: list[dict[str, Any]] = []
    source_facts: list[dict[str, Any]] = []

    # --- Medical reports awaiting doctor review (OPR-001 / OPR-002) ---
    pending_reports = (
        db.query(MedicalReport)
        .filter(
            MedicalReport.patient_id == patient_id,
            MedicalReport.review_status == "pending",
        )
        .all()
    )
    for report in pending_reports:
        uploaded_at = _aware(report.uploaded_at)
        if uploaded_at is None:
            continue
        age_hours = max(0.0, (now - uploaded_at).total_seconds() / 3600.0)
        overdue = age_hours > settings.priority_report_review_sla_hours
        code = RULE_REPORT_REVIEW_OVERDUE if overdue else RULE_REPORT_AWAITING_REVIEW
        level = "urgent" if overdue else "high"
        fact = {
            "review_status": report.review_status,
            "uploaded_at": uploaded_at.isoformat(),
            "age_hours": round(age_hours, 2),
            "sla_hours": settings.priority_report_review_sla_hours,
        }
        reasons.append(_reason(code, level, "report", report.id, fact=fact))
        source_facts.append(
            {
                "entity_type": "report",
                "entity_id": report.id,
                "review_status": report.review_status,
                "uploaded_at": uploaded_at.isoformat(),
            }
        )

    # --- Follow-ups (OPR-003 / OPR-004) ---
    open_follow_ups = (
        db.query(FollowUp)
        .filter(
            FollowUp.patient_id == patient_id,
            FollowUp.status.in_(["pending", "overdue"]),
        )
        .all()
    )
    for follow_up in open_follow_ups:
        due_at = _aware(follow_up.due_at)
        overdue = follow_up.status == "overdue" or (due_at is not None and due_at < now)
        code = RULE_FOLLOW_UP_OVERDUE if overdue else RULE_FOLLOW_UP_COORDINATION
        level = "urgent" if overdue else "normal"
        fact = {
            "status": follow_up.status,
            "due_at": due_at.isoformat() if due_at else None,
            "overdue": overdue,
        }
        reasons.append(_reason(code, level, "follow_up", follow_up.id, fact=fact))
        source_facts.append(
            {
                "entity_type": "follow_up",
                "entity_id": follow_up.id,
                "status": follow_up.status,
                "due_at": due_at.isoformat() if due_at else None,
            }
        )

    # --- Appointments awaiting coordination (OPR-005 / OPR-006) ---
    scheduled_appointments = (
        db.query(Appointment)
        .filter(
            Appointment.patient_id == patient_id,
            Appointment.appointment_status == "scheduled",
        )
        .all()
    )
    window_end = now + timedelta(
        hours=settings.priority_appointment_coordination_window_hours
    )
    for appointment in scheduled_appointments:
        scheduled_at = _aware(appointment.scheduled_at)
        if scheduled_at is None:
            continue
        if scheduled_at < now:
            code, level = RULE_APPOINTMENT_PAST_DUE, "high"
        elif scheduled_at <= window_end:
            code, level = RULE_APPOINTMENT_COORDINATION, "normal"
        else:
            continue
        fact = {
            "appointment_status": appointment.appointment_status,
            "scheduled_at": scheduled_at.isoformat(),
            "window_hours": settings.priority_appointment_coordination_window_hours,
        }
        reasons.append(_reason(code, level, "appointment", appointment.id, fact=fact))
        source_facts.append(
            {
                "entity_type": "appointment",
                "entity_id": appointment.id,
                "appointment_status": appointment.appointment_status,
                "scheduled_at": scheduled_at.isoformat(),
            }
        )

    # --- Referrals pending / awaiting action (OPR-007 / OPR-008) ---
    pending_referrals = (
        db.query(Referral)
        .filter(
            Referral.patient_id == patient_id,
            Referral.status.in_(["created", "pending"]),
        )
        .all()
    )
    for referral in pending_referrals:
        created_at = _aware(referral.created_at)
        if created_at is None:
            continue
        age_hours = max(0.0, (now - created_at).total_seconds() / 3600.0)
        overdue = age_hours > settings.priority_referral_pending_sla_hours
        code = (
            RULE_REFERRAL_PENDING_PAST_SLA if overdue else RULE_REFERRAL_AWAITING_ACTION
        )
        level = "urgent" if overdue else "high"
        fact = {
            "status": referral.status,
            "created_at": created_at.isoformat(),
            "age_hours": round(age_hours, 2),
            "sla_hours": settings.priority_referral_pending_sla_hours,
        }
        reasons.append(_reason(code, level, "referral", referral.id, fact=fact))
        source_facts.append(
            {
                "entity_type": "referral",
                "entity_id": referral.id,
                "status": referral.status,
                "created_at": created_at.isoformat(),
            }
        )

    # Stable reason ordering: rule code then entity id.
    reasons.sort(key=lambda r: (r["code"], r["entity_id"] or ""))
    source_facts.sort(key=lambda f: (f["entity_type"], f["entity_id"]))

    if not reasons:
        reasons = [
            _reason(RULE_NO_OPEN_TASKS, "low", "patient", patient_id),
        ]
        level = "low"
        score = 0
    else:
        level = min(
            (r["priority_level"] for r in reasons), key=lambda lvl: PRIORITY_RANK[lvl]
        )
        # Deterministic additive score capped at the level weight band.
        score = sum(PRIORITY_WEIGHTS[r["priority_level"]] for r in reasons)
        score = min(score, PRIORITY_WEIGHTS["urgent"])

    signature = sorted(
        f"{r['code']}:{r['entity_type']}:{r['entity_id'] or ''}" for r in reasons
    )
    return {
        "patient_id": patient_id,
        "priority_level": level,
        "priority_label": PRIORITY_LABELS[level],
        "score": score,
        "reasons": reasons,
        "source_facts": source_facts,
        "related_entities": source_facts,
        "rule_id": rule_id(),
        "rule_version": rule_version(),
        "evaluated_at": now.isoformat(),
        "reason_signature": signature,
    }


def _explanation(level: str, reasons: list[dict[str, Any]]) -> str:
    lines = [f"Priority: {PRIORITY_LABELS[level]}", "Reasons:"]
    for reason in reasons:
        lines.append(f"- {reason['description']}")
    return "\n".join(lines)


def current_assessment(
    db: Session, patient_id: str
) -> OperationalPriorityAssessment | None:
    return (
        db.query(OperationalPriorityAssessment)
        .filter(OperationalPriorityAssessment.patient_id == patient_id)
        .order_by(
            OperationalPriorityAssessment.assessed_at.desc(),
            OperationalPriorityAssessment.created_at.desc(),
            OperationalPriorityAssessment.id.desc(),
        )
        .first()
    )


def _stored_signature(
    assessment: OperationalPriorityAssessment,
) -> tuple[list[str] | None, str | None]:
    factors = assessment.factors_json or {}
    return factors.get("reason_signature"), factors.get("evaluated_signature")


def _same_assessment(
    current: OperationalPriorityAssessment, evaluated: dict[str, Any]
) -> bool:
    if current.rule_version != evaluated["rule_version"]:
        return False
    if current.is_override:
        factors = current.factors_json or {}
        return factors.get("evaluated_signature") == evaluated["reason_signature"]
    if current.priority_level != evaluated["priority_level"]:
        return False
    stored_sig, _ = _stored_signature(current)
    return stored_sig == evaluated["reason_signature"]


def assess_patient_priority(
    db: Session,
    patient_id: str,
    trigger: str = "manual",
    actor: User | None = None,
    now: datetime | None = None,
) -> tuple[OperationalPriorityAssessment | None, bool]:
    """Assess one patient and append a new history row only when something changed.

    Returns (assessment, created). Missing patient returns (None, False).
    """
    patient = db.query(PatientProfile).filter(PatientProfile.id == patient_id).first()
    if patient is None:
        return None, False

    now = _aware(now) or _now()
    evaluated = evaluate_patient_priority(db, patient_id, now=now)
    current = current_assessment(db, patient_id)

    if current is not None and _same_assessment(current, evaluated):
        return current, False

    previous_level = current.priority_level if current else None
    factors = {
        "reasons": evaluated["reasons"],
        "source_facts": evaluated["source_facts"],
        "related_entities": evaluated["related_entities"],
        "reason_signature": evaluated["reason_signature"],
        "rule_id": evaluated["rule_id"],
        "rule_version": evaluated["rule_version"],
    }
    assessment = OperationalPriorityAssessment(
        patient_id=patient_id,
        entity_type="patient",
        entity_id=patient_id,
        priority_level=evaluated["priority_level"],
        score=evaluated["score"],
        factors_json=factors,
        assessed_at=now,
        assessed_by=actor.id if actor else None,
        explanation=_explanation(evaluated["priority_level"], evaluated["reasons"]),
        previous_priority_level=previous_level,
        previous_assessment_id=current.id if current else None,
        rule_id=evaluated["rule_id"],
        rule_version=evaluated["rule_version"],
        triggering_event=trigger,
        assessment_status=STATUS_ACTIVE,
        is_override=False,
    )
    if current is not None:
        current.assessment_status = STATUS_SUPERSEDED
    db.add(assessment)
    db.commit()
    db.refresh(assessment)

    record_audit(
        db,
        action="operational_priority.assessed",
        actor=actor,
        target_type="operational_priority",
        target_id=assessment.id,
        metadata={
            "patient_id": patient_id,
            "previous_priority_level": previous_level,
            "new_priority_level": assessment.priority_level,
            "rule_id": assessment.rule_id,
            "rule_version": assessment.rule_version,
            "triggering_event": trigger,
            "is_override": False,
        },
    )
    return assessment, True


def safe_reassess_patient(
    db: Session, patient_id: str, trigger: str, actor: User | None = None
) -> OperationalPriorityAssessment | None:
    """Reassess without letting priority failures break the patient workflow."""
    try:
        assessment, _ = assess_patient_priority(
            db, patient_id, trigger=trigger, actor=actor
        )
        return assessment
    except Exception:  # noqa: BLE001 - workflow must remain intact
        db.rollback()
        logger.warning("Operational priority reassessment failed")
        return None


def _target_patient_ids(db: Session, patient_id: str | None = None) -> list[str]:
    if patient_id:
        return [patient_id]
    ids: set[str] = set()
    for model, filters in (
        (MedicalReport, [MedicalReport.review_status == "pending"]),
        (FollowUp, [FollowUp.status.in_(["pending", "overdue"])]),
        (Appointment, [Appointment.appointment_status == "scheduled"]),
        (Referral, [Referral.status.in_(["created", "pending"])]),
    ):
        rows = db.query(model.patient_id).filter(*filters).distinct().all()
        ids.update(r[0] for r in rows if r[0])
    current_rows = (
        db.query(OperationalPriorityAssessment.patient_id)
        .filter(
            OperationalPriorityAssessment.assessment_status.in_(
                [STATUS_ACTIVE, STATUS_OVERRIDDEN]
            )
        )
        .distinct()
        .all()
    )
    ids.update(r[0] for r in current_rows if r[0])
    return sorted(ids)


def recalculate_priorities(
    db: Session,
    actor: User | None = None,
    trigger: str = "manual_recalculation",
    patient_id: str | None = None,
) -> dict[str, Any]:
    """Targeted recalculation over patients with open tasks or current assessments."""
    targets = _target_patient_ids(db, patient_id=patient_id)
    created = 0
    unchanged = 0
    failed = 0
    for pid in targets:
        try:
            assessment, was_created = assess_patient_priority(
                db, pid, trigger=trigger, actor=actor
            )
            if assessment is None:
                failed += 1
            elif was_created:
                created += 1
            else:
                unchanged += 1
        except Exception:  # noqa: BLE001 - isolate per-patient failure
            db.rollback()
            failed += 1
            logger.warning("Operational priority recalculation failed for one patient")
    result = {
        "patients_evaluated": len(targets),
        "assessments_created": created,
        "unchanged": unchanged,
        "failed": failed,
    }
    record_audit(
        db,
        action="operational_priority.recalculated",
        actor=actor,
        target_type="operational_priority",
        target_id=patient_id,
        metadata={**result, "triggering_event": trigger},
    )
    return result


def scheduled_reassessment(db: Session) -> dict[str, Any]:
    """Run time-based reassessment for all patients with open or current tasks.

    Called by the standalone scheduler process. No user actor is recorded.
    """
    return recalculate_priorities(db, actor=None, trigger="scheduled_reassessment")


class OverrideError(Exception):
    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail
        super().__init__(detail)


def override_priority(
    db: Session,
    assessment_id: str,
    new_priority_level: str,
    reason: str,
    actor: User,
    now: datetime | None = None,
) -> tuple[OperationalPriorityAssessment, OperationalPriorityAssessment]:
    """Append a manual override assessment. History rows are never rewritten."""
    clean_reason = (reason or "").strip()
    if not clean_reason:
        raise OverrideError(400, "Override reason is required")
    if len(clean_reason) > 1000:
        raise OverrideError(400, "Override reason is too long")
    if new_priority_level not in PRIORITY_LEVELS:
        raise OverrideError(400, "Invalid priority level")

    current = (
        db.query(OperationalPriorityAssessment)
        .filter(OperationalPriorityAssessment.id == assessment_id)
        .first()
    )
    if current is None:
        raise OverrideError(404, "Assessment not found")
    latest = current_assessment(db, current.patient_id)
    if latest is None or latest.id != current.id:
        raise OverrideError(
            409, "Only the current assessment for a patient can be overridden"
        )

    now = _aware(now) or _now()
    evaluated = evaluate_patient_priority(db, current.patient_id, now=now)
    override_reason = _reason(
        RULE_MANUAL_OVERRIDE,
        new_priority_level,
        "patient",
        current.patient_id,
        description=(
            f"Administrative override to {PRIORITY_LABELS[new_priority_level]}: "
            f"{clean_reason}"
        ),
        fact={
            "previous_priority_level": current.priority_level,
            "new_priority_level": new_priority_level,
        },
    )
    factors = {
        "reasons": [override_reason],
        "source_facts": evaluated["source_facts"],
        "related_entities": evaluated["related_entities"],
        "evaluated_reasons": evaluated["reasons"],
        "reason_signature": evaluated["reason_signature"],
        "evaluated_signature": evaluated["reason_signature"],
        "rule_id": evaluated["rule_id"],
        "rule_version": evaluated["rule_version"],
        "override_reason": clean_reason,
        "overridden_assessment_id": current.id,
    }
    assessment = OperationalPriorityAssessment(
        patient_id=current.patient_id,
        entity_type="patient",
        entity_id=current.patient_id,
        priority_level=new_priority_level,
        score=float(PRIORITY_WEIGHTS[new_priority_level]),
        factors_json=factors,
        assessed_at=now,
        assessed_by=actor.id,
        explanation=_explanation(new_priority_level, [override_reason]),
        previous_priority_level=current.priority_level,
        previous_assessment_id=current.id,
        rule_id=RULE_MANUAL_OVERRIDE,
        rule_version=rule_version(),
        triggering_event="manual_override",
        assessment_status=STATUS_OVERRIDDEN,
        is_override=True,
        override_reason=clean_reason,
        overridden_by=actor.id,
    )
    current.assessment_status = STATUS_SUPERSEDED
    db.add(assessment)
    db.commit()
    db.refresh(assessment)

    record_audit(
        db,
        action="operational_priority.overridden",
        actor=actor,
        target_type="operational_priority",
        target_id=assessment.id,
        metadata={
            "assessment_id": assessment.id,
            "previous_assessment_id": current.id,
            "patient_id": current.patient_id,
            "previous_priority_level": current.priority_level,
            "new_priority_level": new_priority_level,
            "reason": clean_reason,
            "rule_version": assessment.rule_version,
            "triggering_event": "manual_override",
        },
    )
    return assessment, current


def serialize_assessment(assessment: OperationalPriorityAssessment) -> dict[str, Any]:
    factors = assessment.factors_json or {}
    reasons = factors.get("reasons") or []
    return {
        "id": assessment.id,
        "assessment_id": assessment.id,
        "patient_id": assessment.patient_id,
        "entity_type": assessment.entity_type,
        "entity_id": assessment.entity_id,
        "priority_level": assessment.priority_level,
        "priority_label": PRIORITY_LABELS.get(
            assessment.priority_level, assessment.priority_level
        ),
        "score": assessment.score,
        "previous_priority_level": assessment.previous_priority_level,
        "previous_assessment_id": assessment.previous_assessment_id,
        "reasons": reasons,
        "reason_codes": [r.get("code") for r in reasons],
        "source_facts": factors.get("source_facts") or [],
        "related_entities": factors.get("related_entities") or [],
        "rule_id": assessment.rule_id,
        "rule_version": assessment.rule_version,
        "triggering_event": assessment.triggering_event,
        "assessed_at": assessment.assessed_at,
        "created_at": assessment.created_at,
        "assessed_by": assessment.assessed_by,
        "assessment_status": assessment.assessment_status,
        "is_override": bool(assessment.is_override),
        "is_overridden": bool(assessment.is_override),
        "not_clinical": True,
        "override_reason": assessment.override_reason,
        "overridden_by": assessment.overridden_by,
        "explanation": assessment.explanation,
        "disclaimer": (
            "Operational priority is an administrative coordination signal. "
            "It is not a clinical risk assessment or medical advice."
        ),
    }


def current_queue(
    db: Session,
    patient_ids: list[str] | None = None,
    priority_level: str | None = None,
    assessment_status: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> list[OperationalPriorityAssessment]:
    """Return current (or filtered historical) assessments in stable urgency order."""
    query = db.query(OperationalPriorityAssessment)
    if patient_ids is not None:
        if not patient_ids:
            return []
        query = query.filter(OperationalPriorityAssessment.patient_id.in_(patient_ids))
    if assessment_status:
        query = query.filter(
            OperationalPriorityAssessment.assessment_status == assessment_status
        )
    else:
        query = query.filter(
            OperationalPriorityAssessment.assessment_status.in_(
                [STATUS_ACTIVE, STATUS_OVERRIDDEN]
            )
        )
    if priority_level:
        query = query.filter(
            OperationalPriorityAssessment.priority_level == priority_level
        )
    rows = query.all()
    if date_from:
        start = _aware(date_from)
        rows = [r for r in rows if _aware(r.assessed_at) >= start]
    if date_to:
        end = _aware(date_to)
        rows = [r for r in rows if _aware(r.assessed_at) <= end]
    rows.sort(
        key=lambda a: (
            PRIORITY_RANK.get(a.priority_level, 99),
            -_aware(a.assessed_at).timestamp() if _aware(a.assessed_at) else 0,
            a.id,
        )
    )
    return rows


def priority_summary(
    db: Session, patient_ids: list[str] | None = None
) -> dict[str, Any]:
    """Counts by priority level plus open operational coordination counts."""
    rows = current_queue(db, patient_ids=patient_ids)
    by_priority = {level: 0 for level in PRIORITY_LEVELS}
    for row in rows:
        if row.priority_level in by_priority:
            by_priority[row.priority_level] += 1

    now = _now()
    reports_q = db.query(MedicalReport).filter(MedicalReport.review_status == "pending")
    follow_q = db.query(FollowUp).filter(FollowUp.status.in_(["pending", "overdue"]))
    overdue_follow_q = follow_q.filter(
        (FollowUp.status == "overdue") | (FollowUp.due_at < now)
    )
    referrals_q = db.query(Referral).filter(Referral.status.in_(["created", "pending"]))
    appointments_q = db.query(Appointment).filter(
        Appointment.appointment_status == "scheduled"
    )
    if patient_ids is not None:
        if not patient_ids:
            return {
                "by_priority": by_priority,
                "total_current": 0,
                "pending_report_reviews": 0,
                "overdue_follow_ups": 0,
                "pending_referrals": 0,
                "coordination_backlog": 0,
            }
        reports_q = reports_q.filter(MedicalReport.patient_id.in_(patient_ids))
        follow_q = follow_q.filter(FollowUp.patient_id.in_(patient_ids))
        overdue_follow_q = overdue_follow_q.filter(FollowUp.patient_id.in_(patient_ids))
        referrals_q = referrals_q.filter(Referral.patient_id.in_(patient_ids))
        appointments_q = appointments_q.filter(Appointment.patient_id.in_(patient_ids))
    pending_reports = reports_q.count()
    pending_followups = follow_q.count()
    overdue_followups = overdue_follow_q.count()
    pending_referrals = referrals_q.count()
    scheduled_appointments = appointments_q.count()
    return {
        "by_priority": by_priority,
        "total_current": len(rows),
        "pending_report_reviews": pending_reports,
        "overdue_follow_ups": overdue_followups,
        "pending_referrals": pending_referrals,
        "coordination_backlog": (
            pending_reports
            + pending_followups
            + pending_referrals
            + scheduled_appointments
        ),
    }
