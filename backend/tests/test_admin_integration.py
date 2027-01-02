import os

import pytest

import app.core.config as cfg_mod
from app.core import rate_limiter as rl
from app.models.doctor_profile import DoctorProfile
from app.models.patient_profile import PatientProfile
from app.models.user import User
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


def _make_admin(db_session, email="admin@test.com"):
    u = create_user(db_session, email, "password123", "admin", "Admin")
    db_session.commit()
    return u


def _login(client, email, password="password123"):
    return client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )


def _register(client, email, role, name="User"):
    return client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "password123",
            "role": role,
            "full_name": name,
        },
    )


def test_admin_dashboard_requires_admin(client, db_session):
    _register(client, "p@test.com", "patient", "Pat")
    _login(client, "p@test.com")
    r = client.get("/api/v1/admin/dashboard")
    assert r.status_code == 403


def test_admin_dashboard_works(client, db_session):
    _make_admin(db_session, "a@test.com")
    _login(client, "a@test.com")
    r = client.get("/api/v1/admin/dashboard")
    assert r.status_code == 200
    assert "total_users" in r.json()


def test_admin_users_list(client, db_session):
    _make_admin(db_session, "a2@test.com")
    _register(client, "p2@test.com", "patient", "Pat")
    _login(client, "a2@test.com")
    r = client.get("/api/v1/admin/users")
    assert r.status_code == 200
    assert r.json()["total"] >= 2


def test_admin_user_detail(client, db_session):
    _make_admin(db_session, "a3@test.com")
    u = _register(client, "p3@test.com", "patient", "Pat").json()["user"]
    _login(client, "a3@test.com")
    r = client.get(f"/api/v1/admin/users/{u['id']}")
    assert r.status_code == 200
    assert r.json()["email"] == "p3@test.com"


def test_admin_user_status_change(client, db_session):
    _make_admin(db_session, "a4@test.com")
    u = _register(client, "p4@test.com", "patient", "Pat").json()["user"]
    _login(client, "a4@test.com")
    csrf = client.cookies.get("csrf_token")
    r = client.patch(
        f"/api/v1/admin/users/{u['id']}/status",
        json={"status": "inactive"},
        headers={"X-CSRF-Token": csrf},
    )
    assert r.status_code == 200
    assert r.json()["status"] == "inactive"


def test_admin_user_status_self_blocked(client, db_session):
    admin = _make_admin(db_session, "a5@test.com")
    _login(client, "a5@test.com")
    csrf = client.cookies.get("csrf_token")
    r = client.patch(
        f"/api/v1/admin/users/{admin.id}/status",
        json={"status": "inactive"},
        headers={"X-CSRF-Token": csrf},
    )
    assert r.status_code == 400


def test_admin_doctor_verify(client, db_session):
    _make_admin(db_session, "a6@test.com")
    _register(client, "d1@test.com", "doctor", "Doc")
    doc_user = db_session.query(User).filter(User.email == "d1@test.com").first()
    doc_profile = (
        db_session.query(DoctorProfile)
        .filter(DoctorProfile.user_id == doc_user.id)
        .first()
    )
    _login(client, "a6@test.com")
    csrf = client.cookies.get("csrf_token")
    r = client.post(
        f"/api/v1/admin/doctors/{doc_profile.id}/verify", headers={"X-CSRF-Token": csrf}
    )
    assert r.status_code == 200
    assert r.json()["verification_status"] == "verified"


def test_admin_doctor_reject(client, db_session):
    _make_admin(db_session, "a7@test.com")
    _register(client, "d2@test.com", "doctor", "Doc")
    doc_user = db_session.query(User).filter(User.email == "d2@test.com").first()
    doc_profile = (
        db_session.query(DoctorProfile)
        .filter(DoctorProfile.user_id == doc_user.id)
        .first()
    )
    _login(client, "a7@test.com")
    csrf = client.cookies.get("csrf_token")
    r = client.post(
        f"/api/v1/admin/doctors/{doc_profile.id}/reject",
        json={"reason": "bad"},
        headers={"X-CSRF-Token": csrf},
    )
    assert r.status_code == 200
    assert r.json()["verification_status"] == "rejected"


