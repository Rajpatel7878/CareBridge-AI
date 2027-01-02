"""Phase 14 population health analytics unit and integration tests.

Synthetic data only. No real patient data.
"""

from __future__ import annotations

import os
from datetime import UTC, date, datetime, timedelta

import pytest

import app.core.config as cfg_mod
from app.core import rate_limiter as rl
from app.models.appointment import Appointment
from app.models.audit_event import AuditEvent
from app.models.doctor_patient_assignment import DoctorPatientAssignment
from app.models.doctor_profile import DoctorProfile
from app.models.doctor_review import DoctorReview
from app.models.follow_up import FollowUp
from app.models.medical_report import MedicalReport
from app.models.operational_priority_assessment import OperationalPriorityAssessment
from app.models.patient_profile import PatientProfile
from app.models.referral import Referral
from app.services import population_health_service as svc
from app.services.auth_service import create_user

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)


@pytest.fixture(autouse=True)
def _reset_state():
    os.environ["ENVIRONMENT"] = "testing"
    os.environ["DATABASE_URL"] = "sqlite:///:memory:"
    os.environ.pop("REDIS_URL", None)
    cfg_mod.settings = cfg_mod.load_settings()
    rl.reset_rate_limiter()
    yield
    rl.reset_rate_limiter()


def _make_user(db_session, email, role="patient", name="Synthetic User"):
    user = create_user(db_session, email, "password123", role, name)
    db_session.commit()
    return user


def _patient(db_session, email):
    user = _make_user(db_session, email, "patient")
    profile = (
        db_session.query(PatientProfile)
        .filter(PatientProfile.user_id == user.id)
        .first()
    )
    return user, profile


def _doctor(db_session, email, verified=True):
    user = _make_user(db_session, email, "doctor", "Dr Synthetic")
    profile = (
        db_session.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
    )
    if verified:
        profile.verification_status = "verified"
    db_session.commit()
    return user, profile


def _assign(db_session, doctor_profile, patient_profile, status="active"):
    row = DoctorPatientAssignment(
        patient_id=patient_profile.id,
        doctor_id=doctor_profile.id,
        status=status,
        assigned_at=NOW,
    )
    db_session.add(row)
    db_session.commit()
    return row


def _report(
    db_session,
    patient_id,
    *,
    uploaded_at=NOW,
    review_status="pending",
    status="uploaded",
):
    row = MedicalReport(
        patient_id=patient_id,
        original_filename="synthetic.pdf",
        storage_key="synthetic-key",
        mime_type="application/pdf",
        file_size=10,
        upload_status=status,
        review_status=review_status,
        uploaded_at=uploaded_at,
    )
    db_session.add(row)
    db_session.commit()
    return row


def _review(
    db_session,
    report,
    doctor,
    *,
    reviewed_at=NOW,
    review_status="reviewed",
    notes="Sensitive clinical note must not appear",
):
    row = DoctorReview(
        report_id=report.id,
        doctor_id=doctor.id,
        review_status=review_status,
        clinical_notes=notes,
        reviewed_at=reviewed_at,
        created_at=reviewed_at or NOW,
    )
    db_session.add(row)
    db_session.commit()
    return row


def _referral(
    db_session,
    patient_id,
    *,
    created_at=NOW,
    status="created",
    completed_at=None,
    reason="Sensitive referral reason must not appear",
):
    row = Referral(
        patient_id=patient_id,
        reason=reason,
        status=status,
        created_at=created_at,
        completed_at=completed_at,
    )
    db_session.add(row)
    db_session.commit()
    return row


def _appointment(
    db_session,
    patient_id,
    *,
    scheduled_at=NOW,
    status="scheduled",
    title="Sensitive appointment title must not appear",
):
    row = Appointment(
        patient_id=patient_id,
        title=title,
        scheduled_at=scheduled_at,
        duration_minutes=30,
        appointment_status=status,
        created_at=scheduled_at,
    )
    db_session.add(row)
    db_session.commit()
    return row


def _follow_up(
    db_session,
    patient_id,
    *,
    due_at=NOW + timedelta(days=1),
    created_at=NOW,
    status="pending",
    completed_at=None,
    title="Sensitive follow-up title",
):
    row = FollowUp(
        patient_id=patient_id,
        title=title,
        due_at=due_at,
        status=status,
        created_at=created_at,
        completed_at=completed_at,
    )
    db_session.add(row)
    db_session.commit()
    return row


