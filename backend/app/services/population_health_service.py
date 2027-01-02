"""Population health analytics service (Phase 14).

Aggregate operational and population-level service analytics for administrators.
All queries return aggregate counts or rates. No patient-level records, names,
emails, addresses, report text, clinical notes or AI content are returned.

This module does not provide clinical predictions, diagnoses, treatment advice,
or validated health-outcome claims.
"""

from __future__ import annotations

import calendar
from datetime import UTC, date, datetime, time, timedelta
from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.appointment import Appointment
from app.models.doctor_patient_assignment import DoctorPatientAssignment
from app.models.doctor_profile import DoctorProfile
from app.models.doctor_review import DoctorReview
from app.models.follow_up import FollowUp
from app.models.medical_report import MedicalReport
from app.models.operational_priority_assessment import OperationalPriorityAssessment
from app.models.patient_profile import PatientProfile
from app.models.referral import Referral
from app.models.user import User

DEFINITIONS_VERSION = "1.0"
MIN_GROUP_SIZE = 5
MAX_CUSTOM_RANGE_DAYS = 366
RANGE_KEYS = ("7d", "30d", "90d", "12m", "custom")
PRIORITY_LEVELS = ("urgent", "high", "normal", "low")
REFERRAL_STATUSES = (
    "created",
    "pending",
    "accepted",
    "completed",
    "cancelled",
    "rejected",
)
APPOINTMENT_STATUSES = ("scheduled", "completed", "cancelled")
FOLLOW_UP_STATUSES = ("pending", "completed", "overdue")
REPORT_REVIEW_STATUSES = ("pending", "reviewed")

DISCLAIMER = (
    "Population health analytics summarize administrative workflow activity only. "
    "They are not clinical outcomes, diagnosis, prediction, or medical advice."
)
RATE_DEFINITION = (
    "A rate is completed records divided by total records in the same category. "
    "It is null when the denominator is zero. Rates are workflow completion rates, "
    "not clinical outcome rates."
)


class PopulationHealthValidationError(ValueError):
    """Raised for invalid date ranges or filter values."""


def _now() -> datetime:
    return datetime.now(UTC)


def _aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _rate(numerator: int, denominator: int) -> float | None:
    if denominator <= 0:
        return None
    return round(numerator / denominator, 4)


def _count(db: Session, model, *filters) -> int:
    return int(db.query(func.count()).select_from(model).filter(*filters).scalar() or 0)


def _distinct_count(db: Session, column, model, *filters) -> int:
    return int(
        db.query(func.count(func.distinct(column)))
        .select_from(model)
        .filter(*filters)
        .scalar()
        or 0
    )


def _status_counts(
    db: Session, model, column, known_statuses: tuple[str, ...]
) -> dict[str, int]:
    rows = db.query(column, func.count()).group_by(column).all()
    observed = {str(status): int(total) for status, total in rows if status is not None}
    result = {status: observed.pop(status, 0) for status in known_statuses}
    # Preserve unexpected stored statuses rather than silently dropping them.
    for status in sorted(observed):
        result[status] = observed[status]
    return result


def _priority_counts(db: Session) -> dict[str, int]:
    rows = (
        db.query(
            OperationalPriorityAssessment.priority_level,
            func.count(),
        )
        .filter(
            OperationalPriorityAssessment.assessment_status.in_(
                ["active", "overridden"]
            )
        )
        .group_by(OperationalPriorityAssessment.priority_level)
        .all()
    )
    observed = {str(level): int(total) for level, total in rows if level is not None}
    result = {level: observed.pop(level, 0) for level in PRIORITY_LEVELS}
    for level in sorted(observed):
        result[level] = observed[level]
    return result


def _overdue_follow_up_filter(now: datetime):
    return FollowUp.status.in_(["pending", "overdue"]) & (
        (FollowUp.status == "overdue") | (FollowUp.due_at < now)
    )


