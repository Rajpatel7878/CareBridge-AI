"""Follow-up schemas for CareBridge AI API v1."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class FollowUpCreate(BaseModel):
    """Create a new follow-up."""

    patient_id: str = Field(max_length=36)
    doctor_id: str | None = Field(default=None, max_length=36)
    related_report_id: str | None = Field(default=None, max_length=36)
    related_referral_id: str | None = Field(default=None, max_length=36)
    title: str = Field(min_length=1, max_length=255)
    due_at: datetime
    status: str = Field(default="pending")


class FollowUpResponse(BaseModel):
    """Follow-up response."""

    id: str
    patient_id: str
    doctor_id: str | None = None
    related_report_id: str | None = None
    related_referral_id: str | None = None
    title: str
    due_at: datetime
    status: str
    notes: str | None = None
    created_at: datetime
    completed_at: datetime | None = None

    model_config = {"from_attributes": True}


class FollowUpUpdate(BaseModel):
    """Update follow-up."""

    title: str | None = Field(default=None, max_length=255)
    due_at: datetime | None = None
    status: str | None = None
    notes: str | None = Field(default=None, max_length=500)

    model_config = {"extra": "forbid"}