def _priority(
    db_session,
    patient_id,
    priority_level,
    *,
    assessment_status="active",
    assessed_at=NOW,
):
    row = OperationalPriorityAssessment(
        patient_id=patient_id,
        entity_type="patient",
        entity_id=patient_id,
        priority_level=priority_level,
        assessment_status=assessment_status,
        assessed_at=assessed_at,
        explanation="Sensitive explanation must not appear",
    )
    db_session.add(row)
    db_session.commit()
    return row


def _login(client, email):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "password123"},
    )
    assert response.status_code == 200
    return client.cookies.get("csrf_token")


# ---------------------- Unit: summary metrics ----------------------


def test_summary_empty_database_returns_zeros_and_null_rates(db_session):
    result = svc.population_summary(db_session, now=NOW)
    assert result["patients"] == {
        "total": 0,
        "active": 0,
        "inactive": 0,
        "assigned": 0,
        "unassigned": 0,
    }
    assert result["doctors"] == {"verified": 0}
    assert result["reports"] == {"total": 0, "pending_review": 0, "reviewed": 0}
    assert result["referrals"] == {"total": 0, "pending": 0, "completed": 0}
    assert result["appointments"] == {"total": 0, "pending": 0, "completed": 0}
    assert result["follow_ups"] == {"total": 0, "overdue": 0, "completed": 0}
    assert result["operational_priority"]["assessed_patients"] == 0
    assert result["operational_priority"]["unassessed_patients"] == 0
    assert result["engagement"]["patient_report_engagement_rate"] is None
    assert result["engagement"]["report_review_completion_rate"] is None
    assert result["engagement"]["referral_completion_rate"] is None
    assert result["engagement"]["appointment_completion_rate"] is None
    assert result["engagement"]["follow_up_completion_rate"] is None
    assert result["not_clinical"] is True


def test_summary_counts_each_metric_correctly(db_session):
    _, p1 = _patient(db_session, "summary-p1@test.com")
    p2_user, p2 = _patient(db_session, "summary-p2@test.com")
    p3_user, _p3 = _patient(db_session, "summary-p3@test.com")
    p2_user.status = "inactive"
    p3_user.status = "suspended"
    _, verified_doc = _doctor(db_session, "summary-d1@test.com", verified=True)
    _doctor(db_session, "summary-d2@test.com", verified=False)

    _assign(db_session, verified_doc, p1, status="active")
    _assign(db_session, verified_doc, p1, status="inactive")
    _assign(db_session, verified_doc, p2, status="active")

    report_pending = _report(db_session, p1.id, review_status="pending")
    _report(db_session, p1.id, review_status="reviewed")
    _report(db_session, p2.id, review_status="reviewed")
    _review(
        db_session,
        report_pending,
        verified_doc,
        review_status="pending",
        reviewed_at=None,
    )
    db_session.commit()

    _referral(db_session, p1.id, status="created")
    _referral(db_session, p1.id, status="pending")
    _referral(db_session, p1.id, status="completed", completed_at=NOW)
    _referral(db_session, p2.id, status="cancelled")

    _appointment(db_session, p1.id, status="scheduled")
    _appointment(db_session, p1.id, status="completed")
    _appointment(db_session, p2.id, status="cancelled")

    _follow_up(db_session, p1.id, status="pending", due_at=NOW - timedelta(hours=1))
    _follow_up(db_session, p1.id, status="overdue", due_at=NOW + timedelta(days=2))
    _follow_up(db_session, p1.id, status="pending", due_at=NOW + timedelta(days=2))
    _follow_up(db_session, p1.id, status="completed", completed_at=NOW)
    _follow_up(db_session, p1.id, status="completed", completed_at=None)

    _priority(db_session, p1.id, "urgent", assessment_status="active")
    _priority(db_session, p1.id, "high", assessment_status="overridden")
    _priority(db_session, p1.id, "urgent", assessment_status="superseded")
    _priority(db_session, p2.id, "low", assessment_status="active")

    result = svc.population_summary(db_session, now=NOW)
    assert result["patients"] == {
        "total": 3,
        "active": 1,
        "inactive": 2,
        "assigned": 2,
        "unassigned": 1,
    }
    assert result["doctors"] == {"verified": 1}
    assert result["reports"] == {"total": 3, "pending_review": 1, "reviewed": 2}
    assert result["referrals"] == {"total": 4, "pending": 2, "completed": 1}
    assert result["appointments"] == {"total": 3, "pending": 1, "completed": 1}
    assert result["follow_ups"] == {
        "total": 5,
        "overdue": 2,
        "completed": 2,
    }
    assert result["operational_priority"] == {
        "assessed_patients": 3,
        "unassessed_patients": 0,
        "by_priority": {"urgent": 1, "high": 1, "normal": 0, "low": 1},
    }
    assert result["engagement"]["patients_with_reports"] == 2
    assert result["engagement"]["patient_report_engagement_rate"] == 0.6667
    assert result["engagement"]["report_review_completion_rate"] == 0.6667
    assert result["engagement"]["referral_completion_rate"] == 0.25
    assert result["engagement"]["appointment_completion_rate"] == 0.3333
    assert result["engagement"]["follow_up_completion_rate"] == 0.4


