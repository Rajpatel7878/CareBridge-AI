from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.appointment import Appointment
    from app.models.clinical_note import ClinicalNote
    from app.models.doctor_patient_assignment import DoctorPatientAssignment
    from app.models.doctor_review import DoctorReview
    from app.models.follow_up import FollowUp
    from app.models.referral import Referral
    from app.models.user import User


def _now() -> datetime:
    return datetime.now(UTC)


class DoctorProfile(Base):
    __tablename__ = "doctor_profiles"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    full_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    specialization: Mapped[str | None] = mapped_column(String(255), nullable=True)
    license_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending", index=True
    )
    verified_by: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, onupdate=_now
    )

    user: Mapped[User] = relationship(
        "User", back_populates="doctor_profile", foreign_keys=[user_id]
    )
    verifier: Mapped[User | None] = relationship("User", foreign_keys=[verified_by])
    assignments: Mapped[list[DoctorPatientAssignment]] = relationship(
        "DoctorPatientAssignment", back_populates="doctor", cascade="all, delete-orphan"
    )
    reviews: Mapped[list[DoctorReview]] = relationship(
        "DoctorReview", back_populates="doctor", cascade="all, delete-orphan"
    )
    clinical_notes: Mapped[list[ClinicalNote]] = relationship(
        "ClinicalNote", back_populates="doctor", cascade="all, delete-orphan"
    )
    referrals: Mapped[list[Referral]] = relationship(
        "Referral",
        foreign_keys="Referral.referring_doctor_id",
        back_populates="referring_doctor",
        cascade="all, delete-orphan",
    )
    received_referrals: Mapped[list[Referral]] = relationship(
        "Referral",
        foreign_keys="Referral.referred_doctor_id",
        back_populates="referred_doctor",
    )
    appointments: Mapped[list[Appointment]] = relationship(
        "Appointment",
        foreign_keys="Appointment.doctor_id",
        back_populates="doctor",
        cascade="all, delete-orphan",
    )
    follow_ups: Mapped[list[FollowUp]] = relationship(
        "FollowUp",
        foreign_keys="FollowUp.doctor_id",
        back_populates="doctor",
        cascade="all, delete-orphan",
    )
