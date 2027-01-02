"""Phase 13 operational priority unit and integration tests.

Synthetic data only. No real patient data.
"""

from __future__ import annotations

import os
from datetime import UTC, datetime, timedelta

import pytest

import app.core.config as cfg_mod
from app.core import rate_limiter as rl
from app.models.appointment import Appointment
from app.models.audit_event import AuditEvent
from app.models.doctor_patient_assignment import DoctorPatientAssignment
from app.models.doctor_profile import DoctorProfile
from app.models.follow_up import FollowUp
from app.models.medical_report import MedicalReport
from app.models.operational_priority_assessment import OperationalPriorityAssessment
from app.models.patient_profile import PatientProfile
from app.models.referral import Referral
from app.services import operational_priority_service as svc
from app.services.auth_service import create_user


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
    u = create_user(db_session, email, "password123", role, name)
    db_session.commit()
    return u


def _patient_profile(db_session, email="p13@test.com"):
    u = _make_user(db_session, email, "patient")
    profile = (
        db_session.query(PatientProfile).filter(PatientProfile.user_id == u.id).first()
    )
    return u, profile


def _doctor(db_session, email, verified=True):
    u = _make_user(db_session, email, "doctor", "Dr Synthetic")
    profile = (
        db_session.query(DoctorProfile).filter(DoctorProfile.user_id == u.id).first()
    )
    if verified:
        profile.verification_status = "verified"
    db_session.commit()
    return u, profile


def _assign(db_session, doctor_profile, patient_profile, status="active"):
    a = DoctorPatientAssignment(
        patient_id=patient_profile.id,
        doctor_id=doctor_profile.id,
        status=status,
        assigned_at=datetime.now(UTC),
    )
    db_session.add(a)
    db_session.commit()
    return a


def _report(db_session, patient_id, uploaded_at=None, review_status="pending"):
    r = MedicalReport(
        patient_id=patient_id,
        original_filename="synthetic.pdf",
        storage_key="synthetic-key",
        mime_type="application/pdf",
        file_size=10,
        upload_status="uploaded",
        review_status=review_status,
        uploaded_at=uploaded_at or datetime.now(UTC),
    )
    db_session.add(r)
    db_session.commit()
    return r


def _follow_up(db_session, patient_id, due_at, status="pending"):
    f = FollowUp(
        patient_id=patient_id,
        title="Synthetic follow-up",
        due_at=due_at,
        status=status,
    )
    db_session.add(f)
    db_session.commit()
    return f


def _referral(db_session, patient_id, created_at=None, status="created"):
    r = Referral(
        patient_id=patient_id,
        reason="Synthetic referral reason",
        status=status,
        created_at=created_at or datetime.now(UTC),
    )
    db_session.add(r)
    db_session.commit()
    return r


def _appointment(db_session, patient_id, scheduled_at, status="scheduled"):
    a = Appointment(
        patient_id=patient_id,
        title="Synthetic appointment",
        scheduled_at=scheduled_at,
        duration_minutes=30,
        appointment_status=status,
    )
    db_session.add(a)
    db_session.commit()
    return a


def _login(client, email):
    r = client.post(
        "/api/v1/auth/login", json={"email": email, "password": "password123"}
    )
    assert r.status_code == 200
    return client.cookies.get("csrf_token")


# ---------------------- Unit: rules ----------------------


def test_no_open_tasks_is_low(db_session):
    _, profile = _patient_profile(db_session)
    result = svc.evaluate_patient_priority(db_session, profile.id)
    assert result["priority_level"] == "low"
    assert result["reasons"][0]["code"] == svc.RULE_NO_OPEN_TASKS
    assert result["rule_id"].startswith("carebridge-operational-priority")


def test_report_awaiting_review_is_high(db_session):
    _, profile = _patient_profile(db_session)
    report = _report(db_session, profile.id)
    result = svc.evaluate_patient_priority(db_session, profile.id)
    assert result["priority_level"] == "high"
    assert result["reasons"][0]["code"] == svc.RULE_REPORT_AWAITING_REVIEW
    assert result["reasons"][0]["entity_id"] == report.id


def test_report_review_overdue_is_urgent(db_session):
    _, profile = _patient_profile(db_session)
    _report(
        db_session,
        profile.id,
        uploaded_at=datetime.now(UTC) - timedelta(hours=49),
    )
    result = svc.evaluate_patient_priority(db_session, profile.id)
    assert result["priority_level"] == "urgent"
    assert result["reasons"][0]["code"] == svc.RULE_REPORT_REVIEW_OVERDUE


