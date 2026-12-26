"""Doctor schemas for CareBridge AI API v1."""

from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field


class DoctorRegisterRequest(BaseModel):
    """Request for doctor registration."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str | None = Field(default=None, max_length=255)
    role: str = Field(default="doctor")


class DoctorLoginRequest(BaseModel):
    """Request for doctor login."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class DoctorResponse(BaseModel):
    """Doctor profile response."""

    id: str
    full_name: str | None = None
    user_id: str
    verification_status: str

    model_config = {"from_attributes": True}


class DoctorMeResponse(BaseModel):
    """Response for GET /api/v1/doctors/me."""

    id: str
    email: str
    role: str
    status: str
    doctor_verification_status: str

    model_config = {"from_attributes": True}