def population_summary(db: Session, now: datetime | None = None) -> dict[str, Any]:
    """Current snapshot of population and operational workflow metrics."""
    now = _aware(now) or _now()

    total_patients = _count(db, PatientProfile)
    active_patients = int(
        db.query(func.count(PatientProfile.id))
        .select_from(PatientProfile)
        .join(User, PatientProfile.user_id == User.id)
        .filter(User.status == "active")
        .scalar()
        or 0
    )
    inactive_patients = max(0, total_patients - active_patients)

    verified_doctors = _count(
        db,
        DoctorProfile,
        DoctorProfile.verification_status == "verified",
    )
    assigned_patients = _distinct_count(
        db,
        DoctorPatientAssignment.patient_id,
        DoctorPatientAssignment,
        DoctorPatientAssignment.status == "active",
    )
    unassigned_patients = max(0, total_patients - assigned_patients)

    reports_total = _count(db, MedicalReport)
    reports_pending = _count(
        db, MedicalReport, MedicalReport.review_status == "pending"
    )
    reports_reviewed = _count(
        db, MedicalReport, MedicalReport.review_status == "reviewed"
    )
    patients_with_reports = _distinct_count(db, MedicalReport.patient_id, MedicalReport)

    referrals_total = _count(db, Referral)
    referrals_pending = _count(
        db, Referral, Referral.status.in_(["created", "pending"])
    )
    referrals_completed = _count(db, Referral, Referral.status == "completed")

    appointments_total = _count(db, Appointment)
    appointments_pending = _count(
        db, Appointment, Appointment.appointment_status == "scheduled"
    )
    appointments_completed = _count(
        db, Appointment, Appointment.appointment_status == "completed"
    )

    follow_ups_total = _count(db, FollowUp)
    follow_ups_overdue = _count(db, FollowUp, _overdue_follow_up_filter(now))
    follow_ups_completed = _count(db, FollowUp, FollowUp.status == "completed")

    by_priority = _priority_counts(db)
    assessed_patients = sum(by_priority.values())
    unassessed_patients = max(0, total_patients - assessed_patients)

    return {
        "generated_at": now.isoformat(),
        "definitions_version": DEFINITIONS_VERSION,
        "not_clinical": True,
        "disclaimer": DISCLAIMER,
        "patients": {
            "total": total_patients,
            "active": active_patients,
            "inactive": inactive_patients,
            "assigned": assigned_patients,
            "unassigned": unassigned_patients,
        },
        "doctors": {"verified": verified_doctors},
        "reports": {
            "total": reports_total,
            "pending_review": reports_pending,
            "reviewed": reports_reviewed,
        },
        "referrals": {
            "total": referrals_total,
            "pending": referrals_pending,
            "completed": referrals_completed,
        },
        "appointments": {
            "total": appointments_total,
            "pending": appointments_pending,
            "completed": appointments_completed,
        },
        "follow_ups": {
            "total": follow_ups_total,
            "overdue": follow_ups_overdue,
            "completed": follow_ups_completed,
        },
        "operational_priority": {
            "assessed_patients": assessed_patients,
            "unassessed_patients": unassessed_patients,
            "by_priority": by_priority,
        },
        "engagement": {
            "patients_with_reports": patients_with_reports,
            "patient_report_engagement_rate": _rate(
                patients_with_reports, total_patients
            ),
            "report_review_completion_rate": _rate(reports_reviewed, reports_total),
            "referral_completion_rate": _rate(referrals_completed, referrals_total),
            "appointment_completion_rate": _rate(
                appointments_completed, appointments_total
            ),
            "follow_up_completion_rate": _rate(follow_ups_completed, follow_ups_total),
        },
    }


def workflow_distribution(db: Session, now: datetime | None = None) -> dict[str, Any]:
    """Current status distributions and open operational workload counts."""
    now = _aware(now) or _now()

    report_by_status = _status_counts(
        db, MedicalReport, MedicalReport.review_status, REPORT_REVIEW_STATUSES
    )
    referral_by_status = _status_counts(
        db, Referral, Referral.status, REFERRAL_STATUSES
    )
    appointment_by_status = _status_counts(
        db, Appointment, Appointment.appointment_status, APPOINTMENT_STATUSES
    )
    follow_up_by_status = _status_counts(
        db, FollowUp, FollowUp.status, FOLLOW_UP_STATUSES
    )

    pending_reports = _count(
        db, MedicalReport, MedicalReport.review_status == "pending"
    )
    overdue_follow_ups = _count(db, FollowUp, _overdue_follow_up_filter(now))
    pending_referrals = _count(
        db, Referral, Referral.status.in_(["created", "pending"])
    )
    scheduled_appointments = _count(
        db, Appointment, Appointment.appointment_status == "scheduled"
    )

    return {
        "generated_at": now.isoformat(),
        "definitions_version": DEFINITIONS_VERSION,
        "not_clinical": True,
        "disclaimer": DISCLAIMER,
        "reports": {
            "total": sum(report_by_status.values()),
            "by_status": report_by_status,
        },
        "referrals": {
            "total": sum(referral_by_status.values()),
            "by_status": referral_by_status,
        },
        "appointments": {
            "total": sum(appointment_by_status.values()),
            "by_status": appointment_by_status,
        },
        "follow_ups": {
            "total": sum(follow_up_by_status.values()),
            "by_status": follow_up_by_status,
        },
        "operational_workload": {
            "pending_report_reviews": pending_reports,
            "overdue_follow_ups": overdue_follow_ups,
            "pending_referrals": pending_referrals,
            "scheduled_appointments": scheduled_appointments,
            "total_open": (
                pending_reports
                + overdue_follow_ups
                + pending_referrals
                + scheduled_appointments
            ),
        },
    }