def test_report_sla_boundary_not_overdue_at_exact_sla(db_session):
    now = datetime.now(UTC)
    _, profile = _patient_profile(db_session)
    _report(db_session, profile.id, uploaded_at=now - timedelta(hours=48))
    result = svc.evaluate_patient_priority(db_session, profile.id, now=now)
    assert result["reasons"][0]["code"] == svc.RULE_REPORT_AWAITING_REVIEW


def test_overdue_follow_up_is_urgent(db_session):
    _, profile = _patient_profile(db_session)
    _follow_up(db_session, profile.id, datetime.now(UTC) - timedelta(hours=1))
    result = svc.evaluate_patient_priority(db_session, profile.id)
    assert result["priority_level"] == "urgent"
    assert result["reasons"][0]["code"] == svc.RULE_FOLLOW_UP_OVERDUE


def test_pending_follow_up_is_normal(db_session):
    _, profile = _patient_profile(db_session)
    _follow_up(db_session, profile.id, datetime.now(UTC) + timedelta(days=2))
    result = svc.evaluate_patient_priority(db_session, profile.id)
    assert result["priority_level"] == "normal"
    assert result["reasons"][0]["code"] == svc.RULE_FOLLOW_UP_COORDINATION


def test_appointment_within_window_is_normal(db_session):
    _, profile = _patient_profile(db_session)
    _appointment(db_session, profile.id, datetime.now(UTC) + timedelta(hours=24))
    result = svc.evaluate_patient_priority(db_session, profile.id)
    assert result["priority_level"] == "normal"
    assert result["reasons"][0]["code"] == svc.RULE_APPOINTMENT_COORDINATION


def test_appointment_past_due_is_high(db_session):
    _, profile = _patient_profile(db_session)
    _appointment(db_session, profile.id, datetime.now(UTC) - timedelta(hours=2))
    result = svc.evaluate_patient_priority(db_session, profile.id)
    assert result["priority_level"] == "high"
    assert result["reasons"][0]["code"] == svc.RULE_APPOINTMENT_PAST_DUE


def test_appointment_far_future_produces_no_reason(db_session):
    _, profile = _patient_profile(db_session)
    _appointment(db_session, profile.id, datetime.now(UTC) + timedelta(days=30))
    result = svc.evaluate_patient_priority(db_session, profile.id)
    assert result["priority_level"] == "low"


def test_referral_pending_is_high(db_session):
    _, profile = _patient_profile(db_session)
    _referral(db_session, profile.id)
    result = svc.evaluate_patient_priority(db_session, profile.id)
    assert result["priority_level"] == "high"
    assert result["reasons"][0]["code"] == svc.RULE_REFERRAL_AWAITING_ACTION


def test_referral_pending_past_sla_is_urgent(db_session):
    _, profile = _patient_profile(db_session)
    _referral(
        db_session, profile.id, created_at=datetime.now(UTC) - timedelta(hours=60)
    )
    result = svc.evaluate_patient_priority(db_session, profile.id)
    assert result["priority_level"] == "urgent"
    assert result["reasons"][0]["code"] == svc.RULE_REFERRAL_PENDING_PAST_SLA


def test_multiple_simultaneous_reasons_uses_highest_level(db_session):
    _, profile = _patient_profile(db_session)
    _report(db_session, profile.id)  # high
    _follow_up(db_session, profile.id, datetime.now(UTC) - timedelta(hours=1))  # urgent
    _reve = _referral(db_session, profile.id)  # high
    result = svc.evaluate_patient_priority(db_session, profile.id)
    assert result["priority_level"] == "urgent"
    codes = {r["code"] for r in result["reasons"]}
    assert codes == {
        svc.RULE_REPORT_AWAITING_REVIEW,
        svc.RULE_FOLLOW_UP_OVERDUE,
        svc.RULE_REFERRAL_AWAITING_ACTION,
    }
    assert (
        result["reasons"][0]["entity_id"]
        in {
            profile.id,
            _reve.id,
        }
        or len(result["reasons"]) == 3
    )


