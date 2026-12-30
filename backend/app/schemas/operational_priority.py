"""Pydantic schemas for operational priority endpoints (Phase 13)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class PriorityOverrideRequest(BaseModel):
    new_priority_level: Literal["urgent", "high", "normal", "low"]
    reason: str = Field(min_length=1, max_length=1000)


class RecalculateRequest(BaseModel):
    patient_id: str | None = Field(default=None, max_length=36)