def referral_appointment_aggregates(
    db: Session, now: datetime | None = None
) -> dict[str, Any]:
    """Aggregate referral and appointment counts plus completion rates."""
    now = _aware(now) or _now()
    referral_status = _status_counts(db, Referral, Referral.status, REFERRAL_STATUSES)
    appointment_status = _status_counts(
        db, Appointment, Appointment.appointment_status, APPOINTMENT_STATUSES
    )

    referral_total = sum(referral_status.values())
    referral_pending = referral_status.get("created", 0) + referral_status.get(
        "pending", 0
    )
    referral_completed = referral_status.get("completed", 0)
    referral_cancelled = referral_status.get("cancelled", 0)

    appointment_total = sum(appointment_status.values())
    appointment_pending = appointment_status.get("scheduled", 0)
    appointment_completed = appointment_status.get("completed", 0)
    appointment_cancelled = appointment_status.get("cancelled", 0)

    return {
        "generated_at": now.isoformat(),
        "definitions_version": DEFINITIONS_VERSION,
        "not_clinical": True,
        "disclaimer": DISCLAIMER,
        "rate_definition": RATE_DEFINITION,
        "referrals": {
            "total": referral_total,
            "pending": referral_pending,
            "completed": referral_completed,
            "cancelled": referral_cancelled,
            "completion_rate": _rate(referral_completed, referral_total),
            "by_status": referral_status,
        },
        "appointments": {
            "total": appointment_total,
            "pending": appointment_pending,
            "completed": appointment_completed,
            "cancelled": appointment_cancelled,
            "completion_rate": _rate(appointment_completed, appointment_total),
            "by_status": appointment_status,
        },
    }


def operational_priority_distribution(
    db: Session, now: datetime | None = None
) -> dict[str, Any]:
    """Current operational priority distribution for all assessed patients."""
    now = _aware(now) or _now()
    total_patients = _count(db, PatientProfile)
    by_priority = _priority_counts(db)
    assessed = sum(by_priority.values())
    return {
        "generated_at": now.isoformat(),
        "definitions_version": DEFINITIONS_VERSION,
        "not_clinical": True,
        "disclaimer": DISCLAIMER,
        "total_patients": total_patients,
        "assessed_patients": assessed,
        "unassessed_patients": max(0, total_patients - assessed),
        "by_priority": by_priority,
    }


def suppress_small_groups(
    groups: list[dict[str, Any]], min_group_size: int = MIN_GROUP_SIZE
) -> dict[str, Any]:
    """Suppress small groups for sensitive breakdowns.

    Groups below the threshold are hidden. If their combined size reaches the
    threshold, they become one combined ``other_small_groups`` entry. If the
    combined size is below the threshold, no combined count is returned.
    """
    visible: list[dict[str, Any]] = []
    suppressed_group_count = 0
    suppressed_total = 0
    for group in groups:
        count = int(group.get("count", 0))
        if count <= 0:
            continue
        if count >= min_group_size:
            visible.append({"label": str(group.get("label", "")), "count": count})
        else:
            suppressed_group_count += 1
            suppressed_total += count
    if suppressed_total >= min_group_size:
        visible.append(
            {
                "label": "other_small_groups",
                "count": suppressed_total,
                "combined": True,
            }
        )
    return {
        "groups": visible,
        "suppressed_group_count": suppressed_group_count,
        "min_group_size": min_group_size,
    }


def demographic_geographic_breakdowns(
    db: Session, dimension: str | None = None
) -> dict[str, Any]:
    """Return unavailable breakdown status; no reliable approved fields exist."""
    if dimension is not None and dimension not in ("demographic", "geographic"):
        raise PopulationHealthValidationError("Invalid breakdown dimension")
    return {
        "available": False,
        "dimensions": [],
        "groups": [],
        "suppressed_group_count": 0,
        "minimum_group_size": MIN_GROUP_SIZE,
        "reason": (
            "Reliable approved demographic and geographic fields are not available. "
            "Free-text address and contact fields are not used for analytics."
        ),
        "known_limitations": [
            "No structured age, sex, gender, race, ethnicity, or diagnosis fields exist.",
            (
                "Patient address is optional free text and is not reliable or approved "
                "for geographic grouping."
            ),
            "Small groups are never reported below the minimum group size.",
        ],
        "not_clinical": True,
        "disclaimer": DISCLAIMER,
    }