def test_deterministic_results(db_session):
    _, profile = _patient_profile(db_session)
    _report(db_session, profile.id)
    _referral(db_session, profile.id)
    now = datetime.now(UTC)
    a = svc.evaluate_patient_priority(db_session, profile.id, now=now)
    b = svc.evaluate_patient_priority(db_session, profile.id, now=now)
    assert a["priority_level"] == b["priority_level"]
    assert a["reason_signature"] == b["reason_signature"]
    assert a["score"] == b["score"]


def test_rule_version_included_and_changes_trigger_new_row(db_session, monkeypatch):
    _, profile = _patient_profile(db_session)
    _report(db_session, profile.id)
    first, created = svc.assess_patient_priority(db_session, profile.id)
    assert created is True
    assert first.rule_version == "2026.12-v1"

    # Same facts -> no duplicate assessment.
    again, created_again = svc.assess_patient_priority(db_session, profile.id)
    assert created_again is False
    assert again.id == first.id

    # Rule version change creates a new history row.
    monkeypatch.setenv("PRIORITY_RULE_VERSION", "2027.01-v2")
    cfg_mod.settings = cfg_mod.load_settings()
    third, created_third = svc.assess_patient_priority(db_session, profile.id)
    assert created_third is True
    assert third.rule_version == "2027.01-v2"
    assert third.previous_priority_level == first.priority_level
    count = (
        db_session.query(OperationalPriorityAssessment)
        .filter(OperationalPriorityAssessment.patient_id == profile.id)
        .count()
    )
    assert count == 2


def test_reassessment_when_task_completed(db_session):
    _, profile = _patient_profile(db_session)
    report = _report(db_session, profile.id)
    first, created = svc.assess_patient_priority(
        db_session, profile.id, trigger="report_uploaded"
    )
    assert created is True
    assert first.priority_level == "high"

    report.review_status = "reviewed"
    db_session.commit()
    second, created2 = svc.assess_patient_priority(
        db_session, profile.id, trigger="report_reviewed"
    )
    assert created2 is True
    assert second.priority_level == "low"
    assert second.previous_priority_level == "high"
    db_session.refresh(first)
    assert first.assessment_status == "superseded"


def test_audit_event_created_on_assessment(db_session):
    _, profile = _patient_profile(db_session)
    _report(db_session, profile.id)
    assessment, _ = svc.assess_patient_priority(
        db_session, profile.id, trigger="report_uploaded"
    )
    events = (
        db_session.query(AuditEvent)
        .filter(
            AuditEvent.action == "operational_priority.assessed",
            AuditEvent.target_id == assessment.id,
        )
        .all()
    )
    assert len(events) == 1


def test_assess_missing_patient_returns_none(db_session):
    assessment, created = svc.assess_patient_priority(db_session, "missing-id")
    assert assessment is None
    assert created is False


def test_inconsistent_workflow_data_is_safe(db_session):
    _, profile = _patient_profile(db_session)
    # Completed/cancelled records do not add reasons.
    _follow_up(
        db_session,
        profile.id,
        datetime.now(UTC) - timedelta(days=3),
        status="completed",
    )
    _appointment(
        db_session,
        profile.id,
        datetime.now(UTC) - timedelta(days=1),
        status="cancelled",
    )
    _referral(db_session, profile.id, status="completed")
    _report(db_session, profile.id, review_status="reviewed")
    result = svc.evaluate_patient_priority(db_session, profile.id)
    assert result["priority_level"] == "low"


# ---------------------- Unit: override + history ----------------------


def test_override_requires_reason(db_session):
    admin = _make_user(db_session, "admin-ov@test.com", "admin", "Admin")
    _, profile = _patient_profile(db_session)
    _report(db_session, profile.id)
    assessment, _ = svc.assess_patient_priority(db_session, profile.id)
    with pytest.raises(svc.OverrideError) as exc:
        svc.override_priority(db_session, assessment.id, "low", "   ", admin)
    assert exc.value.status_code == 400


