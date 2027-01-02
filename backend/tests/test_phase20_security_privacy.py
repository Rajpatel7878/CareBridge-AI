"""Phase 20 regression tests: PHI logging, retention, backup keys, export/deletion."""

from __future__ import annotations

import base64
import io
import json
import logging
import os
import stat
import subprocess
import sys
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

import app.core.config as cfg_mod
from app.core import rate_limiter as rl
from app.models.ai_analysis_record import AIAnalysisRecord
from app.models.audit_event import AuditEvent
from app.models.consent_record import ConsentRecord
from app.models.deletion_request import DeletionRequest
from app.models.doctor_patient_assignment import DoctorPatientAssignment
from app.models.doctor_profile import DoctorProfile
from app.models.follow_up import FollowUp
from app.models.medical_report import MedicalReport
from app.models.patient_profile import PatientProfile
from app.models.retention_hold import RetentionHold
from app.models.user import User
from app.services import privacy_service, retention_service, storage_service
from app.services.auth_service import create_user
from app.services.backup_key_provider import (
    AWSKMSKeyProvider,
    AzureKeyVaultKeyProvider,
    EnvKeyProvider,
    KeyProviderNotConfigured,
    KeyProviderUnavailable,
    VaultKeyProvider,
    load_backup_key,
)
from app.utils.logging import (
    RedactFilter,
    RedactingFormatter,
    redact_message,
    redact_struct,
)

BACKEND_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = BACKEND_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import backup_db
import restore_db


@pytest.fixture(autouse=True)
def _reset_state():
    os.environ["ENVIRONMENT"] = "testing"
    os.environ["DATABASE_URL"] = "sqlite:///:memory:"
    os.environ.pop("REDIS_URL", None)
    cfg_mod.settings = cfg_mod.load_settings()
    rl.reset_rate_limiter()
    yield
    rl.reset_rate_limiter()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_user(db_session, email, role="patient", name="Synthetic User"):
    user = create_user(db_session, email, "password123", role, name)
    db_session.commit()
    return user


def _make_patient(db_session, email="patient@test.com"):
    user = _make_user(db_session, email, "patient", "Synthetic Patient")
    profile = (
        db_session.query(PatientProfile)
        .filter(PatientProfile.user_id == user.id)
        .first()
    )
    return user, profile


def _login(client, email, password="password123"):
    r = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return client.cookies.get("csrf_token")


def _logout(client):
    csrf = client.cookies.get("csrf_token")
    if csrf:
        client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf})


def _use_tmp_storage(monkeypatch, tmp_path):
    monkeypatch.setattr(
        storage_service,
        "settings",
        replace(cfg_mod.settings, storage_path=str(tmp_path / "storage")),
    )
    return tmp_path / "storage"


def _create_report(db_session, profile, user, *, storage_key="file1.bin", age_days=0):
    report = MedicalReport(
        patient_id=profile.id,
        uploaded_by=user.id,
        original_filename="report.pdf",
        storage_key=storage_key,
        mime_type="application/pdf",
        file_size=10,
        file_hash="a" * 64,
        upload_status="uploaded",
        review_status="pending",
        uploaded_at=datetime.now(UTC) - timedelta(days=age_days),
    )
    db_session.add(report)
    db_session.commit()
    db_session.refresh(report)
    return report


# ---------------------------------------------------------------------------
# PHI-aware logging
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "raw,expected,expected_present",
    [
        ("contact jane.doe@example.com now", "jane.doe@example.com", False),
        ("call +1 415-555-1234 today", "415-555-1234", False),
        ("call 9876543210 now", "9876543210", False),
        ("patient PAT-12345 admitted", "PAT-12345", False),
        ("MRN: 998877 record", "998877", False),
        ("ssn 123-45-6789", "123-45-6789", False),
        ("key sk-abcdefghijklmnopqrstuvwx", "sk-abcdefghijklmnopqrstuvwx", False),
        ("key AIzaSyA1234567890abcdefghijk", "AIzaSyA1234567890abcdefghijk", False),
        ("Authorization: Bearer abcdef1234567890", "abcdef1234567890", False),
        ("password=SuperSecret123", "SuperSecret123", False),
        ('{"token": "abc123secret"}', "abc123secret", False),
        ("dob: 1990-05-12", "1990-05-12", False),
        ("no sensitive values here", "no sensitive values here", True),
        ("2027-01-01 10:00:00 INFO", "2027-01-01 10:00:00 INFO", True),
    ],
)
def test_free_text_redaction_categories(raw, expected, expected_present):
    out = redact_message(raw)
    if expected_present:
        assert out == raw
    else:
        assert expected not in out