def _add_months(value: date, months: int) -> date:
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def _month_start(value: date) -> date:
    return date(value.year, value.month, 1)


def _parse_iso_datetime(value: str, *, end_of_day: bool, field_name: str) -> datetime:
    clean = value.strip()
    if not clean:
        raise PopulationHealthValidationError(f"{field_name} is required")
    try:
        if len(clean) == 10:
            parsed_date = date.fromisoformat(clean)
            if end_of_day:
                return datetime.combine(parsed_date, time.max, tzinfo=UTC)
            return datetime.combine(parsed_date, time.min, tzinfo=UTC)
        parsed = datetime.fromisoformat(clean)
    except ValueError as exc:
        raise PopulationHealthValidationError(f"Invalid {field_name}") from exc
    return _aware(parsed)


def _build_buckets(
    start: datetime, end: datetime, interval: str
) -> list[dict[str, Any]]:
    buckets: list[dict[str, Any]] = []
    if interval == "month":
        cursor = _month_start(start.date())
        last = _month_start(end.date())
        while cursor <= last:
            next_month = _add_months(cursor, 1)
            bucket_start = datetime.combine(cursor, time.min, tzinfo=UTC)
            bucket_end = datetime.combine(
                next_month - timedelta(days=1), time.max, tzinfo=UTC
            )
            buckets.append(
                {
                    "key": cursor.isoformat(),
                    "label": cursor.strftime("%Y-%m"),
                    "start": max(bucket_start, start).isoformat(),
                    "end": min(bucket_end, end).isoformat(),
                }
            )
            cursor = next_month
        return buckets
    cursor_date = start.date()
    last_date = end.date()
    while cursor_date <= last_date:
        bucket_start = datetime.combine(cursor_date, time.min, tzinfo=UTC)
        bucket_end = datetime.combine(cursor_date, time.max, tzinfo=UTC)
        buckets.append(
            {
                "key": cursor_date.isoformat(),
                "label": cursor_date.isoformat(),
                "start": max(bucket_start, start).isoformat(),
                "end": min(bucket_end, end).isoformat(),
            }
        )
        cursor_date += timedelta(days=1)
    return buckets