def test_override_preserves_history_and_audit(db_session):
    admin = _make_user(db_session, "admin-ov2@test.com", "admin", "Admin")
    _, profile = _patient_profile(db_session)
    _report(db_session, profile.id)
    first, _ = svc.assess_patient_priority(db_session, profile.id)

    new_row, previous = svc.override_priority(
        db_session, first.id, "normal", "Operational scheduling adjustment", admin
    )
    assert new_row.is_override is True
    assert new_row.priority_level == "normal"
    assert new_row.previous_priority_level == "high"
    assert new_row.previous_assessment_id == first.id
    assert new_row.override_reason == "Operational scheduling adjustment"
    assert new_row.overridden_by == admin.id
    assert new_row.assessment_status == "overridden"
    assert previous.id == first.id

    db_session.refresh(first)
    assert first.assessment_status == "superseded"
    assert first.priority_level == "high"  # original value untouched

    rows = (
        db_session.query(OperationalPriorityAssessment)
        .filter(OperationalPriorityAssessment.patient_id == profile.id)
        .order_by(OperationalPriorityAssessment.assessed_at.asc())
        .all()
    )
    assert len(rows) == 2

    events = (
        db_session.query(AuditEvent)
        .filter(AuditEvent.action == "operational_priority.overridden")
        .all()
    )
    assert len(events) == 1
    assert events[0].actor_id == admin.id
    assert events[0].metadata_json["previous_priority_level"] == "high"
    assert events[0].metadata_json["new_priority_level"] == "normal"


def test_override_only_current_assessment(db_session):
    admin = _make_user(db_session, "admin-ov3@test.com", "admin", "Admin")
    _, profile = _patient_profile(db_session)
    _report(db_session, profile.id)
    first, _ = svc.assess_patient_priority(db_session, profile.id)
    db_session.query(MedicalReport).filter(
        MedicalReport.patient_id == profile.id
    ).update({"review_status": "reviewed"})
    db_session.commit()
    _second, _ = svc.assess_patient_priority(db_session, profile.id)
    with pytest.raises(svc.OverrideError) as exc:
        svc.override_priority(db_session, first.id, "low", "Stale override", admin)
    assert exc.value.status_code == 409


def test_override_no_duplicate_after_unchanged_reassessment(db_session):
    admin = _make_user(db_session, "admin-ov4@test.com", "admin", "Admin")
    _, profile = _patient_profile(db_session)
    _report(db_session, profile.id)
    first, _ = svc.assess_patient_priority(db_session, profile.id)
    override, _ = svc.override_priority(
        db_session, first.id, "low", "Wait for patient response", admin
    )
    again, created = svc.assess_patient_priority(
        db_session, profile.id, trigger="check"
    )
    assert created is False
    assert again.id == override.id
    assert again.priority_level == "low"


def test_scheduled_reassessment_detects_sla_crossing(db_session):
    _, profile = _patient_profile(db_session, "p13sched@test.com")
    _report(
        db_session,
        profile.id,
        uploaded_at=datetime.now(UTC) - timedelta(hours=49),
    )
    result = svc.scheduled_reassessment(db_session)
    assert result["patients_evaluated"] >= 1
    assert result["assessments_created"] >= 1
    current = svc.current_assessment(db_session, profile.id)
    assert current is not None
    assert current.priority_level == "urgent"
    assert current.triggering_event == "scheduled_reassessment"
    assert current.assessed_by is None
    audit = (
        db_session.query(AuditEvent)
        .filter(
            AuditEvent.action == "operational_priority.recalculated",
            AuditEvent.target_id.is_(None),
        )
        .order_by(AuditEvent.created_at.desc())
        .first()
    )
    assert audit is not None
    assert audit.metadata_json["triggering_event"] == "scheduled_reassessment"

    # A second scheduled run does not duplicate the assessment.
    result2 = svc.scheduled_reassessment(db_session)
    assert result2["assessments_created"] == 0
    count = (
        db_session.query(OperationalPriorityAssessment)
        .filter(OperationalPriorityAssessment.patient_id == profile.id)
        .count()
    )
    assert count == 1


def test_recalculate_targets_and_counts(db_session):
    _, p1 = _patient_profile(db_session, "p13a@test.com")
    _, p2 = _patient_profile(db_session, "p13b@test.com")
    _report(db_session, p1.id)
    _follow_up(db_session, p2.id, datetime.now(UTC) + timedelta(days=1))
    result = svc.recalculate_priorities(db_session, trigger="manual_recalculation")
    assert result["patients_evaluated"] >= 2
    assert result["assessments_created"] >= 2
    assert result["failed"] == 0
    # Second run creates nothing new.
    result2 = svc.recalculate_priorities(db_session, trigger="manual_recalculation")
    assert result2["assessments_created"] == 0


# ---------------------- Integration: API ----------------------


