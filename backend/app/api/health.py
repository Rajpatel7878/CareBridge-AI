from fastapi import APIRouter

from app.utils.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.get("/health", tags=["health"])
def health_check():
    logger.info("health endpoint called")
    return {"status": "ok", "message": "Backend process is running"}


@router.get("/ready", tags=["health"])
def readiness_check():
    logger.info("readiness endpoint called")
    return {
        "status": "ready",
        "message": "Application has completed basic initialization",
    }