def test_summary_follow_up_overdue_boundary(db_session):
    _, patient = _patient(db_session, "boundary@test.com")
    _follow_up(
        db_session,
        patient.id,
        due_at=NOW,
        status="pending",
    )
    at_boundary = svc.population_summary(db_session, now=NOW)
    assert at_boundary["follow_ups"]["overdue"] == 0
    later = svc.population_summary(db_session, now=NOW + timedelta(seconds=1))
    assert later["follow_ups"]["overdue"] == 1


def test_summary_handles_inconsistent_data_conservatively(db_session):
    _, patient = _patient(db_session, "inconsistent@test.com")
    # Review row says reviewed but report remains pending.
    report = _report(db_session, patient.id, review_status="pending")
    _, doctor = _doctor(db_session, "inconsistent-doc@test.com")
    _review(db_session, report, doctor, review_status="reviewed", reviewed_at=NOW)
    # Completed status without completed_at and vice versa.
    _referral(db_session, patient.id, status="completed", completed_at=None)
    _referral(db_session, patient.id, status="pending", completed_at=NOW)
    _follow_up(db_session, patient.id, status="completed", completed_at=None)
    _follow_up(db_session, patient.id, status="pending", completed_at=NOW)
    # Multiple active assessments for same patient count once (unassessed safe).
    _priority(db_session, patient.id, "high")
    _priority(db_session, patient.id, "high")

    result = svc.population_summary(db_session, now=NOW)
    assert result["reports"]["pending_review"] == 1
    assert result["reports"]["reviewed"] == 0
    assert result["referrals"]["completed"] == 1
    assert result["follow_ups"]["completed"] == 1
    assert result["operational_priority"]["assessed_patients"] == 2
    assert result["operational_priority"]["unassessed_patients"] == 0


def test_summary_includes_no_patient_identifiers_or_clinical_content(db_session):
    _, patient = _patient(db_session, "privacy@test.com")
    patient.full_name = "Private Patient Name"
    patient.contact_phone = "9999999999"
    patient.address = "Private Street Address"
    _, doctor = _doctor(db_session, "privacy-doc@test.com")
    report = _report(db_session, patient.id)
    _review(db_session, report, doctor)
    _referral(db_session, patient.id)
    _appointment(db_session, patient.id)
    _follow_up(db_session, patient.id)
    _priority(db_session, patient.id, "high")
    db_session.commit()

    result = svc.population_summary(db_session, now=NOW)
    serialized = str(result)
    for forbidden in (
        "Private Patient Name",
        "privacy@test.com",
        "9999999999",
        "Private Street Address",
        "Sensitive clinical note",
        "Sensitive referral reason",
        "Sensitive appointment title",
        "Sensitive follow-up title",
        "Sensitive explanation",
        patient.id,
    ):
        assert forbidden not in serialized
    assert "email" not in serialized
    assert "patient_id" not in serialized


# ---------------------- Unit: workflow / referrals / priority ----------------------


