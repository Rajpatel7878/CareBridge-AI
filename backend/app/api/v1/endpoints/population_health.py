"""Phase 14 admin population health analytics API endpoints.

All routes are admin-only, read-only aggregates. Responses contain counts,
rates, and time buckets only; no patient-level identifiers or clinical content.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models.user import User
from app.services import population_health_service as svc
from app.services.auth_service import record_audit

router = APIRouter(prefix="/admin/population-health", tags=["population-health"])


def _audit_access(
    db: Session,
    user: User,
    endpoint: str,
    metadata: dict | None = None,
) -> None:
    """Record aggregate analytics access without patient-level data."""
    record_audit(
        db,
        action="population_health.viewed",
        actor=user,
        target_type="population_health",
        metadata={"endpoint": endpoint, **(metadata or {})},
    )


@router.get("/summary")
def population_health_summary(
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    data = svc.population_summary(db)
    _audit_access(db, user, "summary")
    return data


@router.get("/trends")
def population_health_trends(
    range_key: str = Query(default="30d", alias="range"),
    date_from: str | None = None,
    date_to: str | None = None,
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    try:
        data = svc.trend_report(
            db,
            range_key=range_key,
            date_from=date_from,
            date_to=date_to,
        )
    except svc.PopulationHealthValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    _audit_access(
        db,
        user,
        "trends",
        {
            "range": range_key,
            "date_from": date_from,
            "date_to": date_to,
        },
    )
    return data


@router.get("/workflows")
def population_health_workflows(
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    data = svc.workflow_distribution(db)
    _audit_access(db, user, "workflows")
    return data


@router.get("/referrals-appointments")
def population_health_referrals_appointments(
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    data = svc.referral_appointment_aggregates(db)
    _audit_access(db, user, "referrals-appointments")
    return data


@router.get("/priority-distribution")
def population_health_priority_distribution(
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    data = svc.operational_priority_distribution(db)
    _audit_access(db, user, "priority-distribution")
    return data


@router.get("/breakdowns")
def population_health_breakdowns(
    dimension: str | None = None,
    user: User = Depends(require_roles("admin")),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    try:
        data = svc.demographic_geographic_breakdowns(db, dimension=dimension)
    except svc.PopulationHealthValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    _audit_access(
        db,
        user,
        "breakdowns",
        {"dimension": dimension} if dimension else {},
    )
    return data
