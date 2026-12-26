"""Review schemas for CareBridge AI API v1."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class ReviewCreate(BaseModel):
    """Create a doctor review."""

    clinical_notes: str | None = Field(default=None, max_length=10000)
    review_status: str = Field(default="reviewed")


class ReviewResponse(BaseModel):
    """Doctor review response."""

    id: str
    report_id: str
    doctor_id: str
    review_status: str
    clinical_notes: str | None = None
    reviewed_at: datetime | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
