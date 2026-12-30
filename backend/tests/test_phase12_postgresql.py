"""PostgreSQL verification tests. Run only when TEST_DATABASE_URL is PostgreSQL."""

from __future__ import annotations

import os

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.models.ai_analysis_record import AIAnalysisRecord
from app.models.audit_event import AuditEvent
from app.models.consent_record import ConsentRecord
from app.models.document_processing_record import DocumentProcessingRecord
from app.models.medical_report import MedicalReport
from app.models.report_extraction import ReportExtraction
from app.models.user import User
from tests.test_phase12_ai import (
    _csrf,
    _grant_consent,
    _reload_env,
    _setup_patient_report,
)

pytestmark = pytest.mark.skipif(
    not (os.getenv("TEST_DATABASE_URL") or "").startswith("postgresql"),
    reason="TEST_DATABASE_URL is not a PostgreSQL URL",
)


def test_postgres_multiple_analyses_and_relationships(client, db_session, monkeypatch):
    _reload_env(monkeypatch, AI_SIMULATED_MODE="true")
    report_id = _setup_patient_report(client, "pg.history@test.com")
    _grant_consent(client, report_id)
    first = client.post(
        f"/api/v1/reports/{report_id}/ai/analyze", headers=_csrf(client)
    )
    assert first.status_code == 200, first.text
    second = client.post(
        f"/api/v1/reports/{report_id}/ai/analyze",
        json={"force": True},
        headers=_csrf(client),
    )
    assert second.status_code == 200, second.text
    assert first.json()["id"] != second.json()["id"]

    db_session.expire_all()
    report = (
        db_session.query(MedicalReport).filter(MedicalReport.id == report_id).first()
    )
    assert report is not None
    user = db_session.query(User).filter(User.email == "pg.history@test.com").first()
    records = (
        db_session.query(AIAnalysisRecord)
        .filter(AIAnalysisRecord.report_id == report_id)
        .all()
    )
    assert len(records) == 2
    assert len(report.ai_analyses) == 2
    for record in records:
        assert record.patient_id == report.patient_id
        assert record.requested_by == user.id
        assert record.consent_record_id is not None
        assert record.processing_record_id is not None
        assert record.report.id == report_id


def test_postgres_consent_history_withdrawal_and_regrant(
    client, db_session, monkeypatch
):
    _reload_env(monkeypatch, AI_SIMULATED_MODE="true")
    report_id = _setup_patient_report(client, "pg.consent@test.com")
    assert _grant_consent(client, report_id)["status"] == "granted"
    withdraw = client.post(
        f"/api/v1/reports/{report_id}/ai/consent/withdraw",
        json={"reason": "PostgreSQL verification"},
        headers=_csrf(client),
    )
    assert withdraw.status_code == 200
    assert withdraw.json()["status"] == "withdrawn"
    regrant = client.post(
        f"/api/v1/reports/{report_id}/ai/consent",
        json={"agree": True},
        headers=_csrf(client),
    )
    assert regrant.status_code == 201, regrant.text
    assert regrant.json()["status"] == "granted"

    db_session.expire_all()
    consents = (
        db_session.query(ConsentRecord)
        .filter(ConsentRecord.report_id == report_id)
        .order_by(ConsentRecord.created_at.asc())
        .all()
    )
    assert [c.status for c in consents] == ["withdrawn", "granted"]
    assert consents[0].withdrawn_at is not None
    assert consents[0].withdrawal_reason == "PostgreSQL verification"
    granted_audits = (
        db_session.query(AuditEvent)
        .filter(AuditEvent.action == "consent.granted")
        .count()
    )
    assert granted_audits >= 2
    assert (
        db_session.query(AuditEvent)
        .filter(AuditEvent.action == "consent.withdrawn")
        .count()
        >= 1
    )


