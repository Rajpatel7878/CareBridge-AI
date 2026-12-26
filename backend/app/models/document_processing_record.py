from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.ai_analysis_record import AIAnalysisRecord
    from app.models.medical_report import MedicalReport


def _now() -> datetime:
    return datetime.now(UTC)


def _uuid() -> str:
    return str(uuid.uuid4())


class DocumentProcessingRecord(Base):
    __tablename__ = "document_processing_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    report_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("medical_reports.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    consent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    processing_started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    processing_completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    extraction_method: Mapped[str | None] = mapped_column(String(30), nullable=True)
    ocr_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending", index=True
    )
    ai_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending", index=True
    )
    review_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending", index=True
    )
    failure_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, onupdate=_now
    )

    report: Mapped[MedicalReport] = relationship(
        "MedicalReport", back_populates="processing_record"
    )
    ai_analysis_records: Mapped[list[AIAnalysisRecord]] = relationship(
        "AIAnalysisRecord", back_populates="processing_record"
    )