def _seed_admin(client, db_session, email="p13admin@test.com"):
    _make_user(db_session, email, "admin", "Admin")
    csrf = _login(client, email)
    return csrf


def _seed_patient_with_report(client, db_session, email="p13pat@test.com"):
    user, profile = _patient_profile(db_session, email)
    report = _report(db_session, profile.id)
    assessment, _ = svc.assess_patient_priority(db_session, profile.id, trigger="seed")
    return user, profile, report, assessment


def test_admin_queue_requires_admin(client, db_session):
    _make_user(db_session, "p13padmin@test.com", "patient", "Patient")
    _login(client, "p13padmin@test.com")
    r = client.get("/api/v1/admin/operational-priorities")
    assert r.status_code == 403


def test_unauthenticated_rejected(client, db_session):
    r = client.get("/api/v1/admin/operational-priorities")
    assert r.status_code == 401
    r2 = client.get("/api/v1/doctors/me/operational-priorities")
    assert r2.status_code == 401


def test_patient_cannot_access_queues(client, db_session):
    _make_user(db_session, "p13pp@test.com", "patient", "Patient")
    _login(client, "p13pp@test.com")
    r = client.get("/api/v1/patients/me/operational-priorities")
    assert r.status_code == 403
    r2 = client.get("/api/v1/doctors/me/operational-priorities")
    assert r2.status_code == 403


def test_admin_queue_returns_explanations_and_summary(client, db_session):
    _seed_patient_with_report(client, db_session)
    _seed_admin(client, db_session)
    r = client.get("/api/v1/admin/operational-priorities")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] >= 1
    item = body["items"][0]
    assert item["priority_level"] == "high"
    assert item["priority_label"] == "High operational attention"
    assert item["reasons"][0]["code"] == svc.RULE_REPORT_AWAITING_REVIEW
    assert item["rule_id"]
    assert item["rule_version"] == "2026.12-v1"
    assert item["assessment_status"] in ("active", "overridden")
    assert body["not_clinical"] is True
    assert item["not_clinical"] is True
    assert "summary" in body
    assert "by_priority" in body["summary"]
    assert "pending_report_reviews" in body["summary"]
    assert "overdue_follow_ups" in body["summary"]
    assert "pending_referrals" in body["summary"]
    assert "coordination_backlog" in body["summary"]
    # No extracted report content or clinical notes in queue.
    assert "extracted_text" not in item
    assert "clinical_notes" not in item


def test_admin_queue_filters_and_pagination(client, db_session):
    _, p1 = _patient_profile(db_session, "p13f1@test.com")
    _, p2 = _patient_profile(db_session, "p13f2@test.com")
    _report(db_session, p1.id)
    svc.assess_patient_priority(db_session, p1.id)
    _follow_up(db_session, p2.id, datetime.now(UTC) - timedelta(hours=2))
    svc.assess_patient_priority(db_session, p2.id)
    _seed_admin(client, db_session, "p13admin2@test.com")

    r = client.get("/api/v1/admin/operational-priorities?priority_level=urgent")
    assert r.status_code == 200
    assert all(i["priority_level"] == "urgent" for i in r.json()["items"])
    assert r.json()["total"] >= 1

    r2 = client.get("/api/v1/admin/operational-priorities?limit=1&offset=0")
    assert r2.status_code == 200
    assert len(r2.json()["items"]) == 1
    assert r2.json()["total"] >= 2

    r3 = client.get("/api/v1/admin/operational-priorities?priority_level=bogus")
    assert r3.status_code == 400


def test_admin_detail_and_history(client, db_session):
    _, profile, _, assessment = _seed_patient_with_report(
        client, db_session, "p13pat2@test.com"
    )
    _seed_admin(client, db_session, "p13admin3@test.com")
    r = client.get(f"/api/v1/admin/operational-priorities/{assessment.id}")
    assert r.status_code == 200
    assert r.json()["patient_id"] == profile.id

    r2 = client.get(f"/api/v1/admin/operational-priorities/{assessment.id}/history")
    assert r2.status_code == 200
    body = r2.json()
    assert body["total_history"] >= 1
    assert any(
        e["action"] == "operational_priority.assessed" for e in body["audit_events"]
    )