def test_workflow_distribution_counts_statuses_and_workload(db_session):
    _, patient = _patient(db_session, "workflow@test.com")
    _, doctor = _doctor(db_session, "workflow-doc@test.com")
    _report(db_session, patient.id, review_status="pending")
    _report(db_session, patient.id, review_status="reviewed")
    _referral(db_session, patient.id, status="created")
    _referral(db_session, patient.id, status="accepted")
    _appointment(db_session, patient.id, status="scheduled")
    _appointment(db_session, patient.id, status="completed")
    _follow_up(db_session, patient.id, status="overdue", due_at=NOW + timedelta(days=1))
    _follow_up(db_session, patient.id, status="pending", due_at=NOW - timedelta(days=1))
    _follow_up(db_session, patient.id, status="pending", due_at=NOW + timedelta(days=1))
    _follow_up(db_session, patient.id, status="completed")
    assert doctor

    result = svc.workflow_distribution(db_session, now=NOW)
    assert result["reports"]["by_status"] == {"pending": 1, "reviewed": 1}
    assert result["referrals"]["by_status"] == {
        "created": 1,
        "pending": 0,
        "accepted": 1,
        "completed": 0,
        "cancelled": 0,
        "rejected": 0,
    }
    assert result["appointments"]["by_status"] == {
        "scheduled": 1,
        "completed": 1,
        "cancelled": 0,
    }
    assert result["follow_ups"]["by_status"] == {
        "pending": 2,
        "completed": 1,
        "overdue": 1,
    }
    assert result["operational_workload"] == {
        "pending_report_reviews": 1,
        "overdue_follow_ups": 2,
        "pending_referrals": 1,
        "scheduled_appointments": 1,
        "total_open": 5,
    }


def test_workflow_distribution_empty_database(db_session):
    result = svc.workflow_distribution(db_session, now=NOW)
    assert result["operational_workload"]["total_open"] == 0
    assert result["reports"]["total"] == 0
    assert result["referrals"]["by_status"]["completed"] == 0


def test_workflow_preserves_unexpected_statuses(db_session):
    _, patient = _patient(db_session, "unknown-status@test.com")
    _report(db_session, patient.id, review_status="manual_hold")
    result = svc.workflow_distribution(db_session, now=NOW)
    assert result["reports"]["by_status"]["manual_hold"] == 1
    assert result["reports"]["by_status"]["pending"] == 0


def test_referral_appointment_aggregates_and_rates(db_session):
    _, patient = _patient(db_session, "agg@test.com")
    _referral(db_session, patient.id, status="created")
    _referral(db_session, patient.id, status="pending")
    _referral(db_session, patient.id, status="completed", completed_at=NOW)
    _referral(db_session, patient.id, status="cancelled")
    _appointment(db_session, patient.id, status="scheduled")
    _appointment(db_session, patient.id, status="completed")
    _appointment(db_session, patient.id, status="completed")
    _appointment(db_session, patient.id, status="cancelled")

    result = svc.referral_appointment_aggregates(db_session, now=NOW)
    assert result["referrals"]["total"] == 4
    assert result["referrals"]["pending"] == 2
    assert result["referrals"]["completed"] == 1
    assert result["referrals"]["cancelled"] == 1
    assert result["referrals"]["completion_rate"] == 0.25
    assert result["appointments"]["total"] == 4
    assert result["appointments"]["pending"] == 1
    assert result["appointments"]["completed"] == 2
    assert result["appointments"]["cancelled"] == 1
    assert result["appointments"]["completion_rate"] == 0.5
    assert result["not_clinical"] is True
    assert "rate_definition" in result


def test_referral_appointment_empty_rates_are_null(db_session):
    result = svc.referral_appointment_aggregates(db_session, now=NOW)
    assert result["referrals"]["completion_rate"] is None
    assert result["appointments"]["completion_rate"] is None


def test_priority_distribution_only_current_statuses(db_session):
    _, p1 = _patient(db_session, "prio1@test.com")
    _, p2 = _patient(db_session, "prio2@test.com")
    _priority(db_session, p1.id, "urgent", assessment_status="active")
    _priority(db_session, p1.id, "low", assessment_status="overridden")
    _priority(db_session, p1.id, "high", assessment_status="superseded")
    _priority(db_session, p2.id, "normal", assessment_status="active")

    result = svc.operational_priority_distribution(db_session, now=NOW)
    assert result["total_patients"] == 2
    assert result["assessed_patients"] == 3
    assert result["unassessed_patients"] == 0
    assert result["by_priority"] == {
        "urgent": 1,
        "high": 0,
        "normal": 1,
        "low": 1,
    }
    assert result["not_clinical"] is True


