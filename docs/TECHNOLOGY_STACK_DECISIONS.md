# Technology Stack Decisions - CareBridge AI

## 1. Purpose

This document finalizes the technology stack for CareBridge AI based on the Phase 1 foundation and Phase 2 requirements. It explains why each technology is selected, its responsibility, alternatives considered, compatibility requirements, and known limitations.

## 2. Guiding Principles

1. Reuse the Phase 1 foundation unless requirements justify a change.
2. Prefer mature, well-supported libraries over novel ones.
3. Keep the stack small; do not add dependencies for appearance.
4. Separate development, testing, staging, and production concerns.
5. Preserve the Nginx + FastAPI same-origin architecture.
6. Use synthetic data only in development.

## 3. Frontend

### React 19
- Why selected: Already in Phase 1; component model fits role-based dashboards; large ecosystem.
- Responsibility: Render user interface, manage client-side routing, call backend APIs.
- Alternatives considered: Vue, Svelte, Angular. Rejected to preserve Phase 1 investment and team familiarity.
- Compatibility: Node.js 22+ (v26 in dev), TypeScript ~5.7.
- Limitations: Requires careful state management for larger apps; no built-in form or validation.

### Vite 8
- Why selected: Already in Phase 1; fast dev server and HMR; native ESM.
- Responsibility: Dev server, production bundling, asset handling.
- Alternatives considered: Webpack, Parcel, Next.js. Rejected for simplicity and speed.
- Compatibility: Node.js 18+.
- Limitations: SSR not needed; configuration differs from Webpack.

### TypeScript ~5.7
- Why selected: Already in Phase 1; type safety for API contracts and components.
- Responsibility: Static type checking across frontend code.
- Alternatives considered: JavaScript. Rejected for maintainability.
- Compatibility: typescript-eslint and Vite.
- Limitations: Node.js v26 may cause tooling edge cases; version pinned to ~5.7.

### Tailwind CSS 4
- Why selected: Already in Phase 1; utility-first styling; responsive design.
- Responsibility: Styling and responsive layout.
- Alternatives considered: CSS Modules, styled-components. Rejected for speed and consistency.
- Compatibility: `@tailwindcss/vite` plugin.
- Limitations: Class-heavy markup; design tokens managed in CSS.

### React Router 7
- Why selected: Already in Phase 1; declarative routing; role-based navigation support.
- Responsibility: Client-side routing and layout composition.
- Alternatives considered: TanStack Router. Rejected to preserve Phase 1.
- Compatibility: React 19.
- Limitations: No data loading conventions; loaders/actions not used initially.

### Lucide React
- Why selected: Already in Phase 1; consistent icon set.
- Responsibility: Icons across the UI.
- Alternatives considered: Heroicons, FontAwesome. Rejected for consistency.
- Compatibility: React 19.
- Limitations: Icon set size; tree-shaking needed.

### React Hook Form (planned, not yet installed)
- Why selected: Performant form handling; minimal re-renders; good integration with Zod.
- Responsibility: Form state, validation wiring, submission handling.
- Alternatives considered: Formik. Rejected for bundle size and performance.
- Compatibility: React 19.
- Limitations: To be installed in the phase that first needs forms (Phase 5).

### Zod (planned, not yet installed)
- Why selected: Schema-based validation; shared mental model with backend Pydantic.
- Responsibility: Client-side validation and type inference.
- Alternatives considered: Yup, Joi. Rejected for TypeScript-first design.
- Compatibility: React Hook Form via resolver.
- Limitations: To be installed when form validation begins (Phase 5).

### react-i18next (planned, not yet installed)
- Why selected: Mature i18n for React; supports English and Hindi; lazy loading.
- Responsibility: Translation management and language switching.
- Alternatives considered: react-intl. Rejected for simpler setup and community size.
- Compatibility: React 19.
- Limitations: To be installed in Phase 18; translation files must be maintained.

## 4. Backend

### Python 3.11
- Why selected: Already in Phase 1; ecosystem compatibility; avoids 3.14 issues.
- Responsibility: Runtime for FastAPI and tooling.
- Alternatives considered: Python 3.12/3.13. 3.11 retained for stability and tested environment.
- Compatibility: All selected libraries support 3.11.
- Limitations: 3.14 is installed on dev machines; must invoke `py -3.11`.