def test_postgres_constraints_indexes_and_cascade(client, db_session, monkeypatch):
    _reload_env(monkeypatch, AI_SIMULATED_MODE="true")
    report_id = _setup_patient_report(client, "pg.cascade@test.com")
    _grant_consent(client, report_id)
    r = client.post(f"/api/v1/reports/{report_id}/ai/analyze", headers=_csrf(client))
    assert r.status_code == 200, r.text

    indexes = {
        row[0]: row[1]
        for row in db_session.execute(
            text(
                "SELECT indexname, indexdef FROM pg_indexes "
                "WHERE tablename = 'ai_analysis_records'"
            )
        ).all()
    }
    assert "ix_ai_analysis_records_report_id" in indexes
    assert "UNIQUE" not in indexes["ix_ai_analysis_records_report_id"]
    assert "ix_ai_analysis_records_patient_id" in indexes
    assert "ix_ai_analysis_records_requested_by" in indexes

    fk_rows = db_session.execute(
        text(
            "SELECT a.attname, confrelid::regclass::text, c.confdeltype "
            "FROM pg_constraint c "
            "JOIN pg_attribute a ON a.attrelid = c.conrelid "
            "AND a.attnum = ANY(c.conkey) "
            "WHERE c.conrelid = 'ai_analysis_records'::regclass AND c.contype = 'f'"
        )
    ).all()
    fks = {row[0]: (row[1], row[2]) for row in fk_rows}
    assert fks["report_id"] == ("medical_reports", "c")
    assert fks["patient_id"] == ("patient_profiles", "n")
    assert fks["requested_by"] == ("users", "n")
    assert fks["processing_record_id"] == ("document_processing_records", "n")
    assert fks["consent_record_id"] == ("consent_records", "n")

    # Unique report relations for processing and extraction records.
    for table in ("document_processing_records", "report_extractions"):
        definitions = [
            row[1]
            for row in db_session.execute(
                text("SELECT indexname, indexdef FROM pg_indexes WHERE tablename = :t"),
                {"t": table},
            ).all()
        ]
        assert any("UNIQUE" in d and "report_id" in d for d in definitions), table

    # Deleting a report cascades to processing/extraction/analysis rows and
    # keeps consent history with report_id set to NULL.
    db_session.expire_all()
    report = (
        db_session.query(MedicalReport).filter(MedicalReport.id == report_id).first()
    )
    db_session.delete(report)
    db_session.commit()
    db_session.expire_all()
    assert (
        db_session.query(AIAnalysisRecord)
        .filter(AIAnalysisRecord.report_id == report_id)
        .count()
        == 0
    )
    assert (
        db_session.query(DocumentProcessingRecord)
        .filter(DocumentProcessingRecord.report_id == report_id)
        .count()
        == 0
    )
    assert (
        db_session.query(ReportExtraction)
        .filter(ReportExtraction.report_id == report_id)
        .count()
        == 0
    )
    consent = (
        db_session.query(ConsentRecord)
        .filter(ConsentRecord.patient_id.isnot(None))
        .order_by(ConsentRecord.created_at.desc())
        .first()
    )
    assert consent is not None
    assert consent.report_id is None


def test_postgres_rollback_and_persistence(client, db_session, monkeypatch):
    _reload_env(monkeypatch, AI_SIMULATED_MODE="true")
    report_id = _setup_patient_report(client, "pg.persist@test.com")
    _grant_consent(client, report_id)
    r = client.post(f"/api/v1/reports/{report_id}/ai/analyze", headers=_csrf(client))
    assert r.status_code == 200, r.text
    analysis_id = r.json()["id"]

    db_session.expire_all()
    report = (
        db_session.query(MedicalReport).filter(MedicalReport.id == report_id).first()
    )
    before = db_session.query(AIAnalysisRecord).count()
    rolled_back = AIAnalysisRecord(
        report_id=report.id,
        patient_id=report.patient_id,
        model_provider="gemini",
        model_name="rollback-test",
        analysis_mode="real",
        analysis_status="COMPLETED",
    )
    db_session.add(rolled_back)
    db_session.flush()
    assert db_session.query(AIAnalysisRecord).count() == before + 1
    db_session.rollback()
    assert db_session.query(AIAnalysisRecord).count() == before

    # Read through a brand-new engine connection to simulate an app restart.
    new_engine = create_engine(os.environ["TEST_DATABASE_URL"], future=True)
    NewSession = sessionmaker(bind=new_engine, future=True)
    with NewSession() as fresh:
        persisted = (
            fresh.query(AIAnalysisRecord)
            .filter(AIAnalysisRecord.id == analysis_id)
            .first()
        )
        assert persisted is not None
        assert persisted.analysis_status == "COMPLETED"
        assert persisted.structured_result is not None
    new_engine.dispose()
