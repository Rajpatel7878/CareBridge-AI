"""Assignment schemas for CareBridge AI API v1."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class AssignmentCreate(BaseModel):
    """Create a new doctor-patient assignment."""

    patient_id: str = Field(max_length=36)
    doctor_id: str = Field(max_length=36)
    reason: str | None = Field(default=None, max_length=500)
    effective_from: datetime | None = None
    effective_until: datetime | None = None


class AssignmentResponse(BaseModel):
    """Assignment response."""

    id: str
    patient_id: str
    doctor_id: str
    assigned_by: str | None = None
    status: str
    assigned_at: datetime
    effective_from: datetime | None = None
    effective_until: datetime | None = None
    reason: str | None = None

    model_config = {"from_attributes": True}


class AssignmentUpdate(BaseModel):
    """Update assignment."""

    status: str | None = None
    reason: str | None = Field(default=None, max_length=500)
    effective_until: datetime | None = None

    model_config = {"extra": "forbid"}
