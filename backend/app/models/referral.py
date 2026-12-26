from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.appointment import Appointment
    from app.models.doctor_profile import DoctorProfile
    from app.models.follow_up import FollowUp
    from app.models.patient_profile import PatientProfile


def _now() -> datetime:
    return datetime.now(UTC)


def _uuid() -> str:
    return str(uuid.uuid4())


class Referral(Base):
    __tablename__ = "referrals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    patient_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("patient_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    referring_doctor_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("doctor_profiles.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    referred_doctor_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("doctor_profiles.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    reason: Mapped[str | None] = mapped_column(Text, nullable=False)
    destination: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="created", index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, onupdate=_now
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    cancellation_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)

    patient: Mapped[PatientProfile] = relationship(
        "PatientProfile", back_populates="referrals"
    )
    referring_doctor: Mapped[DoctorProfile | None] = relationship(
        "DoctorProfile", foreign_keys=[referring_doctor_id], back_populates="referrals"
    )
    referred_doctor: Mapped[DoctorProfile | None] = relationship(
        "DoctorProfile",
        foreign_keys=[referred_doctor_id],
        back_populates="received_referrals",
    )
    appointments: Mapped[list[Appointment]] = relationship(
        "Appointment", back_populates="referral"
    )
    follow_ups: Mapped[list[FollowUp]] = relationship(
        "FollowUp", back_populates="related_referral"
    )
