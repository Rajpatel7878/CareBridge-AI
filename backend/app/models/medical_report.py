from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.ai_analysis_record import AIAnalysisRecord
    from app.models.consent_record import ConsentRecord
    from app.models.doctor_review import DoctorReview
    from app.models.document_processing_record import DocumentProcessingRecord
    from app.models.patient_profile import PatientProfile
    from app.models.report_extraction import ReportExtraction
    from app.models.user import User


def _now() -> datetime:
    return datetime.now(UTC)


def _uuid() -> str:
    return str(uuid.uuid4())


class MedicalReport(Base):
    __tablename__ = "medical_reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    patient_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("patient_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    uploaded_by: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(500), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    file_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    document_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    upload_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="uploaded", index=True
    )
    review_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending", index=True
    )
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, onupdate=_now
    )

    patient: Mapped[PatientProfile] = relationship(
        "PatientProfile", back_populates="reports"
    )
    uploader: Mapped[User | None] = relationship("User", foreign_keys=[uploaded_by])
    processing_record: Mapped[DocumentProcessingRecord | None] = relationship(
        "DocumentProcessingRecord",
        back_populates="report",
        uselist=False,
        cascade="all, delete-orphan",
    )
    extraction: Mapped[ReportExtraction | None] = relationship(
        "ReportExtraction",
        back_populates="report",
        uselist=False,
        cascade="all, delete-orphan",
    )
    ai_analyses: Mapped[list[AIAnalysisRecord]] = relationship(
        "AIAnalysisRecord",
        back_populates="report",
        cascade="all, delete-orphan",
        order_by="AIAnalysisRecord.created_at.desc()",
    )
    consents: Mapped[list[ConsentRecord]] = relationship(
        "ConsentRecord", back_populates="report"
    )
    reviews: Mapped[list[DoctorReview]] = relationship(
        "DoctorReview", back_populates="report", cascade="all, delete-orphan"
    )
