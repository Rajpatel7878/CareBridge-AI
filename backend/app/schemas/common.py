"""Common schemas for CareBridge AI API."""

from pydantic import BaseModel, Field


class PaginationParams(BaseModel):
    """Pagination parameters for list endpoints."""

    limit: int = Field(
        default=20, ge=1, le=100, description="Maximum number of items to return"
    )
    offset: int = Field(default=0, ge=0, description="Number of items to skip")


class PaginatedResponse(BaseModel):
    """Generic paginated response wrapper."""

    items: list = Field(default_factory=list)
    total: int = Field(ge=0)
    limit: int = Field(ge=1)
    offset: int = Field(ge=0)

    model_config = {"from_attributes": True}


class ErrorDetail(BaseModel):
    """Standard error response detail."""

    detail: str


class ErrorResponse(BaseModel):
    """Standard error response."""

    detail: str
    status_code: int | None = None


class MessageResponse(BaseModel):
    """Simple message response."""

    message: str
