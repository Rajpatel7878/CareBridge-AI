# CareBridge Technical Blueprint - CareBridge AI

## 1. Project Overview

CareBridge AI is a Population Health Management platform connecting patients, doctors, and administrators through a secure digital system. It supports medical document upload, consent-based processing, OCR, AI explanations (labelled, not diagnoses), referrals, appointments, follow-ups, operational prioritization, notifications, audit, and population analytics.

## 2. Architecture Objectives

- Secure, privacy-first design.
- Clear separation of extracted facts, AI explanations, and doctor decisions.
- Patient data isolation by default.
- Same-origin Nginx + FastAPI architecture.
- Scalable, modular frontend and backend.
- Realistic, implementable technology choices.

## 3. Technology Stack

See `docs/TECHNOLOGY_STACK_DECISIONS.md`. Summary: React + Vite + TypeScript + Tailwind (frontend); FastAPI + Pydantic + Uvicorn (backend); PostgreSQL (prod) / SQLite (dev); SQLAlchemy + Alembic; Docker + Nginx; Gemini (backend only).

## 4. System Architecture

See `docs/SYSTEM_ARCHITECTURE.md`. Browser -> Nginx -> FastAPI -> PostgreSQL / File Storage / OCR / Gemini.

## 5. Frontend Architecture

See `docs/FRONTEND_ARCHITECTURE.md`. Feature-based React structure with role-based routing, shared UI, API client, form validation, i18n, accessibility.

## 6. Backend Architecture

See `docs/BACKEND_ARCHITECTURE.md`. Modular FastAPI with routers, schemas, models, services, repositories, middleware, integrations.

## 7. Database Architecture

See `docs/DATABASE_ARCHITECTURE.md` and `docs/DATABASE_ER_DIAGRAM.md`. Entities for users, profiles, assignments, reports, consent, extraction, AI analysis, reviews, referrals, appointments, followups, notifications, priorities, audit.

## 8. API Architecture

See `docs/API_ARCHITECTURE.md`. Base path `/api/v1`; standard error shape; pagination; endpoint groups per domain.

## 9. Authentication and Authorization

See `docs/AUTHENTICATION_AND_SECURITY_ARCHITECTURE.md`. Session cookie + readable CSRF cookie; role-based and object-level permissions; patient isolation.

## 10. Document Storage and OCR

See `docs/DOCUMENT_STORAGE_AND_OCR_ARCHITECTURE.md`. Private storage; validation; OCR with Tesseract; visible failures.

## 11. AI Integration

See `docs/AI_INTEGRATION_ARCHITECTURE.md`. Backend-only Gemini; consent required; structured validation; simulated mode labelled.

## 12. Security and Privacy

See `docs/PRIVACY_AND_SECURITY_ARCHITECTURE.md`. Threat-oriented design; encryption; audit integrity; consent withdrawal.

## 13. Deployment Architecture

See `docs/DEPLOYMENT_ARCHITECTURE.md`. Dev/test/staging/prod environments; Docker + Nginx; health/readiness.

## 14. Environment Configuration

See `docs/ENVIRONMENT_CONFIGURATION.md` and `.env.example`.

## 15. Architecture Decisions

See `docs/architecture/decisions/` for ADRs 0001-0012.

## 16. Technical Risks

- No PostgreSQL/Gemini/Docker available to verify now.
- OCR quality depends on scan quality.
- Legal/compliance review pending.
- Node/Python version compatibility.

## 17. Future Scalability Considerations

- Horizontal scaling of FastAPI behind Nginx.
- Background workers for processing.
- Object storage for documents.
- Read replicas for analytics.
- Caching layer if needed.

## 18. Dependencies Between Components

- Frontend depends on API client and auth.
- Backend depends on DB, storage, OCR, AI.
- Processing depends on consent and storage.
- AI depends on extraction and consent.
- Analytics depends on all workflow data.

## 19. Implementation Sequence for Phases 4-20

Based on the traceability matrix roadmap:

- Phase 4: Authentication and authorization.
- Phase 5: Patient profiles.
- Phase 6: Report upload and storage.
- Phase 7: Consent management.
- Phase 8: PDF extraction and OCR.
- Phase 9: AI integration.
- Phase 10: Doctor review.
- Phase 11: Referrals.
- Phase 12: Appointments.
- Phase 13: Follow-ups.
- Phase 14: Administration and assignments.
- Phase 15: Operational prioritization.
- Phase 16: Notifications.
- Phase 17: Population analytics.
- Phase 18: Localization.
- Phase 19: Security hardening and deployment.
- Phase 20: Testing, QA, release readiness.

## 20. Document Index

- `PHASE_3_INITIAL_REVIEW.md`
- `TECHNOLOGY_STACK_DECISIONS.md`
- `SYSTEM_ARCHITECTURE.md`
- `FRONTEND_ARCHITECTURE.md`
- `BACKEND_ARCHITECTURE.md`
- `DATABASE_ARCHITECTURE.md`
- `DATABASE_ER_DIAGRAM.md`
- `API_ARCHITECTURE.md`
- `AUTHENTICATION_AND_SECURITY_ARCHITECTURE.md`
- `DOCUMENT_STORAGE_AND_OCR_ARCHITECTURE.md`
- `AI_INTEGRATION_ARCHITECTURE.md`
- `PRIVACY_AND_SECURITY_ARCHITECTURE.md`
- `DEPLOYMENT_ARCHITECTURE.md`
- `ENVIRONMENT_CONFIGURATION.md`
- `ARCHITECTURE_VALIDATION_REPORT.md`
- `docs/architecture/decisions/` (ADRs)
- `PHASE_3_COMPLETION_REPORT.md`
