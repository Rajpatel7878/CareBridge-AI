from fastapi import FastAPI

from app.api.router import api_router
from app.core.config import settings
from app.utils.logging import configure_logging, get_logger

configure_logging()
logger = get_logger(__name__)

logger.info("initializing CareBridge AI FastAPI backend")

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Population Health Management platform - Phase 1 foundation",
)

app.include_router(api_router)


@app.on_event("startup")
def on_startup():
    logger.info("FastAPI application startup complete")


@app.on_event("shutdown")
def on_shutdown():
    logger.info("FastAPI application shutdown")