def test_structured_redaction_nested_dict_list_and_json():
    payload = {
        "patient": {
            "full_name": "Jane Doe",
            "address": "1 Main Street",
            "contact_phone": "9876543210",
            "email": "jane@example.com",
            "patient_id": "123e4567-e89b-12d3-a456-426614174000",
        },
        "documents": [
            {"extracted_text": "Hemoglobin 14 g/dL patient report"},
            {"description": "Contains jane@example.com and PAT-55555"},
        ],
        "credentials": {"api_key": "sk-abcdefghijklmnopqrstuvwx"},
        "nested_json": json.dumps({"password": "hunter2", "note": "report body"}),
    }
    out = redact_struct(payload)
    text = json.dumps(out)
    for secret in (
        "Jane Doe",
        "1 Main Street",
        "9876543210",
        "jane@example.com",
        "Hemoglobin 14",
        "PAT-55555",
        "sk-abcdefghijklmnopqrstuvwx",
        "hunter2",
        "report body",
    ):
        assert secret not in text
    assert out["documents"][0]["extracted_text"] == "[REDACTED]"


def test_log_record_filter_redacts_args_and_extra():
    logger = logging.getLogger("test.redact.filter")
    logger.handlers.clear()
    logger.propagate = False
    records: list[logging.LogRecord] = []

    class _Capture(logging.Handler):
        def emit(self, record):
            records.append(record)

    handler = _Capture()
    handler.addFilter(RedactFilter())
    handler.setFormatter(RedactingFormatter("%(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

    logger.info(
        "patient %s called %s",
        "PAT-12345",
        "jane@example.com",
        extra={"patient_id": "abc", "full_name": "Jane Doe"},
    )
    line = handler.format(records[0])
    assert "PAT-12345" not in line
    assert "jane@example.com" not in line
    assert records[0].patient_id == "[REDACTED]"
    assert records[0].full_name == "[REDACTED]"


def test_configure_logging_redacts_root_and_third_party_loggers(capsys):
    from app.utils.logging import configure_logging

    configure_logging()
    logging.getLogger().warning(
        "root contact jane@example.com",
        extra={"patient_id": "PAT-12345", "full_name": "Jane Doe"},
    )
    logging.getLogger("uvicorn.access").warning(
        "access token=abc123secret from 9876543210"
    )
    logging.getLogger("sqlalchemy.engine").warning(
        "query text jane@example.com password=hunter2"
    )
    logging.getLogger("httpx").warning("synthetic jane@example.com")
    output = capsys.readouterr().out
    for secret in (
        "jane@example.com",
        "PAT-12345",
        "Jane Doe",
        "abc123secret",
        "9876543210",
        "hunter2",
    ):
        assert secret not in output
    # Captured log lines still exist with redaction markers.
    assert "[REDACTED" in output


def test_exception_traceback_redacted():
    logger = logging.getLogger("test.redact.exc")
    logger.handlers.clear()
    logger.propagate = False
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.addFilter(RedactFilter())
    handler.setFormatter(RedactingFormatter("%(levelname)s %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    try:
        raise ValueError(
            "failed for jane@example.com PAT-12345 token=abc123secret ABCDEF123456"
        )
    except ValueError:
        logger.exception("operation failed")
    output = stream.getvalue()
    assert "jane@example.com" not in output
    assert "PAT-12345" not in output
    assert "abc123secret" not in output
    assert "Traceback" in output


# ---------------------------------------------------------------------------
# Backup encryption and key provider
# ---------------------------------------------------------------------------


def _b64key(raw: bytes) -> str:
    return base64.b64encode(raw).decode()


def test_env_key_provider_validation(monkeypatch):
    monkeypatch.delenv("BACKUP_ENCRYPTION_KEY", raising=False)
    with pytest.raises(KeyProviderNotConfigured):
        EnvKeyProvider().get_key()

    monkeypatch.setenv("BACKUP_ENCRYPTION_KEY", "not-base64!!")
    with pytest.raises(KeyProviderNotConfigured):
        EnvKeyProvider().get_key()

    monkeypatch.setenv("BACKUP_ENCRYPTION_KEY", base64.b64encode(b"short").decode())
    with pytest.raises(KeyProviderNotConfigured):
        EnvKeyProvider().get_key()

    key = os.urandom(32)
    monkeypatch.setenv("BACKUP_ENCRYPTION_KEY", _b64key(key))
    assert load_backup_key() == key
    assert load_backup_key("env") == key


def test_external_key_providers_fail_closed(monkeypatch):
    for env_name in (
        "VAULT_ADDR",
        "VAULT_TOKEN",
        "VAULT_BACKUP_KEY_PATH",
        "AWS_REGION",
        "AWS_KMS_KEY_ID",
        "AZURE_KEY_VAULT_URL",
        "AZURE_KEY_NAME",
    ):
        monkeypatch.delenv(env_name, raising=False)
    with pytest.raises(KeyProviderNotConfigured):
        VaultKeyProvider().get_key()
    with pytest.raises(KeyProviderNotConfigured):
        AWSKMSKeyProvider().get_key()
    with pytest.raises(KeyProviderNotConfigured):
        AzureKeyVaultKeyProvider().get_key()
    # Even with vars present the adapter stays disabled until implemented.
    monkeypatch.setenv("AWS_REGION", "test")
    monkeypatch.setenv("AWS_KMS_KEY_ID", "test-key")
    with pytest.raises(KeyProviderUnavailable):
        AWSKMSKeyProvider().get_key()
    with pytest.raises(KeyProviderNotConfigured):
        load_backup_key("unknown-provider")


def test_backup_encrypt_decrypt_roundtrip_and_rejections():
    key = os.urandom(32)
    plaintext = b"PGDMP synthetic dump content"
    blob = backup_db.encrypt_backup(key, plaintext)
    assert blob.startswith(b"CBK1")
    assert len(blob) > 4 + 12 + 16
    # Nonce is unique per encryption.
    assert blob != backup_db.encrypt_backup(key, plaintext)
    assert backup_db.decrypt_backup(key, blob) == plaintext
    # Wrong key rejected (authenticated encryption).
    with pytest.raises(RuntimeError):
        backup_db.decrypt_backup(os.urandom(32), blob)
    # Corrupted ciphertext rejected.
    corrupted = bytearray(blob)
    corrupted[-1] ^= 0xFF
    with pytest.raises(RuntimeError):
        backup_db.decrypt_backup(key, bytes(corrupted))
    # Wrong magic / truncated rejected.
    with pytest.raises(RuntimeError):
        backup_db.decrypt_backup(key, b"NOPE" + blob[4:])
    with pytest.raises(RuntimeError):
        backup_db.decrypt_backup(key, b"CBK1short")
    # Restore helper agrees and rejects.
    assert restore_db.decrypt_backup(key, blob) == plaintext
    with pytest.raises(RuntimeError):
        restore_db.decrypt_backup(key, bytes(corrupted))


def test_backup_creates_encrypted_file_and_applies_retention(monkeypatch, tmp_path):
    key = os.urandom(32)
    backup_dir = tmp_path / "backups"
    backup_dir.mkdir()
    old = backup_dir / "carebridge_20200101_000000.dump.gz.enc"
    old.write_bytes(b"old")
    old_time = (datetime.now(UTC) - timedelta(days=90)).timestamp()
    os.utime(old, (old_time, old_time))

    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@localhost:5432/cb")
    monkeypatch.setenv("BACKUP_DIR", str(backup_dir))
    monkeypatch.setenv("BACKUP_RETENTION_DAYS", "30")
    monkeypatch.setenv("BACKUP_ENCRYPTION_KEY", _b64key(key))

    calls = []

    def fake_run(cmd, check, env):
        calls.append(cmd)
        # pg_dump -f <path>
        out_path = Path(cmd[cmd.index("-f") + 1])
        out_path.write_bytes(b"PGDMP payload")

    monkeypatch.setattr(backup_db.subprocess, "run", fake_run)

    path = backup_db.create_backup()
    assert path.exists()
    assert path.read_bytes().startswith(b"CBK1")
    assert backup_db.decrypt_backup(key, path.read_bytes()) == b"PGDMP payload"
    assert not old.exists()
    assert calls and calls[0][0] == "pg_dump"
    assert not list(backup_dir.glob("*carebridge_dump_*"))
    if os.name == "posix":
        assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_backup_requires_database_url_and_key(monkeypatch, tmp_path):
    monkeypatch.delenv("BACKUP_ENCRYPTION_KEY", raising=False)
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@localhost:5432/cb")
    monkeypatch.setenv("BACKUP_DIR", str(tmp_path))
    with pytest.raises(KeyProviderNotConfigured):
        backup_db.create_backup()
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError):
        backup_db.create_backup()


def _write_backup(tmp_path, key, plaintext=b"PGDMP restored bytes"):
    path = tmp_path / "backup.dump.gz.enc"
    path.write_bytes(backup_db.encrypt_backup(key, plaintext))
    return path


def test_restore_requires_confirmation_key_and_integrity(monkeypatch, tmp_path):
    key = os.urandom(32)
    path = _write_backup(tmp_path, key)
    monkeypatch.setenv("ENCRYPTED_BACKUP", str(path))
    monkeypatch.setenv("TARGET_DATABASE_URL", "postgresql+psycopg://u:p@localhost/cb")
    monkeypatch.setenv("BACKUP_ENCRYPTION_KEY", _b64key(key))

    calls = []
    monkeypatch.setattr(restore_db.subprocess, "run", lambda *a, **k: calls.append(a))

    monkeypatch.delenv("RESTORE_CONFIRM", raising=False)
    with pytest.raises(RuntimeError):
        restore_db.restore_backup()
    assert not calls

    monkeypatch.setenv("RESTORE_CONFIRM", "yes")
    monkeypatch.setenv("BACKUP_ENCRYPTION_KEY", _b64key(os.urandom(32)))
    with pytest.raises(RuntimeError):
        restore_db.restore_backup()
    assert not calls

    # Corrupted file rejected before pg_restore runs.
    monkeypatch.setenv("BACKUP_ENCRYPTION_KEY", _b64key(key))
    corrupted = path.read_bytes()[:-1] + b"\x00"
    path.write_bytes(corrupted)
    with pytest.raises(RuntimeError):
        restore_db.restore_backup()
    assert not calls

    # Valid backup restores and temp dump is cleaned up.
    path.write_bytes(backup_db.encrypt_backup(key, b"PGDMP restored bytes"))
    restore_db.restore_backup()
    assert len(calls) == 1
    cmd = calls[0][0]
    assert cmd[0] == "pg_restore"
    assert "--single-transaction" in cmd
    assert "--clean" in cmd


# ---------------------------------------------------------------------------
# Retention
# ---------------------------------------------------------------------------


def test_retention_dry_run_default_and_no_deletion(monkeypatch, db_session, tmp_path):
    _use_tmp_storage(monkeypatch, tmp_path)
    user, profile = _make_patient(db_session)
    report = _create_report(db_session, profile, user, age_days=60)

    result = retention_service.run_retention(db_session)
    assert result["status"] == "dry_run"
    assert result["dry_run"] is True
    assert result["candidate_reports"] == 1
    assert result["deleted_reports"] == 0
    assert db_session.query(MedicalReport).filter_by(id=report.id).first() is not None


def test_retention_apply_blocked_without_approval(monkeypatch, db_session, tmp_path):
    _use_tmp_storage(monkeypatch, tmp_path)
    user, profile = _make_patient(db_session)
    report = _create_report(db_session, profile, user, age_days=60)
    cfg_mod.settings = replace(
        cfg_mod.settings,
        retention_dry_run=False,
        retention_deletion_approved=False,
    )
    result = retention_service.run_retention(db_session, dry_run=False)
    assert result["status"] == "blocked_unapproved"
    assert result["deleted_reports"] == 0
    assert db_session.query(MedicalReport).filter_by(id=report.id).first() is not None


def test_retention_apply_deletes_expired_and_preserves_fresh_and_audit(
    monkeypatch, db_session, tmp_path
):
    _use_tmp_storage(monkeypatch, tmp_path)
    user, profile = _make_patient(db_session)
    old = _create_report(db_session, profile, user, storage_key="old.bin", age_days=60)
    fresh = _create_report(
        db_session, profile, user, storage_key="fresh.bin", age_days=0
    )
    storage_dir = tmp_path / "storage"
    storage_dir.mkdir(parents=True, exist_ok=True)
    (storage_dir / "old.bin").write_bytes(b"old")
    (storage_dir / "fresh.bin").write_bytes(b"fresh")

    audit_before = db_session.query(AuditEvent).count()
    consent = ConsentRecord(
        patient_id=profile.id,
        report_id=old.id,
        consent_type="external_ai_processing",
        purpose="test",
        status="granted",
    )
    db_session.add(consent)
    db_session.commit()
    ai = AIAnalysisRecord(
        report_id=old.id,
        patient_id=profile.id,
        model_provider="simulated",
        model_name="sim",
        analysis_mode="simulated",
        analysis_status="COMPLETED",
    )
    db_session.add(ai)
    db_session.commit()

    cfg_mod.settings = replace(
        cfg_mod.settings,
        retention_dry_run=False,
        retention_deletion_approved=True,
        retention_ai_analysis_days=0,
    )
    result = retention_service.run_retention(db_session, dry_run=False)
    assert result["status"] == "applied"
    assert result["deleted_reports"] == 1
    assert db_session.query(MedicalReport).filter_by(id=old.id).first() is None
    assert db_session.query(MedicalReport).filter_by(id=fresh.id).first() is not None
    assert not (storage_dir / "old.bin").exists()
    assert (storage_dir / "fresh.bin").exists()
    # Consent history preserved but detached; audit records preserved + one added.
    db_session.expire_all()
    kept = db_session.query(ConsentRecord).filter_by(id=consent.id).first()
    assert kept is not None
    assert kept.report_id is None
    assert db_session.query(AuditEvent).count() > audit_before

    # Idempotent second pass: nothing left to delete.
    again = retention_service.run_retention(db_session, dry_run=False)
    assert again["deleted_reports"] == 0


def test_retention_legal_hold_protects_records(monkeypatch, db_session, tmp_path):
    _use_tmp_storage(monkeypatch, tmp_path)
    user, profile = _make_patient(db_session)
    held = _create_report(
        db_session, profile, user, storage_key="held.bin", age_days=60
    )
    db_session.add(
        RetentionHold(patient_id=profile.id, reason="legal hold", active=True)
    )
    db_session.commit()
    cfg_mod.settings = replace(
        cfg_mod.settings, retention_dry_run=False, retention_deletion_approved=True
    )
    result = retention_service.run_retention(db_session, dry_run=False)
    assert result["deleted_reports"] == 0
    assert result["protected_reports"] == 1
    assert db_session.query(MedicalReport).filter_by(id=held.id).first() is not None


def test_retention_ai_analysis_rule_is_opt_in_and_retries_on_failure(
    monkeypatch, db_session, tmp_path
):
    _use_tmp_storage(monkeypatch, tmp_path)
    user, profile = _make_patient(db_session)
    fresh_report = _create_report(
        db_session, profile, user, storage_key="f.bin", age_days=1
    )
    old_ai = AIAnalysisRecord(
        report_id=fresh_report.id,
        patient_id=profile.id,
        model_provider="simulated",
        model_name="sim",
        analysis_mode="simulated",
        analysis_status="COMPLETED",
        created_at=datetime.now(UTC) - timedelta(days=90),
    )
    db_session.add(old_ai)
    db_session.commit()

    # AI days = 0: no AI deletion, even when approved.
    cfg_mod.settings = replace(
        cfg_mod.settings,
        retention_dry_run=False,
        retention_deletion_approved=True,
        retention_ai_analysis_days=0,
    )
    res0 = retention_service.run_retention(db_session, dry_run=False)
    assert res0["deleted_ai_analyses"] == 0
    db_session.refresh(old_ai)

    # AI days = 30 with report still fresh: old AI analysis deleted, report kept.
    cfg_mod.settings = replace(
        cfg_mod.settings,
        retention_dry_run=False,
        retention_deletion_approved=True,
        retention_ai_analysis_days=30,
    )
    res1 = retention_service.run_retention(db_session, dry_run=False)
    assert res1["deleted_ai_analyses"] == 1
    assert db_session.query(MedicalReport).filter_by(id=fresh_report.id).first()

    # Report deletion failure is recorded and retried on the next pass.
    old_report = _create_report(
        db_session, profile, user, storage_key="retry.bin", age_days=90
    )
    storage_dir = tmp_path / "storage"
    storage_dir.mkdir(parents=True, exist_ok=True)
    (storage_dir / "retry.bin").write_bytes(b"x")

    import app.services.storage_service as ss

    real_delete = ss.delete_file

    def failing_delete(key):
        raise OSError("disk error")

    monkeypatch.setattr(ss, "delete_file", failing_delete)
    res_fail = retention_service.run_retention(db_session, dry_run=False)
    assert old_report.id in res_fail["failed_reports"]
    assert res_fail["status"] == "partial_failure"
    assert db_session.query(MedicalReport).filter_by(id=old_report.id).first()

    monkeypatch.setattr(ss, "delete_file", real_delete)
    res_retry = retention_service.run_retention(db_session, dry_run=False)
    assert res_retry["deleted_reports"] == 1
    assert db_session.query(MedicalReport).filter_by(id=old_report.id).first() is None


# ---------------------------------------------------------------------------
# Export and deletion endpoints
# ---------------------------------------------------------------------------


def test_export_requires_auth_and_own_data_only(
    client, db_session, monkeypatch, tmp_path
):
    _use_tmp_storage(monkeypatch, tmp_path)
    assert client.get("/api/v1/patients/me/export").status_code == 401

    p1, prof1 = _make_patient(db_session, "p1@test.com")
    p2, prof2 = _make_patient(db_session, "p2@test.com")
    _create_report(db_session, prof1, p1, storage_key="plaintest.bin")
    _create_report(db_session, prof2, p2, storage_key="plainother.bin")
    audit_before = db_session.query(AuditEvent).count()
    assert audit_before >= 0

    _login(client, "p1@test.com")
    r = client.get("/api/v1/patients/me/export")
    assert r.status_code == 200
    body = r.json()
    assert r.headers["content-type"].startswith("application/json")
    assert (
        'attachment; filename="carebridge-export-' in r.headers["content-disposition"]
    )
    assert r.headers["x-content-type-options"] == "nosniff"
    assert body["account"]["email"] == "p1@test.com"
    assert len(body["reports"]) == 1
    assert body["reports"][0]["original_filename"] == "report.pdf"
    text = json.dumps(body)
    assert "p2@test.com" not in text
    assert "plainother.bin" not in text
    # Stored binary content is never included.
    assert "storage_key" not in text
    _logout(client)

    # Doctor and admin cannot use the patient export endpoint.
    _make_user(db_session, "docx@test.com", "doctor", "Dr X")
    _make_user(db_session, "adminx@test.com", "admin", "Admin X")
    _login(client, "docx@test.com")
    assert client.get("/api/v1/patients/me/export").status_code == 403
    _logout(client)
    _login(client, "adminx@test.com")
    assert client.get("/api/v1/patients/me/export").status_code == 403
    _logout(client)


def test_export_excludes_document_text_unless_requested(
    client, db_session, monkeypatch, tmp_path
):
    _use_tmp_storage(monkeypatch, tmp_path)
    user, profile = _make_patient(db_session, "export2@test.com")
    report = _create_report(db_session, profile, user)
    from app.models.report_extraction import ReportExtraction

    db_session.add(
        ReportExtraction(
            report_id=report.id,
            extraction_method="text_pdf",
            extracted_text="SENSITIVE MEDICAL TEXT",
        )
    )
    db_session.commit()

    _login(client, "export2@test.com")
    default_body = client.get("/api/v1/patients/me/export").json()
    assert "SENSITIVE MEDICAL TEXT" not in json.dumps(default_body)
    assert default_body["reports"][0]["extraction"]["extracted_text_included"] is False

    with_text = client.get(
        "/api/v1/patients/me/export?include_document_text=true"
    ).json()
    assert "SENSITIVE MEDICAL TEXT" in json.dumps(with_text)
    _logout(client)


def test_deletion_request_requires_auth_csrf_and_is_idempotent(
    client, db_session, monkeypatch, tmp_path
):
    _use_tmp_storage(monkeypatch, tmp_path)
    _user, _profile = _make_patient(db_session, "del@test.com")

    assert (
        client.post("/api/v1/patients/me/deletion-requests", json={}).status_code == 401
    )

    # Login and attempt without CSRF header.
    r = client.post(
        "/api/v1/auth/login",
        json={"email": "del@test.com", "password": "password123"},
    )
    assert r.status_code == 200
    assert (
        client.post("/api/v1/patients/me/deletion-requests", json={}).status_code == 403
    )
    csrf = client.cookies.get("csrf_token")
    headers = {"X-CSRF-Token": csrf}
    first = client.post(
        "/api/v1/patients/me/deletion-requests",
        json={"reason": "Please delete my account"},
        headers=headers,
    )
    assert first.status_code == 201
    req_id = first.json()["id"]
    second = client.post(
        "/api/v1/patients/me/deletion-requests", json={}, headers=headers
    )
    assert second.status_code == 200
    assert second.json()["duplicate"] is True
    assert second.json()["id"] == req_id
    assert db_session.query(DeletionRequest).count() == 1

    listed = client.get("/api/v1/patients/me/deletion-requests")
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    _logout(client)


def test_deletion_admin_authorization_and_approval_flow(
    client, db_session, monkeypatch, tmp_path
):
    storage_dir = _use_tmp_storage(monkeypatch, tmp_path)
    user, profile = _make_patient(db_session, "del2@test.com")
    _make_user(db_session, "admin20@test.com", "admin", "Admin Twenty")
    _make_user(db_session, "doc20@test.com", "doctor", "Dr Twenty")

    report = _create_report(db_session, profile, user, storage_key="deleteme.bin")
    report_id = report.id
    profile_id = profile.id
    user_id = user.id
    storage_dir.mkdir(parents=True, exist_ok=True)
    (storage_dir / "deleteme.bin").write_bytes(b"file-content")
    assignment = DoctorPatientAssignment(
        patient_id=profile.id,
        doctor_id=db_session.query(DoctorProfile)
        .filter(
            DoctorProfile.user_id
            == _make_user(db_session, "doc20b@test.com", "doctor", "Dr B").id
        )
        .first()
        .id,
        status="active",
    )
    db_session.add(assignment)
    db_session.add(
        FollowUp(
            patient_id=profile.id,
            title="Checkup",
            due_at=datetime.now(UTC),
        )
    )
    consent = ConsentRecord(
        patient_id=profile.id,
        report_id=report.id,
        consent_type="external_ai_processing",
        purpose="AI",
        status="granted",
        recorded_by=user.id,
    )
    db_session.add(consent)
    db_session.commit()

    # Patient creates the request.
    _login(client, "del2@test.com")
    csrf = client.cookies.get("csrf_token")
    created = client.post(
        "/api/v1/patients/me/deletion-requests",
        json={"reason": "delete"},
        headers={"X-CSRF-Token": csrf},
    )
    assert created.status_code == 201
    req_id = created.json()["id"]
    _logout(client)

    audit_before = db_session.query(AuditEvent).count()

    # Doctor cannot list or approve.
    _login(client, "doc20@test.com")
    assert client.get("/api/v1/admin/deletion-requests").status_code == 403
    assert (
        client.post(
            f"/api/v1/admin/deletion-requests/{req_id}/approve", json={}
        ).status_code
        == 403
    )
    _logout(client)

    # Admin list works; approve requires CSRF.
    _login(client, "admin20@test.com")
    assert client.get("/api/v1/admin/deletion-requests").status_code == 200
    assert (
        client.post(
            f"/api/v1/admin/deletion-requests/{req_id}/approve", json={}
        ).status_code
        == 403
    )
    csrf = client.cookies.get("csrf_token")
    approved = client.post(
        f"/api/v1/admin/deletion-requests/{req_id}/approve",
        json={"note": "verified identity"},
        headers={"X-CSRF-Token": csrf},
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["status"] == "completed"
    assert approved.json()["deleted_summary"]["medical_reports"] == 1
    assert approved.json()["deleted_summary"]["storage_files_deleted"] == 1

    db_session.expire_all()
    assert db_session.query(MedicalReport).filter_by(id=report_id).first() is None
    assert not (storage_dir / "deleteme.bin").exists()
    assert db_session.query(PatientProfile).filter_by(id=profile_id).first() is None
    # Consent history preserved and withdrawn; audit events preserved and added.
    kept = db_session.query(ConsentRecord).filter_by(id=consent.id).first()
    assert kept is not None
    assert kept.patient_id is None
    assert kept.report_id is None
    assert kept.status == "withdrawn"
    assert db_session.query(AuditEvent).count() > audit_before
    assert (
        db_session.query(AuditEvent).filter_by(action="deletion.completed").count() == 1
    )

    # User anonymized and cannot log in.
    anon = db_session.query(User).filter_by(id=user_id).first()
    assert anon is not None
    assert anon.email == f"deleted+{user_id}@invalid.local"
    assert anon.status == "deleted"
    _logout(client)
    r = client.post(
        "/api/v1/auth/login",
        json={"email": "del2@test.com", "password": "password123"},
    )
    assert r.status_code in (401, 403)

    # Duplicate approval is rejected.
    _login(client, "admin20@test.com")
    csrf = client.cookies.get("csrf_token")
    again = client.post(
        f"/api/v1/admin/deletion-requests/{req_id}/approve",
        json={},
        headers={"X-CSRF-Token": csrf},
    )
    assert again.status_code == 409
    _logout(client)


def test_deletion_reject_flow_and_retention_hold_block(
    client, db_session, monkeypatch, tmp_path
):
    _use_tmp_storage(monkeypatch, tmp_path)
    user, profile = _make_patient(db_session, "del3@test.com")
    _make_user(db_session, "admin21@test.com", "admin", "Admin 21")
    report = _create_report(db_session, profile, user, storage_key="hold.bin")
    db_session.add(
        RetentionHold(patient_id=profile.id, reason="litigation", active=True)
    )
    db_session.commit()

    _login(client, "del3@test.com")
    csrf = client.cookies.get("csrf_token")
    req_id = client.post(
        "/api/v1/patients/me/deletion-requests", json={}, headers={"X-CSRF-Token": csrf}
    ).json()["id"]
    _logout(client)

    _login(client, "admin21@test.com")
    csrf = client.cookies.get("csrf_token")
    blocked = client.post(
        f"/api/v1/admin/deletion-requests/{req_id}/approve",
        json={},
        headers={"X-CSRF-Token": csrf},
    )
    assert blocked.status_code == 409
    db_session.expire_all()
    assert db_session.query(MedicalReport).filter_by(id=report.id).first() is not None
    rejected = client.post(
        f"/api/v1/admin/deletion-requests/{req_id}/reject",
        json={"note": "legal hold active"},
        headers={"X-CSRF-Token": csrf},
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"
    # Rejection is terminal.
    assert (
        client.post(
            f"/api/v1/admin/deletion-requests/{req_id}/reject",
            json={},
            headers={"X-CSRF-Token": csrf},
        ).status_code
        == 409
    )
    _logout(client)


def test_deletion_storage_failure_is_recoverable_and_audited(
    client, db_session, monkeypatch, tmp_path
):
    storage_dir = _use_tmp_storage(monkeypatch, tmp_path)
    user, profile = _make_patient(db_session, "del4@test.com")
    _make_user(db_session, "admin22@test.com", "admin", "Admin 22")
    report = _create_report(db_session, profile, user, storage_key="failfile.bin")
    storage_dir.mkdir(parents=True, exist_ok=True)
    (storage_dir / "failfile.bin").write_bytes(b"x")

    _login(client, "del4@test.com")
    csrf = client.cookies.get("csrf_token")
    req_id = client.post(
        "/api/v1/patients/me/deletion-requests", json={}, headers={"X-CSRF-Token": csrf}
    ).json()["id"]
    _logout(client)

    real_delete = storage_service.delete_file

    def failing_delete(key):
        raise OSError("storage offline")

    monkeypatch.setattr(storage_service, "delete_file", failing_delete)
    _login(client, "admin22@test.com")
    csrf = client.cookies.get("csrf_token")
    failed = client.post(
        f"/api/v1/admin/deletion-requests/{req_id}/approve",
        json={},
        headers={"X-CSRF-Token": csrf},
    )
    assert failed.status_code == 500
    db_session.expire_all()
    # Database data unchanged after failure.
    assert db_session.query(MedicalReport).filter_by(id=report.id).first() is not None
    req = db_session.query(DeletionRequest).filter_by(id=req_id).first()
    assert req.status == "failed"
    assert db_session.query(AuditEvent).filter_by(action="deletion.failed").count() == 1

    # Recover: storage works again; patient creates a new request and admin approves.
    monkeypatch.setattr(storage_service, "delete_file", real_delete)
    _logout(client)
    _login(client, "del4@test.com")
    csrf = client.cookies.get("csrf_token")
    retry = client.post(
        "/api/v1/patients/me/deletion-requests", json={}, headers={"X-CSRF-Token": csrf}
    )
    assert retry.status_code == 201
    retry_id = retry.json()["id"]
    _logout(client)
    _login(client, "admin22@test.com")
    csrf = client.cookies.get("csrf_token")
    ok = client.post(
        f"/api/v1/admin/deletion-requests/{retry_id}/approve",
        json={},
        headers={"X-CSRF-Token": csrf},
    )
    assert ok.status_code == 200
    assert ok.json()["status"] == "completed"
    _logout(client)


# ---------------------------------------------------------------------------
# Migration integrity for the new schema
# ---------------------------------------------------------------------------


def _alembic(*args, db_path):
    env = os.environ.copy()
    env["DATABASE_URL"] = f"sqlite:///{db_path.as_posix()}"
    env["ENVIRONMENT"] = "testing"
    env["PYTHONPATH"] = str(BACKEND_ROOT)
    return subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        check=False,
        cwd=str(BACKEND_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )


def test_phase20_migration_upgrade_downgrade_upgrade(tmp_path):
    import sqlite3

    db_path = tmp_path / "phase20_migrate.db"

    def _tables():
        con = sqlite3.connect(db_path)
        try:
            return {
                row[0]
                for row in con.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
        finally:
            con.close()

    up = _alembic("upgrade", "head", db_path=db_path)
    assert up.returncode == 0, up.stderr
    assert {"deletion_requests", "retention_holds"} <= _tables()

    down = _alembic("downgrade", "a7b8c9d0e1f2", db_path=db_path)
    assert down.returncode == 0, down.stderr
    assert "deletion_requests" not in _tables()
    assert "retention_holds" not in _tables()

    up2 = _alembic("upgrade", "head", db_path=db_path)
    assert up2.returncode == 0, up2.stderr
    assert {"deletion_requests", "retention_holds"} <= _tables()


def test_privacy_service_rejects_non_patient_export(db_session):
    doctor = _make_user(db_session, "notpat@test.com", "doctor", "Dr NotPatient")
    with pytest.raises(privacy_service.PrivacyWorkflowError):
        privacy_service.export_patient_data(db_session, doctor)
