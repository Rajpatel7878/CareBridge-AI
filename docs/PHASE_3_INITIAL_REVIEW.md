# Phase 3 Initial Review - CareBridge AI

## 1. Purpose

This document records the review of the Phase 1 foundation and Phase 2 requirements before architecture finalization. It identifies the current repository state, existing technical decisions, missing decisions, conflicts, and risks.

## 2. Documents Reviewed

### Phase and foundation documents
- `docs/PHASE_1_COMPLETION_REPORT.md`
- `docs/PHASE_2_COMPLETION_REPORT.md`
- `docs/PHASE_2_INITIAL_REVIEW.md`
- `docs/INITIAL_PROJECT_AUDIT.md`
- `docs/INITIAL_ARCHITECTURE.md`
- `docs/DEVELOPMENT_SETUP.md`
- `docs/SECURITY_BASELINE.md`
- `README.md`

### Phase 2 requirements documents
- `docs/PRODUCT_REQUIREMENTS.md`
- `docs/USER_ROLES_AND_PERMISSIONS.md`
- `docs/USER_JOURNEYS.md`
- `docs/HEALTHCARE_WORKFLOWS.md`
- `docs/AI_AND_MEDICAL_DOCUMENT_REQUIREMENTS.md`
- `docs/OPERATIONAL_PRIORITY_REQUIREMENTS.md`
- `docs/NOTIFICATION_AND_AUDIT_REQUIREMENTS.md`
- `docs/POPULATION_HEALTH_REQUIREMENTS.md`
- `docs/NON_FUNCTIONAL_REQUIREMENTS.md`
- `docs/PROTOTYPE_VS_PRODUCTION.md`
- `docs/ACCEPTANCE_CRITERIA.md`
- `docs/REQUIREMENTS_TRACEABILITY_MATRIX.md`
- `docs/REQUIREMENTS_RISK_REGISTER.md`

### Missing documents
- No `PRODUCT_REQUIREMENTS.md` schema detail beyond prose. No database schema exists yet.
- No OpenAPI contract beyond FastAPI defaults. No Nginx configuration exists.
- No CI/CD pipeline configuration exists.
- No `docs/architecture/` directory existed before Phase 3.

## 3. Current Repository Structure

```
carebridge-ai/
├── .env.example
├── .gitignore
├── README.md
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── api/
│   │   │   ├── health.py
│   │   │   └── router.py
│   │   ├── core/
│   │   │   └── config.py
│   │   ├── models/        (empty)
│   │   ├── schemas/       (empty)
│   │   ├── services/      (empty)
│   │   └── utils/
│   │       └── logging.py
│   ├── requirements.txt
│   └── tests/
│       └── test_health.py
├── docs/
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── main.tsx
│   │   ├── components/
│   │   ├── context/
│   │   ├── hooks/
│   │   ├── layouts/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── styles/
│   │   ├── test/
│   │   └── types/
│   └── ...
├── infrastructure/
│   └── nginx/             (empty)
└── scripts/               (empty)
```

## 4. Existing Technical Foundation

### Frontend
- React 19.3.1, React DOM 19.3.1.
- Vite 8.4.5, TypeScript ~5.7.0, Tailwind CSS 4.x.
- React Router DOM 7.18.8, Lucide React 1.96.0.
- ESLint 10, Prettier 3.10, Vitest 5.1.2, Testing Library 16.3.
- Single route `/` rendering `HomePage` inside `MainLayout`.
- No API client, form library, validation library, state management, or localization yet.

### Backend
- Python 3.11.9, FastAPI 0.168.4, Uvicorn 0.58.0, Pydantic 2.14.4.
- python-dotenv 1.2.4, pytest 9.2.0, httpx 0.29.0, ruff 0.17.8.
- `/health` and `/ready` endpoints return HTTP 200 with expected JSON.
- Config uses `os.getenv` with safe defaults; no database, auth, or storage settings.
- Logging uses stdout with a simple format.
- No SQLAlchemy, Alembic, or database driver installed.

### Infrastructure
- `infrastructure/nginx/` is empty.
- No Docker or Docker Compose files exist.
- Docker is not available in the development environment.