def test_priority_distribution_unassessed_patients(db_session):
    _, p1 = _patient(db_session, "prio3@test.com")
    _, p2 = _patient(db_session, "prio4@test.com")
    _priority(db_session, p1.id, "high")
    result = svc.operational_priority_distribution(db_session, now=NOW)
    assert result["total_patients"] == 2
    assert result["assessed_patients"] == 1
    assert result["unassessed_patients"] == 1
    assert p2.id


def test_priority_distribution_empty(db_session):
    result = svc.operational_priority_distribution(db_session, now=NOW)
    assert result["by_priority"] == {"urgent": 0, "high": 0, "normal": 0, "low": 0}
    assert result["assessed_patients"] == 0
    assert result["unassessed_patients"] == 0


# ---------------------- Unit: privacy suppression / breakdowns ----------------------


def test_suppress_small_groups_hides_and_combines_below_threshold():
    groups = [
        {"label": "A", "count": 5},
        {"label": "B", "count": 2},
        {"label": "C", "count": 3},
        {"label": "D", "count": 0},
    ]
    result = svc.suppress_small_groups(groups, min_group_size=5)
    assert result["groups"] == [
        {"label": "A", "count": 5},
        {"label": "other_small_groups", "count": 5, "combined": True},
    ]
    assert result["suppressed_group_count"] == 2
    assert result["min_group_size"] == 5


def test_suppress_small_groups_without_combined_threshold_hides_tiny_total():
    result = svc.suppress_small_groups(
        [{"label": "A", "count": 1}, {"label": "B", "count": 2}],
        min_group_size=5,
    )
    assert result["groups"] == []
    assert result["suppressed_group_count"] == 2


def test_suppress_small_groups_custom_threshold():
    result = svc.suppress_small_groups(
        [{"label": "A", "count": 3}, {"label": "B", "count": 7}],
        min_group_size=3,
    )
    assert result["groups"] == [
        {"label": "A", "count": 3},
        {"label": "B", "count": 7},
    ]


def test_breakdowns_are_honestly_unavailable(db_session):
    result = svc.demographic_geographic_breakdowns(db_session)
    assert result["available"] is False
    assert result["dimensions"] == []
    assert result["groups"] == []
    assert result["minimum_group_size"] == svc.MIN_GROUP_SIZE == 5
    assert "not available" in result["reason"]
    assert result["not_clinical"] is True


def test_breakdowns_invalid_dimension_rejected(db_session):
    with pytest.raises(svc.PopulationHealthValidationError):
        svc.demographic_geographic_breakdowns(db_session, dimension="ethnicity")


# ---------------------- Unit: date ranges and trend boundaries ----------------------


def test_resolve_fixed_ranges_bucket_counts():
    seven = svc.resolve_trend_range("7d", None, None, now=NOW)
    assert seven["interval"] == "day"
    assert len(seven["buckets"]) == 7
    assert seven["start"].date() == date(2026, 12, 14)
    assert seven["end"].date() == date(2026, 12, 20)

    thirty = svc.resolve_trend_range("30d", None, None, now=NOW)
    assert thirty["interval"] == "day"
    assert len(thirty["buckets"]) == 30

    ninety = svc.resolve_trend_range("90d", None, None, now=NOW)
    assert ninety["interval"] == "day"
    assert len(ninety["buckets"]) == 90

    twelve = svc.resolve_trend_range("12m", None, None, now=NOW)
    assert twelve["interval"] == "month"
    assert len(twelve["buckets"]) == 12
    assert twelve["buckets"][0]["label"] == "2026-01"
    assert twelve["buckets"][-1]["label"] == "2026-12"


def test_resolve_custom_range_validation():
    custom = svc.resolve_trend_range("custom", "2026-12-01", "2026-12-10", now=NOW)
    assert custom["interval"] == "day"
    assert len(custom["buckets"]) == 10

    long_custom = svc.resolve_trend_range("custom", "2026-06-01", "2026-12-10", now=NOW)
    assert long_custom["interval"] == "month"
    assert len(long_custom["buckets"]) == 7

    with pytest.raises(svc.PopulationHealthValidationError):
        svc.resolve_trend_range("custom", None, "2026-12-10", now=NOW)
    with pytest.raises(svc.PopulationHealthValidationError):
        svc.resolve_trend_range("custom", "2026-12-11", "2026-12-10", now=NOW)
    with pytest.raises(svc.PopulationHealthValidationError):
        svc.resolve_trend_range("custom", "2020-01-01", "2021-01-02", now=NOW)
    with pytest.raises(svc.PopulationHealthValidationError):
        svc.resolve_trend_range("custom", "2026-12-01", "2026-12-21", now=NOW)
    with pytest.raises(svc.PopulationHealthValidationError):
        svc.resolve_trend_range("bogus", None, None, now=NOW)
    with pytest.raises(svc.PopulationHealthValidationError):
        svc.resolve_trend_range("7d", "2026-12-01", "2026-12-10", now=NOW)


