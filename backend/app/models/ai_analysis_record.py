from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.consent_record import ConsentRecord
    from app.models.document_processing_record import DocumentProcessingRecord
    from app.models.medical_report import MedicalReport


def _now() -> datetime:
    return datetime.now(UTC)


def _uuid() -> str:
    return str(uuid.uuid4())


class AIAnalysisRecord(Base):
    __tablename__ = "ai_analysis_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    report_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("medical_reports.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    processing_record_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("document_processing_records.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    consent_record_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("consent_records.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    model_provider: Mapped[str] = mapped_column(String(50), nullable=False)
    model_name: Mapped[str] = mapped_column(String(100), nullable=False)
    analysis_mode: Mapped[str] = mapped_column(
        String(20), nullable=False, default="simulated", index=True
    )
    analysis_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending", index=True
    )
    structured_result: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    input_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    report: Mapped[MedicalReport] = relationship(
        "MedicalReport", back_populates="ai_analysis"
    )
    processing_record: Mapped[DocumentProcessingRecord | None] = relationship(
        "DocumentProcessingRecord", back_populates="ai_analysis_records"
    )
    consent_record: Mapped[ConsentRecord | None] = relationship("ConsentRecord")
