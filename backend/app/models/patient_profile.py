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
    from app.models.consent_record import ConsentRecord
    from app.models.doctor_patient_assignment import DoctorPatientAssignment
    from app.models.follow_up import FollowUp
    from app.models.medical_report import MedicalReport
    from app.models.operational_priority_assessment import OperationalPriorityAssessment
    from app.models.referral import Referral
    from app.models.user import User


def _now() -> datetime:
    return datetime.now(UTC)


class PatientProfile(Base):
    __tablename__ = "patient_profiles"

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
    contact_phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    address: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, onupdate=_now
    )

    user: Mapped[User] = relationship(
        "User", back_populates="patient_profile", foreign_keys=[user_id]
    )
    assignments: Mapped[list[DoctorPatientAssignment]] = relationship(
        "DoctorPatientAssignment",
        back_populates="patient",
        cascade="all, delete-orphan",
    )
    reports: Mapped[list[MedicalReport]] = relationship(
        "MedicalReport", back_populates="patient", cascade="all, delete-orphan"
    )
    consents: Mapped[list[ConsentRecord]] = relationship(
        "ConsentRecord", back_populates="patient"
    )
    clinical_notes: Mapped[list[ClinicalNote]] = relationship(
        "ClinicalNote", back_populates="patient", cascade="all, delete-orphan"
    )
    referrals: Mapped[list[Referral]] = relationship(
        "Referral", back_populates="patient", cascade="all, delete-orphan"
    )
    appointments: Mapped[list[Appointment]] = relationship(
        "Appointment", back_populates="patient", cascade="all, delete-orphan"
    )
    follow_ups: Mapped[list[FollowUp]] = relationship(
        "FollowUp", back_populates="patient", cascade="all, delete-orphan"
    )
    priority_assessments: Mapped[list[OperationalPriorityAssessment]] = relationship(
        "OperationalPriorityAssessment",
        back_populates="patient",
        cascade="all, delete-orphan",
    )