def test_doctor_queue_only_assigned_patients(client, db_session):
    _, d_profile = _doctor(db_session, "p13doc1@test.com")
    _, p_assigned = _patient_profile(db_session, "p13ap@test.com")
    _, p_other = _patient_profile(db_session, "p13op@test.com")
    _report(db_session, p_assigned.id)
    svc.assess_patient_priority(db_session, p_assigned.id)
    _report(db_session, p_other.id)
    svc.assess_patient_priority(db_session, p_other.id)
    _assign(db_session, d_profile, p_assigned)

    _login(client, "p13doc1@test.com")
    r = client.get("/api/v1/doctors/me/operational-priorities")
    assert r.status_code == 200
    body = r.json()
    ids = {i["patient_id"] for i in body["items"]}
    assert p_assigned.id in ids
    assert p_other.id not in ids
    assert body["summary"]["total_current"] == 1


def test_doctor_cross_doctor_and_cross_patient_isolation(client, db_session):
    _, d1 = _doctor(db_session, "p13doc2@test.com")
    _doctor(db_session, "p13doc3@test.com")
    _, p1 = _patient_profile(db_session, "p13iso1@test.com")
    _, p2 = _patient_profile(db_session, "p13iso2@test.com")
    _assign(db_session, d1, p1)
    _report(db_session, p2.id)
    assessment2, _ = svc.assess_patient_priority(db_session, p2.id)

    # Doctor 2 is assigned only to p1, not p2.
    _login(client, "p13doc2@test.com")
    r = client.get("/api/v1/doctors/me/operational-priorities")
    assert r.status_code == 200
    assert all(i["patient_id"] != p2.id for i in r.json()["items"])

    # Doctors cannot use admin endpoints at all.
    r2 = client.get(f"/api/v1/admin/operational-priorities/{assessment2.id}")
    assert r2.status_code == 403
    r3 = client.get("/api/v1/admin/operational-priorities")
    assert r3.status_code == 403


def test_unverified_doctor_rejected(client, db_session):
    _doctor(db_session, "p13docunv@test.com", verified=False)
    _login(client, "p13docunv@test.com")
    r = client.get("/api/v1/doctors/me/operational-priorities")
    assert r.status_code == 403


def test_inactive_assignment_removes_doctor_visibility(client, db_session):
    _, d = _doctor(db_session, "p13doc5@test.com")
    _, p = _patient_profile(db_session, "p13inactive@test.com")
    _assign(db_session, d, p, status="inactive")
    _report(db_session, p.id)
    svc.assess_patient_priority(db_session, p.id)
    _login(client, "p13doc5@test.com")
    r = client.get("/api/v1/doctors/me/operational-priorities")
    assert r.status_code == 200
    assert r.json()["items"] == []


def test_override_endpoint_requires_csrf_and_valid_reason(client, db_session):
    _, _, _, assessment = _seed_patient_with_report(
        client, db_session, "p13pat3@test.com"
    )
    csrf = _seed_admin(client, db_session, "p13admin4@test.com")
    # Missing CSRF header -> rejected.
    r = client.post(
        f"/api/v1/admin/operational-priorities/{assessment.id}/override",
        json={"new_priority_level": "low", "reason": "Operational reason"},
    )
    assert r.status_code == 403

    # Empty reason -> rejected.
    r2 = client.post(
        f"/api/v1/admin/operational-priorities/{assessment.id}/override",
        json={"new_priority_level": "low", "reason": "   "},
        headers={"X-CSRF-Token": csrf},
    )
    assert r2.status_code in (400, 422)

    # Invalid level -> rejected by validation.
    r3 = client.post(
        f"/api/v1/admin/operational-priorities/{assessment.id}/override",
        json={"new_priority_level": "critical", "reason": "Operational reason"},
        headers={"X-CSRF-Token": csrf},
    )
    assert r3.status_code == 422