def resolve_trend_range(
    range_key: str | None,
    date_from: str | None,
    date_to: str | None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Validate range filters and return start/end/interval/buckets."""
    now = _aware(now) or _now()
    key = (range_key or "30d").strip().lower()
    if key not in RANGE_KEYS:
        raise PopulationHealthValidationError("Invalid range")
    if key == "custom":
        if not date_from or not date_to:
            raise PopulationHealthValidationError(
                "date_from and date_to are required for custom range"
            )
        start = _parse_iso_datetime(date_from, end_of_day=False, field_name="date_from")
        end = _parse_iso_datetime(date_to, end_of_day=True, field_name="date_to")
        if start > end:
            raise PopulationHealthValidationError(
                "date_from must be before or equal to date_to"
            )
        today = now.date()
        if start.date() > today or end.date() > today:
            raise PopulationHealthValidationError(
                "Custom range cannot be in the future"
            )
        if end - start > timedelta(days=MAX_CUSTOM_RANGE_DAYS):
            raise PopulationHealthValidationError(
                f"Custom range cannot exceed {MAX_CUSTOM_RANGE_DAYS} days"
            )
        span_days = (end.date() - start.date()).days
        interval = "day" if span_days <= 90 else "month"
    else:
        if date_from or date_to:
            raise PopulationHealthValidationError(
                "date_from and date_to are only allowed with custom range"
            )
        end = now
        today = now.date()
        if key == "7d":
            start_date = today - timedelta(days=6)
            start = datetime.combine(start_date, time.min, tzinfo=UTC)
            interval = "day"
        elif key == "30d":
            start_date = today - timedelta(days=29)
            start = datetime.combine(start_date, time.min, tzinfo=UTC)
            interval = "day"
        elif key == "90d":
            start_date = today - timedelta(days=89)
            start = datetime.combine(start_date, time.min, tzinfo=UTC)
            interval = "day"
        else:  # 12m
            start_date = _add_months(_month_start(today), -11)
            start = datetime.combine(start_date, time.min, tzinfo=UTC)
            interval = "month"

    buckets = _build_buckets(start, end, interval)
    return {
        "key": key,
        "start": start,
        "end": end,
        "interval": interval,
        "buckets": buckets,
    }


def _day_expression(db: Session, column):
    dialect = db.get_bind().dialect.name if db.get_bind() is not None else "sqlite"
    if dialect == "postgresql":
        return func.to_char(column, "YYYY-MM-DD")
    return func.strftime("%Y-%m-%d", column)


def _daily_counts(
    db: Session,
    model,
    column,
    start: datetime,
    end: datetime,
    *,
    filters: list[Any] | None = None,
    distinct_column=None,
) -> dict[str, int]:
    day_expr = _day_expression(db, column)
    value_expr = (
        func.count(func.distinct(distinct_column))
        if distinct_column is not None
        else func.count()
    )
    query = (
        db.query(day_expr.label("day"), value_expr.label("total"))
        .select_from(model)
        .filter(column >= start, column <= end)
    )
    if filters:
        query = query.filter(*filters)
    rows = query.group_by(day_expr).all()
    return {str(day): int(total or 0) for day, total in rows if day}


def _bucket_values(
    daily: dict[str, int], buckets: list[dict[str, Any]], interval: str
) -> list[int]:
    values = {bucket["key"]: 0 for bucket in buckets}
    for day, total in daily.items():
        key = day if interval == "day" else f"{day[:7]}-01"
        if key in values:
            values[key] += total
    return [values[bucket["key"]] for bucket in buckets]


def trend_report(
    db: Session,
    *,
    range_key: str | None = "30d",
    date_from: str | None = None,
    date_to: str | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Time-bucketed activity trends from stored timestamps only."""
    now = _aware(now) or _now()
    resolved = resolve_trend_range(range_key, date_from, date_to, now=now)
    start = resolved["start"]
    end = resolved["end"]
    interval = resolved["interval"]
    buckets = resolved["buckets"]

    patient_registrations_daily = _daily_counts(
        db, PatientProfile, PatientProfile.created_at, start, end
    )
    report_uploads_daily = _daily_counts(
        db, MedicalReport, MedicalReport.uploaded_at, start, end
    )
    reports_reviewed_daily = _daily_counts(
        db,
        DoctorReview,
        DoctorReview.reviewed_at,
        start,
        end,
        filters=[
            DoctorReview.reviewed_at.isnot(None),
            DoctorReview.review_status == "reviewed",
        ],
        distinct_column=DoctorReview.report_id,
    )
    referral_created_daily = _daily_counts(
        db, Referral, Referral.created_at, start, end
    )
    referral_completed_daily = _daily_counts(
        db,
        Referral,
        Referral.completed_at,
        start,
        end,
        filters=[
            Referral.completed_at.isnot(None),
            Referral.status == "completed",
        ],
    )
    appointment_activity_daily = _daily_counts(
        db, Appointment, Appointment.scheduled_at, start, end
    )
    followup_created_daily = _daily_counts(
        db, FollowUp, FollowUp.created_at, start, end
    )
    followup_completed_daily = _daily_counts(
        db,
        FollowUp,
        FollowUp.completed_at,
        start,
        end,
        filters=[
            FollowUp.completed_at.isnot(None),
            FollowUp.status == "completed",
        ],
    )

    series = {
        "patient_registrations": _bucket_values(
            patient_registrations_daily, buckets, interval
        ),
        "report_uploads": _bucket_values(report_uploads_daily, buckets, interval),
        "reports_reviewed": _bucket_values(reports_reviewed_daily, buckets, interval),
        "referral_created": _bucket_values(referral_created_daily, buckets, interval),
        "referral_completed": _bucket_values(
            referral_completed_daily, buckets, interval
        ),
        "appointment_activity": _bucket_values(
            appointment_activity_daily, buckets, interval
        ),
        "followup_completed": _bucket_values(
            followup_completed_daily, buckets, interval
        ),
    }
    workload_daily: dict[str, int] = {}
    for daily in (
        report_uploads_daily,
        referral_created_daily,
        followup_created_daily,
        appointment_activity_daily,
    ):
        for day, total in daily.items():
            workload_daily[day] = workload_daily.get(day, 0) + total
    series["operational_workload"] = _bucket_values(workload_daily, buckets, interval)

    return {
        "generated_at": now.isoformat(),
        "definitions_version": DEFINITIONS_VERSION,
        "not_clinical": True,
        "disclaimer": DISCLAIMER,
        "range": {
            "key": resolved["key"],
            "start": start.isoformat(),
            "end": end.isoformat(),
            "date_from": start.date().isoformat(),
            "date_to": end.date().isoformat(),
            "interval": interval,
            "buckets": buckets,
        },
        "series": series,
        "totals": {key: sum(values) for key, values in series.items()},
        "workload_definition": (
            "Operational workload counts new workflow items added in each bucket: "
            "reports uploaded, referrals created, follow-ups created, and "
            "appointments scheduled."
        ),
    }
