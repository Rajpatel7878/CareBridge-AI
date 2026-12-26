"""Patient schemas for CareBridge AI API v1."""

from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field


class PatientRegisterRequest(BaseModel):
    """Request for patient registration."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str | None = Field(default=None, max_length=255)
    role: str = Field(default="patient")


class PatientLoginRequest(BaseModel):
    """Request for patient login."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class PatientResponse(BaseModel):
    """Patient profile response."""

    id: str
    full_name: str | None = None
    user_id: str

    model_config = {"from_attributes": True}


class PatientMeResponse(BaseModel):
    """Response for GET /api/v1/patients/me."""

    id: str
    email: str
    role: str
    status: str
    email_verified: bool
    doctor_verification_status: str | None = None

    model_config = {"from_attributes": True}