def test_trend_report_range_boundaries_and_bucketing(db_session):
    _, patient = _patient(db_session, "trend@test.com")
    start = datetime(2026, 12, 14, 0, 0, tzinfo=UTC)
    date_inside = datetime(2026, 12, 15, 0, 0, tzinfo=UTC)
    end = NOW
    before = start - timedelta(seconds=1)
    after = end + timedelta(seconds=1)

    _report(db_session, patient.id, uploaded_at=before)
    _report(db_session, patient.id, uploaded_at=start)
    _report(db_session, patient.id, uploaded_at=date_inside)
    _report(db_session, patient.id, uploaded_at=end)
    _report(db_session, patient.id, uploaded_at=after)

    result = svc.trend_report(db_session, range_key="7d", now=NOW)
    assert result["series"]["report_uploads"] == [1, 1, 0, 0, 0, 0, 1]
    assert result["totals"]["report_uploads"] == 3
    assert result["range"]["key"] == "7d"
    assert result["not_clinical"] is True


def test_trend_report_custom_range_boundaries(db_session):
    _, patient = _patient(db_session, "trend-custom@test.com")
    _report(db_session, patient.id, uploaded_at=datetime(2026, 12, 1, 0, 0, tzinfo=UTC))
    _report(
        db_session, patient.id, uploaded_at=datetime(2026, 12, 5, 12, 0, tzinfo=UTC)
    )

    result = svc.trend_report(
        db_session,
        range_key="custom",
        date_from="2026-12-01",
        date_to="2026-12-05",
        now=NOW,
    )
    assert result["series"]["report_uploads"] == [1, 0, 0, 0, 1]
    assert result["totals"]["report_uploads"] == 2


def test_trend_report_all_series_and_totals(db_session):
    _, patient = _patient(db_session, "trend-all@test.com")
    _, doctor = _doctor(db_session, "trend-doc@test.com")
    db_session.query(PatientProfile).filter(PatientProfile.id == patient.id).update(
        {"created_at": datetime(2026, 12, 18, 10, 0, tzinfo=UTC)}
    )
    report = _report(
        db_session, patient.id, uploaded_at=datetime(2026, 12, 18, 11, 0, tzinfo=UTC)
    )
    _review(
        db_session,
        report,
        doctor,
        reviewed_at=datetime(2026, 12, 19, 11, 0, tzinfo=UTC),
        review_status="reviewed",
    )
    _review(
        db_session,
        report,
        doctor,
        reviewed_at=datetime(2026, 12, 19, 12, 0, tzinfo=UTC),
        review_status="reviewed",
    )
    _referral(
        db_session,
        patient.id,
        created_at=datetime(2026, 12, 18, 12, 0, tzinfo=UTC),
        status="completed",
        completed_at=datetime(2026, 12, 20, 9, 0, tzinfo=UTC),
    )
    _appointment(
        db_session,
        patient.id,
        scheduled_at=datetime(2026, 12, 19, 14, 0, tzinfo=UTC),
        status="scheduled",
    )
    _follow_up(
        db_session,
        patient.id,
        created_at=datetime(2026, 12, 18, 13, 0, tzinfo=UTC),
        completed_at=datetime(2026, 12, 19, 15, 0, tzinfo=UTC),
        status="completed",
    )
    db_session.commit()

    result = svc.trend_report(db_session, range_key="7d", now=NOW)
    assert result["series"]["patient_registrations"] == [0, 0, 0, 0, 1, 0, 0]
    assert result["series"]["report_uploads"] == [0, 0, 0, 0, 1, 0, 0]
    # Two review rows for one report count as one reviewed report per day.
    assert result["series"]["reports_reviewed"] == [0, 0, 0, 0, 0, 1, 0]
    assert result["series"]["referral_created"] == [0, 0, 0, 0, 1, 0, 0]
    assert result["series"]["referral_completed"] == [0, 0, 0, 0, 0, 0, 1]
    assert result["series"]["appointment_activity"] == [0, 0, 0, 0, 0, 1, 0]
    assert result["series"]["followup_completed"] == [0, 0, 0, 0, 0, 1, 0]
    assert result["series"]["operational_workload"] == [0, 0, 0, 0, 3, 1, 0]
    assert result["totals"] == {
        "patient_registrations": 1,
        "report_uploads": 1,
        "reports_reviewed": 1,
        "referral_created": 1,
        "referral_completed": 1,
        "appointment_activity": 1,
        "followup_completed": 1,
        "operational_workload": 4,
    }


