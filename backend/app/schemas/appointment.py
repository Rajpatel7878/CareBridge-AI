"""Appointment schemas for CareBridge AI API v1."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class AppointmentCreate(BaseModel):
    """Create a new appointment."""

    patient_id: str = Field(max_length=36)
    doctor_id: str | None = Field(default=None, max_length=36)
    referral_id: str | None = Field(default=None, max_length=36)
    title: str = Field(min_length=1, max_length=255)
    scheduled_at: datetime
    duration_minutes: int = Field(ge=1, le=480)
    appointment_type: str | None = Field(default=None, max_length=50)
    notes: str | None = Field(default=None, max_length=500)
    location: str | None = Field(default=None, max_length=255)


class AppointmentResponse(BaseModel):
    """Appointment response."""

    id: str
    patient_id: str
    doctor_id: str | None = None
    referral_id: str | None = None
    title: str
    scheduled_at: datetime
    duration_minutes: int
    appointment_status: str
    appointment_type: str | None = None
    notes: str | None = None
    location: str | None = None
    created_at: datetime
    updated_at: datetime
    cancelled_at: datetime | None = None

    model_config = {"from_attributes": True}


class AppointmentUpdate(BaseModel):
    """Update appointment."""

    title: str | None = Field(default=None, max_length=255)
    scheduled_at: datetime | None = None
    duration_minutes: int | None = Field(default=None, ge=1, le=480)
    appointment_status: str | None = None
    notes: str | None = Field(default=None, max_length=500)
    location: str | None = Field(default=None, max_length=255)

    model_config = {"extra": "forbid"}
