"""Notification schemas for CareBridge AI API v1."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class NotificationResponse(BaseModel):
    """Notification response."""

    id: str
    recipient_user_id: str
    notification_type: str
    title: str
    message: str
    read_at: datetime | None = None
    created_at: datetime
    metadata: dict | None = None

    model_config = {"from_attributes": True}


class NotificationReadRequest(BaseModel):
    """Mark notification as read."""

    notification_id: str = Field(max_length=36)


class UnreadCountResponse(BaseModel):
    """Unread notification count."""

    unread_count: int

    model_config = {"from_attributes": True}
