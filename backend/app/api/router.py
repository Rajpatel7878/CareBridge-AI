from fastapi import APIRouter

from app.api.health import router as health_router
from app.api.protected import router as protected_router
from app.api.v1.api import v1_router

api_router = APIRouter()
api_router.include_router(health_router)

# Include protected demo endpoints under /api/v1/protected
v1_protected = APIRouter(prefix="/api/v1")
v1_protected.include_router(protected_router)
api_router.include_router(v1_protected)

# Include new v1 router (auth + all Phase 7 endpoints)
api_router.include_router(v1_router)