## 5. Requirements That Influence Architecture

- Three roles: Patient, Doctor, Administrator, with a permission matrix in `docs/USER_ROLES_AND_PERMISSIONS.md`.
- Patient-to-doctor assignment with history; doctor verification by administrators.
- Medical document upload (PDF, JPG, JPEG, PNG, scanned PDFs) with private storage.
- Consent required before AI processing; withdrawal blocks new processing.
- OCR for scanned reports with visible failure status.
- Gemini AI backend-only integration with structured response validation.
- Extracted facts, AI explanations, and doctor decisions must remain separate.
- Explainable operational prioritization with mandatory override reasons.
- Notifications for workflow events.
- Audit events for sensitive operations.
- Aggregate population analytics without unnecessary PII.
- English and Hindi localization.
- Synthetic data in development; no real patient data.

## 6. Existing Architectural Decisions

1. Nginx + FastAPI same-origin architecture is the intended production direction (documented in `docs/INITIAL_ARCHITECTURE.md`).
2. Frontend and backend run on separate ports in development (5173 and 8000).
3. Python 3.11 selected over 3.14 for compatibility.
4. TypeScript downgraded to ~5.7 for tooling compatibility.
5. No authentication, database, Gemini, OCR, or healthcare workflows in Phase 1.
6. `.env.example` contains placeholders only.
7. No real patient data or secrets in the repository.
8. FastAPI uses deprecated `on_event` handlers (to migrate to lifespan later).

## 7. Missing Decisions

The following decisions are not yet made and must be finalized in Phase 3:

1. Database connection strategy and ORM (SQLAlchemy + Alembic selected as preferred, not yet installed).
2. Authentication mechanism (session cookie vs JWT) and token lifetime.
3. CSRF implementation details (double-submit cookie vs synchronizer token).
4. File storage backend (local filesystem vs object storage) and naming scheme.
5. OCR engine selection and its hosting (local Tesseract vs cloud).
6. AI SDK choice (`google-generativeai` vs `google-genai`) and model name.
7. Background processing approach (in-process tasks vs Celery/RQ/Arq).
8. Frontend state management (React context vs external store).
9. Internationalization library (react-i18next vs alternatives).
10. Form handling library (React Hook Form + Zod) installation timing.
11. Malware scanning integration point.
12. Backup and recovery tooling.
13. CI/CD platform choice (GitHub Actions assumed).
14. Exact file size and MIME type limits.
15. Data retention and deletion periods.

## 8. Conflicts or Inconsistencies

1. `docs/REQUIREMENTS_TRACEABILITY_MATRIX.md` describes Phase 3 as "Data model and persistence", while the Phase 3 prompt describes Phase 3 as "Architecture and technical design finalization". The roadmap is a planning baseline; Phase 3 scope follows the current prompt. This is recorded as an assumption.
2. `backend/app/core/config.py` does not expose database, storage, auth, or AI settings. These will be added when those features are implemented, not in Phase 3.
3. `frontend/package.json` does not include React Hook Form, Zod, or an i18n library. These will be added in the phases that need them.
4. FastAPI `on_event` is deprecated; migration to lifespan is deferred to a later phase to avoid scope creep.
5. The Vite dev server runs on port 5173 and the backend on 8000; same-origin Nginx routing is deferred to deployment phase.

## 9. Risks Requiring Attention

1. No database server is installed; PostgreSQL compatibility cannot be verified in this environment.
2. Docker is unavailable; deployment architecture is designed but not executed.
3. Gemini API key is not available; AI integration is designed but not verified.
4. OCR quality depends on scan quality and engine choice; limitations must be documented.
5. Legal and compliance review has not occurred; applicable Indian data-protection obligations are design constraints only.
6. Node.js v26 is very new; tooling compatibility risks exist.
7. Python 3.14 is installed but 3.11 is selected; developers must use `py -3.11`.

## 10. Conclusion

The foundation is stable and consistent. No blocking conflicts exist. Phase 3 can proceed to finalize architecture and technical design. Unresolved items are documented as assumptions and risks rather than invented decisions.
