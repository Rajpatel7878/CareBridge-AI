"""Referral schemas for CareBridge AI API v1."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class ReferralCreate(BaseModel):
    """Create a new referral."""

    patient_id: str = Field(max_length=36)
    referring_doctor_id: str | None = Field(default=None, max_length=36)
    referred_doctor_id: str | None = Field(default=None, max_length=36)
    reason: str = Field(min_length=1, max_length=5000)
    destination: str | None = Field(default=None, max_length=255)


class ReferralResponse(BaseModel):
    """Referral response."""

    id: str
    patient_id: str
    referring_doctor_id: str | None = None
    referred_doctor_id: str | None = None
    reason: str
    destination: str | None = None
    status: str
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None = None
    cancellation_reason: str | None = None

    model_config = {"from_attributes": True}


class ReferralUpdate(BaseModel):
    """Update referral."""

    status: str | None = None
    destination: str | None = Field(default=None, max_length=255)
    cancellation_reason: str | None = Field(default=None, max_length=500)

    model_config = {"extra": "forbid"}
