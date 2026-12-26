import pytest
from fastapi.testclient import TestClient


def _register(
    client, email="p@test.com", password="password123", role="patient", name="Pat"
):
    return client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "role": role, "full_name": name},
    )


def _login(client, email="p@test.com", password="password123"):
    return client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )


def test_register_patient_valid(client: TestClient):
    r = _register(client)
    assert r.status_code == 201
    body = r.json()
    assert body["user"]["email"] == "p@test.com"
    assert body["user"]["role"] == "patient"
    assert "password" not in str(body).lower() or "password_hash" not in str(body)
    assert "password_hash" not in body["user"]


def test_register_duplicate_email(client: TestClient):
    _register(client)
    r = _register(client)
    assert r.status_code == 409


def test_register_invalid_email(client: TestClient):
    r = client.post(
        "/api/v1/auth/register",
        json={"email": "not-an-email", "password": "password123", "role": "patient"},
    )
    assert r.status_code == 422


def test_register_weak_password(client: TestClient):
    r = client.post(
        "/api/v1/auth/register",
        json={"email": "weak@test.com", "password": "short", "role": "patient"},
    )
    assert r.status_code == 422


def test_register_public_admin_blocked(client: TestClient):
    r = client.post(
        "/api/v1/auth/register",
        json={"email": "admin@test.com", "password": "password123", "role": "admin"},
    )
    assert r.status_code in (403, 422)


def test_register_unauthorized_role_selection(client: TestClient):
    r = client.post(
        "/api/v1/auth/register",
        json={"email": "x@test.com", "password": "password123", "role": "superadmin"},
    )
    assert r.status_code in (403, 422)


def test_doctor_registration_pending(client: TestClient):
    r = _register(
        client, email="doc@test.com", password="password123", role="doctor", name="Doc"
    )
    assert r.status_code == 201
    body = r.json()
    assert body["user"]["role"] == "doctor"
    assert body["user"]["doctor_verification_status"] == "pending"


def test_login_valid(client: TestClient):
    _register(client)
    r = _login(client)
    assert r.status_code == 200
    assert r.json()["user"]["email"] == "p@test.com"


def test_login_invalid_credentials(client: TestClient):
    _register(client)
    r = _login(client, password="wrongpassword")
    assert r.status_code == 401


def test_login_unknown_email(client: TestClient):
    r = _login(client, email="nobody@test.com")
    assert r.status_code == 401


def test_login_inactive_account(client: TestClient, db_session):
    _register(client)
    # deactivate user in DB
    from app.models.user import User

    u = db_session.query(User).filter(User.email == "p@test.com").first()
    u.status = "inactive"
    db_session.commit()
    r = _login(client)
    assert r.status_code == 401


def test_me_valid_session(client: TestClient):
    _register(client)
    r = client.get("/api/v1/auth/me")
    assert r.status_code == 200
    assert r.json()["email"] == "p@test.com"


def test_me_missing_session(client: TestClient):
    r = client.get("/api/v1/auth/me")
    assert r.status_code == 401


def test_logout_revokes_session(client: TestClient):
    _register(client)
    csrf = client.cookies.get("csrf_token")
    r = client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf})
    assert r.status_code == 204
    r = client.get("/api/v1/auth/me")
    assert r.status_code == 401


def test_session_replay_rejected(client: TestClient):
    _register(client)
    # capture session cookie
    session_cookie = client.cookies.get("session_token")
    csrf = client.cookies.get("csrf_token")
    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf})
    # replay old session cookie
    client.cookies.set("session_token", session_cookie)
    r = client.get("/api/v1/auth/me")
    assert r.status_code == 401


def test_csrf_missing_token_rejected(client: TestClient):
    _register(client)
    r = client.post("/api/v1/auth/logout")  # no csrf header
    assert r.status_code == 403


def test_csrf_invalid_token_rejected(client: TestClient):
    _register(client)
    r = client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": "bogus"})
    assert r.status_code == 403


def test_csrf_mismatched_cookie_header(client: TestClient):
    _register(client)
    # set cookie to one value, header to another
    client.cookies.set("csrf_token", "aaa")
    r = client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": "bbb"})
    assert r.status_code == 403


def test_protected_patient_only(client: TestClient):
    _register(client)
    r = client.get("/api/v1/protected/patient-only")
    assert r.status_code == 200


def test_protected_doctor_only_blocked_for_patient(client: TestClient):
    _register(client)
    r = client.get("/api/v1/protected/doctor-only")
    assert r.status_code == 403


def test_protected_admin_only_blocked_for_patient(client: TestClient):
    _register(client)
    r = client.get("/api/v1/protected/admin-only")
    assert r.status_code == 403


def test_protected_patient_resource_own(client: TestClient):
    _register(client)
    # get user id
    me = client.get("/api/v1/auth/me").json()
    r = client.get(f"/api/v1/protected/patient/{me['id']}")
    assert r.status_code == 200


def test_protected_patient_resource_other_forbidden(client: TestClient):
    _register(client, email="a@test.com")
    me_a = client.get("/api/v1/auth/me").json()
    # register second user in same client? Need separate. Use second registration then switch? Simpler: just request another id.
    other_id = "00000000-0000-0000-0000-000000000000"
    r = client.get(f"/api/v1/protected/patient/{other_id}")
    assert r.status_code == 403


def test_doctor_verified_required(client: TestClient):
    _register(
        client, email="doc@test.com", password="password123", role="doctor", name="Doc"
    )
    # login as doctor
    client.post(
        "/api/v1/auth/login", json={"email": "doc@test.com", "password": "password123"}
    )
    r = client.get("/api/v1/protected/doctor-only")
    assert r.status_code == 403  # unverified


def test_password_hash_not_returned(client: TestClient):
    r = _register(client)
    assert "password_hash" not in r.text
    assert "password" not in r.json()["user"]


def test_rate_limiting_login(client: TestClient):
    _register(client)
    # exhaust attempts
    for _ in range(6):
        client.post(
            "/api/v1/auth/login", json={"email": "p@test.com", "password": "wrong"}
        )
    r = client.post(
        "/api/v1/auth/login", json={"email": "p@test.com", "password": "wrong"}
    )
    assert r.status_code == 429