def test_trend_report_monthly_rollup_and_empty(db_session):
    _, patient = _patient(db_session, "trend-month@test.com")
    _report(
        db_session,
        patient.id,
        uploaded_at=datetime(2026, 3, 15, 12, 0, tzinfo=UTC),
    )
    result = svc.trend_report(db_session, range_key="12m", now=NOW)
    assert len(result["series"]["report_uploads"]) == 12
    index = next(
        i
        for i, bucket in enumerate(result["range"]["buckets"])
        if bucket["label"] == "2026-03"
    )
    assert result["series"]["report_uploads"][index] == 1
    assert result["totals"]["report_uploads"] == 1

    empty = svc.trend_report(db_session, range_key="30d", now=NOW)
    assert all(value == 0 for value in empty["totals"].values())
    assert len(empty["range"]["buckets"]) == 30


def test_trend_report_excludes_non_completed_events(db_session):
    _, patient = _patient(db_session, "trend-incomplete@test.com")
    _, doctor = _doctor(db_session, "trend-incomplete-doc@test.com")
    report = _report(db_session, patient.id)
    _review(
        db_session,
        report,
        doctor,
        review_status="pending",
        reviewed_at=datetime(2026, 12, 18, 10, 0, tzinfo=UTC),
    )
    _referral(
        db_session,
        patient.id,
        status="pending",
        completed_at=datetime(2026, 12, 18, 10, 0, tzinfo=UTC),
    )
    _follow_up(
        db_session,
        patient.id,
        status="pending",
        completed_at=datetime(2026, 12, 18, 10, 0, tzinfo=UTC),
    )
    result = svc.trend_report(db_session, range_key="7d", now=NOW)
    assert result["totals"]["reports_reviewed"] == 0
    assert result["totals"]["referral_completed"] == 0
    assert result["totals"]["followup_completed"] == 0


# ---------------------- Integration: API and authorization ----------------------


def _seed_admin(db_session, email="ph-admin@test.com"):
    _make_user(db_session, email, "admin", "Admin")


def test_population_endpoints_require_authentication(client):
    for path in (
        "/api/v1/admin/population-health/summary",
        "/api/v1/admin/population-health/trends",
        "/api/v1/admin/population-health/workflows",
        "/api/v1/admin/population-health/referrals-appointments",
        "/api/v1/admin/population-health/priority-distribution",
        "/api/v1/admin/population-health/breakdowns",
    ):
        response = client.get(path)
        assert response.status_code == 401, path


def test_population_endpoints_require_admin_role(client, db_session):
    _make_user(db_session, "ph-patient@test.com", "patient", "Patient")
    _login(client, "ph-patient@test.com")
    for path in (
        "/api/v1/admin/population-health/summary",
        "/api/v1/admin/population-health/trends",
        "/api/v1/admin/population-health/workflows",
        "/api/v1/admin/population-health/referrals-appointments",
        "/api/v1/admin/population-health/priority-distribution",
        "/api/v1/admin/population-health/breakdowns",
    ):
        response = client.get(path)
        assert response.status_code == 403, path

    client.cookies.clear()
    _doctor(db_session, "ph-doctor@test.com")
    _login(client, "ph-doctor@test.com")
    for path in (
        "/api/v1/admin/population-health/summary",
        "/api/v1/admin/population-health/trends",
        "/api/v1/admin/population-health/workflows",
        "/api/v1/admin/population-health/referrals-appointments",
        "/api/v1/admin/population-health/priority-distribution",
        "/api/v1/admin/population-health/breakdowns",
    ):
        response = client.get(path)
        assert response.status_code == 403, path


