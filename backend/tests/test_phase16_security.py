"""Phase 16 security regression tests."""

import pytest

from app.services.storage_service import get_file_path


def test_storage_path_traversal_rejected():
    for bad in ["../etc/passwd", "a/b", "a\\b", "..", "foo/../bar"]:
        with pytest.raises(ValueError):
            get_file_path(bad)


def test_storage_valid_key_resolves():
    path = get_file_path("abc123.bin")
    assert path.name == "abc123.bin"


def test_patient_profile_patch_requires_csrf(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "p@test.com",
            "password": "password123",
            "role": "patient",
            "full_name": "Pat",
        },
    )
    r = client.patch("/api/v1/patients/me", json={"full_name": "Changed"})
    assert r.status_code == 403


def test_doctor_profile_patch_requires_csrf(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "d@test.com",
            "password": "password123",
            "role": "doctor",
            "full_name": "Doc",
        },
    )
    r = client.patch("/api/v1/doctors/me", json={"full_name": "Changed"})
    assert r.status_code == 403


def test_patient_profile_patch_with_csrf_succeeds(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "p2@test.com",
            "password": "password123",
            "role": "patient",
            "full_name": "Pat",
        },
    )
    csrf = client.cookies.get("csrf_token")
    r = client.patch(
        "/api/v1/patients/me",
        json={"full_name": "Changed"},
        headers={"X-CSRF-Token": csrf},
    )
    assert r.status_code == 200
    assert r.json()["full_name"] == "Changed"


def test_profile_patch_rejects_non_string(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "p3@test.com",
            "password": "password123",
            "role": "patient",
            "full_name": "Pat",
        },
    )
    csrf = client.cookies.get("csrf_token")
    r = client.patch(
        "/api/v1/patients/me",
        json={"full_name": 123},
        headers={"X-CSRF-Token": csrf},
    )
    assert r.status_code == 400
