"""Report schemas for CareBridge AI API v1."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class ReportMetadataResponse(BaseModel):
    """Metadata-only report response (no file content)."""

    id: str
    patient_id: str
    original_filename: str
    mime_type: str
    file_size: int
    upload_status: str
    review_status: str
    document_type: str | None = None
    description: str | None = None
    uploaded_at: datetime

    model_config = {"from_attributes": True}


class ReportSummaryResponse(BaseModel):
    """Lightweight report summary."""

    id: str
    upload_status: str
    review_status: str
    uploaded_at: datetime

    model_config = {"from_attributes": True}
