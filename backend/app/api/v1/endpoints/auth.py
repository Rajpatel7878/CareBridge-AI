"""Auth API endpoints for CareBridge AI API v1."""

# Re-use the existing auth router
from app.api.auth import router as auth_router

router = auth_router