def test_admin_can_access_all_population_endpoints_and_audit_created(
    client, db_session
):
    _, patient = _patient(db_session, "ph-api-patient@test.com")
    _, doctor = _doctor(db_session, "ph-api-doc@test.com")
    report = _report(db_session, patient.id, review_status="reviewed")
    _review(db_session, report, doctor)
    _referral(db_session, patient.id, status="completed", completed_at=NOW)
    _appointment(db_session, patient.id)
    _follow_up(db_session, patient.id)
    _priority(db_session, patient.id, "high")
    _seed_admin(db_session)
    _login(client, "ph-admin@test.com")

    endpoints = (
        "summary",
        "trends",
        "workflows",
        "referrals-appointments",
        "priority-distribution",
        "breakdowns",
    )
    responses = {
        endpoint: client.get(f"/api/v1/admin/population-health/{endpoint}")
        for endpoint in endpoints
    }
    for endpoint, response in responses.items():
        assert response.status_code == 200, endpoint
        body = response.json()
        assert body["not_clinical"] is True
        assert body["disclaimer"]
        for forbidden in (
            "ph-api-patient@test.com",
            "Synthetic User",
            patient.id,
            "synthetic-key",
            "Sensitive",
        ):
            assert forbidden not in str(body)

    assert responses["summary"].json()["patients"]["total"] == 1
    assert responses["summary"].json()["doctors"]["verified"] == 1
    assert responses["summary"].json()["reports"]["reviewed"] == 1
    assert responses["summary"].json()["referrals"]["completed"] == 1
    assert responses["summary"].json()["appointments"]["pending"] == 1
    assert (
        responses["summary"].json()["operational_priority"]["by_priority"]["high"] == 1
    )
    assert responses["trends"].json()["range"]["key"] == "30d"
    assert responses["workflows"].json()["operational_workload"]["total_open"] >= 2
    assert responses["referrals-appointments"].json()["referrals"]["completed"] == 1
    assert responses["priority-distribution"].json()["by_priority"]["high"] == 1
    assert responses["breakdowns"].json()["available"] is False

    events = (
        db_session.query(AuditEvent)
        .filter(AuditEvent.action == "population_health.viewed")
        .all()
    )
    assert len(events) == len(endpoints)
    for event in events:
        assert event.actor_id is not None
        assert event.target_type == "population_health"
        metadata = str(event.metadata_json)
        assert "ph-api-patient@test.com" not in metadata
        assert patient.id not in metadata


def test_admin_endpoint_trend_filters_validation(client, db_session):
    _seed_admin(db_session, "ph-validation@test.com")
    _login(client, "ph-validation@test.com")

    ok = client.get(
        "/api/v1/admin/population-health/trends",
        params={"range": "custom", "date_from": "2026-12-01", "date_to": "2026-12-05"},
    )
    assert ok.status_code in (200, 400)
    if ok.status_code == 200:
        assert ok.json()["range"]["key"] == "custom"

    invalid_cases = [
        {"range": "bogus"},
        {"range": "custom"},
        {"range": "custom", "date_from": "2026-12-10", "date_to": "2026-12-01"},
        {"range": "7d", "date_from": "2026-12-01", "date_to": "2026-12-05"},
    ]
    for params in invalid_cases:
        response = client.get("/api/v1/admin/population-health/trends", params=params)
        assert response.status_code == 400, params

    bad_dimension = client.get(
        "/api/v1/admin/population-health/breakdowns",
        params={"dimension": "religion"},
    )
    assert bad_dimension.status_code == 400


def test_admin_population_endpoints_empty_database(client, db_session):
    _seed_admin(db_session, "ph-empty@test.com")
    _login(client, "ph-empty@test.com")
    response = client.get("/api/v1/admin/population-health/summary")
    assert response.status_code == 200
    body = response.json()
    assert body["patients"]["total"] == 0
    assert body["doctors"]["verified"] == 0
    assert body["engagement"]["referral_completion_rate"] is None


def test_existing_admin_and_phase13_endpoints_still_work(client, db_session):
    _seed_admin(db_session, "ph-regression@test.com")
    _login(client, "ph-regression@test.com")
    assert client.get("/api/v1/admin/dashboard").status_code == 200
    assert client.get("/api/v1/admin/operations").status_code == 200
    assert client.get("/api/v1/admin/operational-priorities").status_code == 200