### FastAPI
- Why selected: Already in Phase 1; async support; automatic OpenAPI docs; Pydantic integration.
- Responsibility: HTTP API, routing, dependency injection, validation.
- Alternatives considered: Django, Flask. Rejected for performance and type-driven design.
- Compatibility: Python 3.11, Pydantic 2.x.
- Limitations: Async discipline required; blocking calls must be avoided or offloaded.

### Pydantic 2
- Why selected: Already in Phase 1; validation and serialization; settings management.
- Responsibility: Request/response schemas and configuration validation.
- Alternatives considered: Marshmallow. Rejected for performance and FastAPI integration.
- Compatibility: FastAPI 0.168+.
- Limitations: v2 breaking changes from v1; migration care needed.

### Uvicorn
- Why selected: Already in Phase 1; ASGI server for FastAPI.
- Responsibility: Serve the application; handle HTTP and WebSocket.
- Alternatives considered: Hypercorn. Rejected for maturity.
- Compatibility: FastAPI.
- Limitations: Production should use a process manager (gunicorn with uvicorn workers) or container orchestration.

### SQLAlchemy 2 (planned, not yet installed)
- Why selected: Mature ORM; supports PostgreSQL and SQLite; async support.
- Responsibility: Database models, queries, transactions.
- Alternatives considered: Tortoise ORM, Prisma. Rejected for maturity and ecosystem.
- Compatibility: Python 3.11, Alembic.
- Limitations: To be installed in Phase 4 (data model phase); async patterns must be consistent.

### Alembic (planned, not yet installed)
- Why selected: Standard migration tool for SQLAlchemy.
- Responsibility: Schema migrations and versioning.
- Alternatives considered: Manual migrations. Rejected for safety.
- Compatibility: SQLAlchemy 2.
- Limitations: Migration scripts must be reviewed; destructive changes avoided.

## 5. Database

### PostgreSQL (production)
- Why selected: Robust relational database; strong consistency; supports JSON and full-text search if needed.
- Responsibility: Persist all application data in production.
- Alternatives considered: MySQL, MongoDB. Rejected for relational fit and ecosystem.
- Compatibility: SQLAlchemy, asyncpg or psycopg.
- Limitations: Not installed in dev environment; cannot be verified locally now.

### SQLite (development and selected tests)
- Why selected: Zero setup; fast tests; compatible via SQLAlchemy.
- Responsibility: Local development and isolated tests.
- Alternatives considered: In-memory only. Rejected for realistic testing.
- Compatibility: SQLAlchemy with same models; PostgreSQL-specific features avoided or guarded.
- Limitations: Concurrency and type differences; tests must verify PostgreSQL compatibility where critical.

## 6. Document Processing

### pypdf (planned, not yet installed)
- Why selected: Pure Python; no external binary; good for text-based PDFs.
- Responsibility: Extract text from readable PDFs.
- Alternatives considered: pdfminer.six, PyMuPDF. PyMuPDF is faster but has licensing considerations; pypdf is simpler and MIT-licensed.
- Compatibility: Python 3.11.
- Limitations: Poor results on scanned PDFs; no OCR; complex layouts may lose structure.

### Pillow (planned, not yet installed)
- Why selected: Standard image processing library for Python.
- Responsibility: Image validation, resizing, format conversion, preprocessing for OCR.
- Alternatives considered: OpenCV. Rejected for heavier dependency.
- Compatibility: Python 3.11.
- Limitations: Memory usage for large images; must enforce size limits.

### pytesseract + Tesseract (planned, not yet installed)
- Why selected: Mature open-source OCR; supports multiple languages including English and Hindi.
- Responsibility: OCR for scanned PDFs and images.
- Alternatives considered: cloud OCR (Google Vision, AWS Textract). Deferred for cost and data-residency considerations; Tesseract is local and privacy-friendly.
- Compatibility: Requires Tesseract binary installed on host/container.
- Limitations: Accuracy varies with scan quality; Hindi OCR requires appropriate language data; not yet verified in this environment.

### pdf2image (planned, not yet installed)
- Why selected: Converts PDF pages to images for OCR processing.
- Responsibility: Scanned PDF handling.
- Alternatives considered: PyMuPDF rendering. Rejected for separation of concerns.
- Compatibility: Requires poppler-utils.
- Limitations: Adds system dependency; must be containerized.