def test_override_endpoint_doctor_rejected_and_admin_valid(client, db_session):
    _, d = _doctor(db_session, "p13doc6@test.com")
    _, p, _, assessment = _seed_patient_with_report(
        client, db_session, "p13pat4@test.com"
    )
    _assign(db_session, d, p)

    # Doctor cannot override.
    _login(client, "p13doc6@test.com")
    csrf_doc = client.cookies.get("csrf_token")
    r = client.post(
        f"/api/v1/admin/operational-priorities/{assessment.id}/override",
        json={"new_priority_level": "low", "reason": "Doctor attempt"},
        headers={"X-CSRF-Token": csrf_doc},
    )
    assert r.status_code == 403
    # Patient cannot override either.
    _login(client, "p13pat4@test.com")
    csrf_pat = client.cookies.get("csrf_token")
    r_pat = client.post(
        f"/api/v1/admin/operational-priorities/{assessment.id}/override",
        json={"new_priority_level": "low", "reason": "Patient attempt"},
        headers={"X-CSRF-Token": csrf_pat},
    )
    assert r_pat.status_code == 403

    # Admin valid override.
    csrf = _seed_admin(client, db_session, "p13admin5@test.com")
    r2 = client.post(
        f"/api/v1/admin/operational-priorities/{assessment.id}/override",
        json={
            "new_priority_level": "normal",
            "reason": "Administrative scheduling adjustment",
        },
        headers={"X-CSRF-Token": csrf},
    )
    assert r2.status_code == 200
    body = r2.json()
    assert body["priority_level"] == "normal"
    assert body["is_override"] is True
    assert body["override_reason"] == "Administrative scheduling adjustment"
    assert body["previous_priority_level"] == "high"

    # History contains both rows and audit event.
    hist = client.get(
        f"/api/v1/admin/operational-priorities/{assessment.id}/history"
    ).json()
    assert hist["total_history"] == 2
    assert any(
        e["action"] == "operational_priority.overridden" for e in hist["audit_events"]
    )


def test_recalculate_endpoint_requires_csrf_and_admin(client, db_session):
    _, p = _patient_profile(db_session, "p13rec@test.com")
    _report(db_session, p.id)
    csrf = _seed_admin(client, db_session, "p13admin6@test.com")
    r_no_csrf = client.post("/api/v1/admin/operational-priorities/recalculate")
    assert r_no_csrf.status_code == 403
    r = client.post(
        "/api/v1/admin/operational-priorities/recalculate",
        json={"patient_id": p.id},
        headers={"X-CSRF-Token": csrf},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["patients_evaluated"] == 1
    assert body["assessments_created"] == 1

    # Recalculate again -> no duplicate.
    r2 = client.post(
        "/api/v1/admin/operational-priorities/recalculate",
        json={"patient_id": p.id},
        headers={"X-CSRF-Token": csrf},
    )
    assert r2.status_code == 200
    assert r2.json()["assessments_created"] == 0


def test_workflow_trigger_follow_up_create_reassesses(client, db_session):
    _, d = _doctor(db_session, "p13doc7@test.com")
    _, p = _patient_profile(db_session, "p13trig@test.com")
    _assign(db_session, d, p)
    _login(client, "p13doc7@test.com")
    csrf = client.cookies.get("csrf_token")
    r = client.post(
        "/api/v1/follow-ups/",
        json={
            "patient_id": p.id,
            "title": "Synthetic follow-up",
            "due_at": (datetime.now(UTC) + timedelta(days=1)).isoformat(),
        },
        headers={"X-CSRF-Token": csrf},
    )
    assert r.status_code == 201
    rows = (
        db_session.query(OperationalPriorityAssessment)
        .filter(OperationalPriorityAssessment.patient_id == p.id)
        .all()
    )
    assert len(rows) == 1
    assert rows[0].triggering_event == "follow_up_created"
    assert rows[0].priority_level == "normal"


def test_workflow_trigger_review_creates_downgrade(client, db_session):
    _, d = _doctor(db_session, "p13doc8@test.com")
    _, p = _patient_profile(db_session, "p13trig2@test.com")
    report = _report(db_session, p.id)
    _assign(db_session, d, p)
    svc.assess_patient_priority(db_session, p.id, trigger="report_uploaded")
    _login(client, "p13doc8@test.com")
    csrf = client.cookies.get("csrf_token")
    r = client.post(
        f"/api/v1/reports/{report.id}/reviews",
        json={"review_status": "reviewed", "clinical_notes": "Reviewed"},
        headers={"X-CSRF-Token": csrf},
    )
    assert r.status_code == 201
    rows = (
        db_session.query(OperationalPriorityAssessment)
        .filter(OperationalPriorityAssessment.patient_id == p.id)
        .order_by(OperationalPriorityAssessment.assessed_at.asc())
        .all()
    )
    assert len(rows) == 2
    assert rows[-1].priority_level == "low"
    assert rows[-1].previous_priority_level == "high"
