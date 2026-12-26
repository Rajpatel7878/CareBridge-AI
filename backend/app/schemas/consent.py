"""Consent schemas for CareBridge AI API v1."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class ConsentResponse(BaseModel):
    """Consent record response."""

    id: str
    patient_id: str | None = None
    report_id: str | None = None
    consent_type: str
    purpose: str
    status: str
    granted_at: datetime | None = None
    withdrawn_at: datetime | None = None
    withdrawal_reason: str | None = None
    policy_version: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