def test_admin_assignment_create_and_deactivate(client, db_session):
    _make_admin(db_session, "a8@test.com")
    _register(client, "d3@test.com", "doctor", "Doc")
    _register(client, "p8@test.com", "patient", "Pat")
    doc_user = db_session.query(User).filter(User.email == "d3@test.com").first()
    doc_profile = (
        db_session.query(DoctorProfile)
        .filter(DoctorProfile.user_id == doc_user.id)
        .first()
    )
    # verify doctor
    doc_profile.verification_status = "verified"
    db_session.commit()
    pat_user = db_session.query(User).filter(User.email == "p8@test.com").first()
    pat_profile = (
        db_session.query(PatientProfile)
        .filter(PatientProfile.user_id == pat_user.id)
        .first()
    )
    _login(client, "a8@test.com")
    csrf = client.cookies.get("csrf_token")
    r = client.post(
        "/api/v1/admin/assignments",
        json={"patient_id": pat_profile.id, "doctor_id": doc_profile.id},
        headers={"X-CSRF-Token": csrf},
    )
    assert r.status_code == 201
    aid = r.json()["id"]
    r2 = client.post(
        f"/api/v1/admin/assignments/{aid}/deactivate",
        json={"reason": "done"},
        headers={"X-CSRF-Token": csrf},
    )
    assert r2.status_code == 200
    assert r2.json()["status"] == "inactive"


def test_admin_assignment_invalid_doctor(client, db_session):
    _make_admin(db_session, "a9@test.com")
    _register(client, "p9@test.com", "patient", "Pat")
    pat_user = db_session.query(User).filter(User.email == "p9@test.com").first()
    pat_profile = (
        db_session.query(PatientProfile)
        .filter(PatientProfile.user_id == pat_user.id)
        .first()
    )
    _login(client, "a9@test.com")
    csrf = client.cookies.get("csrf_token")
    r = client.post(
        "/api/v1/admin/assignments",
        json={"patient_id": pat_profile.id, "doctor_id": "nonexistent"},
        headers={"X-CSRF-Token": csrf},
    )
    assert r.status_code == 404


def test_admin_audit_events(client, db_session):
    _make_admin(db_session, "a10@test.com")
    _login(client, "a10@test.com")
    r = client.get("/api/v1/admin/audit-events")
    assert r.status_code == 200


def test_admin_operations(client, db_session):
    _make_admin(db_session, "a11@test.com")
    _login(client, "a11@test.com")
    r = client.get("/api/v1/admin/operations")
    assert r.status_code == 200
    assert "report_count" in r.json()


def test_admin_settings(client, db_session):
    _make_admin(db_session, "a12@test.com")
    _login(client, "a12@test.com")
    r = client.get("/api/v1/admin/settings")
    assert r.status_code == 200
    assert "app_name" in r.json()


def test_admin_doctor_self_verify_blocked(client, db_session):
    _register(client, "dself@test.com", "doctor", "Doc")
    doc_user = db_session.query(User).filter(User.email == "dself@test.com").first()
    doc_profile = (
        db_session.query(DoctorProfile)
        .filter(DoctorProfile.user_id == doc_user.id)
        .first()
    )
    _login(client, "dself@test.com")
    csrf = client.cookies.get("csrf_token")
    r = client.post(
        f"/api/v1/admin/doctors/{doc_profile.id}/verify", headers={"X-CSRF-Token": csrf}
    )
    assert r.status_code == 403


def test_admin_unauthenticated_rejected(client, db_session):
    r = client.get("/api/v1/admin/dashboard")
    assert r.status_code == 401
