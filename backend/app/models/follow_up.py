from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.doctor_profile import DoctorProfile
    from app.models.medical_report import MedicalReport
    from app.models.patient_profile import PatientProfile
    from app.models.referral import Referral


def _now() -> datetime:
    return datetime.now(UTC)


def _uuid() -> str:
    return str(uuid.uuid4())


class FollowUp(Base):
    __tablename__ = "follow_ups"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    patient_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("patient_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    doctor_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("doctor_profiles.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    related_report_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("medical_reports.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    related_referral_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("referrals.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending", index=True
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, onupdate=_now
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    patient: Mapped[PatientProfile] = relationship(
        "PatientProfile", back_populates="follow_ups"
    )
    doctor: Mapped[DoctorProfile | None] = relationship(
        "DoctorProfile", foreign_keys=[doctor_id], back_populates="follow_ups"
    )
    related_report: Mapped[MedicalReport | None] = relationship(
        "MedicalReport", foreign_keys=[related_report_id]
    )
    related_referral: Mapped[Referral | None] = relationship(
        "Referral", foreign_keys=[related_referral_id], back_populates="follow_ups"
    )