### python-magic (planned, not yet installed)
- Why selected: File signature validation beyond extension checks.
- Responsibility: MIME type detection.
- Alternatives considered: filetype library. Either acceptable; python-magic is common.
- Compatibility: Requires libmagic.
- Limitations: System dependency; fallback to extension check if unavailable.

### Malware scanning integration point
- A scanning step is defined in the document workflow. ClamAV (or a cloud scanning service) is the integration point. Not installed; to be configured in deployment phase. Scanning is optional in development with synthetic files.

## 7. AI Integration

### Gemini API (backend only)
- Why selected: Required by project; strong text understanding; structured output support.
- Responsibility: Generate labelled explanations from extracted report text.
- Alternatives considered: OpenAI, Anthropic. Rejected because Gemini is specified by project requirements.
- Compatibility: HTTP API; Python SDK available.
- Limitations: External dependency; availability and latency vary; API key must be secured; not verified in this environment.

### google-genai or google-generativeai SDK (planned, not yet installed)
- Why selected: Official client for Gemini.
- Responsibility: API communication, request/response handling.
- Alternatives considered: Raw HTTP. SDK preferred for maintainability.
- Compatibility: Python 3.11.
- Limitations: SDK version and API changes; must pin versions; structured output validation still required.

### Pydantic for structured AI responses
- Why selected: Validate AI output against a strict schema; reject malformed responses.
- Responsibility: Response validation and type safety.
- Alternatives considered: Manual JSON parsing. Rejected for safety.
- Compatibility: Pydantic 2.
- Limitations: Model may return invalid JSON; must handle gracefully.

## 8. Infrastructure

### Docker and Docker Compose (planned, not yet created)
- Why selected: Reproducible environments; standard deployment approach.
- Responsibility: Containerize frontend, backend, database, and Nginx.
- Alternatives considered: Podman, bare metal. Docker is standard and specified.
- Compatibility: Docker not available in dev environment; designs are prepared for later execution.
- Limitations: Cannot be verified now.

### Nginx
- Why selected: Reverse proxy and static file serving; same-origin routing.
- Responsibility: Serve frontend assets, route `/api/*` to FastAPI, terminate TLS.
- Alternatives considered: Traefik, Caddy. Nginx is standard and specified.
- Compatibility: Containerized deployment.
- Limitations: Configuration must be tested; CSRF cookie behavior depends on it.

### GitHub Actions (planned)
- Why selected: Repository hosted on GitHub; integrated CI/CD.
- Responsibility: Run tests, lint, build, and (later) deploy.
- Alternatives considered: GitLab CI, Jenkins. GitHub Actions matches repository platform.
- Compatibility: GitHub-hosted runners.
- Limitations: Not yet configured; workflow files to be added in Phase 20.

## 9. Supporting Libraries (planned)

- `python-dotenv`: Already used for config; retained.
- `httpx`: Already used for tests; retained for async HTTP if needed.
- `ruff`: Already used; retained for lint and format.
- `pytest`: Already used; retained.

## 10. Summary Table

| Layer | Technology | Status |
|---|---|---|
| Frontend framework | React 19 | Installed |
| Frontend build | Vite 8 | Installed |
| Frontend language | TypeScript 5.7 | Installed |
| Frontend styling | Tailwind CSS 4 | Installed |
| Frontend routing | React Router 7 | Installed |
| Frontend icons | Lucide React | Installed |
| Frontend forms | React Hook Form | Planned |
| Frontend validation | Zod | Planned |
| Frontend i18n | react-i18next | Planned |
| Backend runtime | Python 3.11 | Installed |
| Backend framework | FastAPI | Installed |
| Backend validation | Pydantic 2 | Installed |
| Backend server | Uvicorn | Installed |
| Backend ORM | SQLAlchemy 2 | Planned |
| Backend migrations | Alembic | Planned |
| Database (prod) | PostgreSQL | Planned |
| Database (dev/test) | SQLite | Planned |
| PDF extraction | pypdf | Planned |
| Image processing | Pillow | Planned |
| OCR | pytesseract + Tesseract | Planned |
| Scanned PDF | pdf2image | Planned |
| File type check | python-magic | Planned |
| Malware scan | ClamAV (integration point) | Planned |
| AI | Gemini API | Planned |
| AI client | google-genai | Planned |
| Containers | Docker + Compose | Planned |
| Reverse proxy | Nginx | Planned |
| CI/CD | GitHub Actions | Planned |
