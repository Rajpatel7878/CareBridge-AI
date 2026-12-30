"""Versioned API router for /api/v1/."""

from fastapi import APIRouter

from app.api.v1.endpoints import admin as admin_endpoint
from app.api.v1.endpoints import ai as ai_endpoint
from app.api.v1.endpoints import appointments as appointments_endpoint
from app.api.v1.endpoints import assignments as assignments_endpoint
from app.api.v1.endpoints import auth as auth_endpoint
from app.api.v1.endpoints import clinical_notes as clinical_notes_endpoint
from app.api.v1.endpoints import consents as consents_endpoint
from app.api.v1.endpoints import doctors as doctors_endpoint
from app.api.v1.endpoints import follow_ups as follow_ups_endpoint
from app.api.v1.endpoints import notifications as notifications_endpoint
from app.api.v1.endpoints import (
    operational_priorities as operational_priorities_endpoint,
)
from app.api.v1.endpoints import patients as patients_endpoint
from app.api.v1.endpoints import population_health as population_health_endpoint
from app.api.v1.endpoints import referrals as referrals_endpoint
from app.api.v1.endpoints import reports as reports_endpoint
from app.api.v1.endpoints import reviews as reviews_endpoint

v1_router = APIRouter(prefix="/api/v1")

v1_router.include_router(auth_endpoint.router)
v1_router.include_router(patients_endpoint.router, prefix="/patients")
v1_router.include_router(doctors_endpoint.router, prefix="/doctors")
v1_router.include_router(assignments_endpoint.router, prefix="/assignments")
v1_router.include_router(
    reports_endpoint.router
)  # No prefix - full paths defined in routes
v1_router.include_router(
    consents_endpoint.router
)  # No prefix - full paths defined in routes
v1_router.include_router(
    reviews_endpoint.router
)  # No prefix - full paths defined in routes
v1_router.include_router(referrals_endpoint.router, prefix="/referrals")
v1_router.include_router(appointments_endpoint.router, prefix="/appointments")
v1_router.include_router(clinical_notes_endpoint.router, prefix="/clinical-notes")
v1_router.include_router(follow_ups_endpoint.router, prefix="/follow-ups")
v1_router.include_router(notifications_endpoint.router, prefix="/notifications")
v1_router.include_router(admin_endpoint.router, prefix="/admin")
v1_router.include_router(ai_endpoint.router)  # No prefix - full paths defined in routes
v1_router.include_router(
    operational_priorities_endpoint.router
)  # No prefix - full paths defined in routes
v1_router.include_router(population_health_endpoint.router)
