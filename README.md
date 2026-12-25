# CareBridge AI

Population Health Management platform - connecting every patient to the care they need.

## Technology Stack

**Frontend:** React + Vite + TypeScript + Tailwind CSS
**Backend:** FastAPI + Uvicorn + Python 3.11
**Styling:** Tailwind CSS (JIT)
**Routing:** React Router DOM
**Icons:** Lucide React
**Testing:** Vitest + React Testing Library (frontend); Pytest + httpx (backend)
**Linting/Format:** ESLint + Prettier (frontend); Ruff (backend)
**Virtual Env:** Python venv (backend)

## Repository Structure

```
carebridge-ai/
├── docs/              # Documentation
├── frontend/          # React + Vite frontend
│   ├── src/
│   │   ├── components/   # Reusable UI components
│   │   ├── pages/        # Page components
│   │   ├── layouts/      # Layout wrappers
│   │   ├── hooks/        # Custom React hooks
│   │   ├── services/     # API/services wrappers
│   │   ├── context/      # React context providers
│   │   ├── types/        # TypeScript type definitions
│   │   ├── assets/       # Images, fonts
│   │   └── styles/       # CSS / Tailwind
│   ├── package.json
│   ├── tsconfig.json
│   └── vite.config.ts
├── backend/           # FastAPI backend
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py       # FastAPI app initialization
│   │   ├── core/
│   │   │   └── config.py # Environment configuration
│   │   ├── api/
│   │   │   ├── router.py   # API router aggregator
│   │   │   └── health.py   # /health, /ready endpoints
│   │   ├── models/         # Pydantic models (future phases)
│   │   ├── schemas/        # Pydantic schemas (future phases)
│   │   ├── services/       # Business logic (future phases)
│   │   └── utils/          # Utilities, logging
│   ├── requirements.txt
│   ├── tests/
│   │   └── test_health.py
│   ├── .venv/              # Python virtual environment
│   └── pyproject.toml      # Optional: Ruff config
├── infrastructure/       # Nginx config (future)
│   └── nginx/
├── docs/INITIAL_PROJECT_AUDIT.md
├── docs/INITIAL_ARCHITECTURE.md
├── docs/DEVELOPMENT_SETUP.md
├── docs/SECURITY_BASELINE.md
├── docs/PHASE_1_COMPLETION_REPORT.md
├── .env.example          # Environment variable placeholders
├── .gitignore
├── README.md
└── scripts/              # Helper scripts (future)
```

## Prerequisites

- **Node.js** v22+ (or compatible v18+)
- **npm** v10+ (or yarn/pnpm)
- **Python** 3.11+ (installed via py.exe on Windows)
- **Git** 2.55+

## Installation (Windows)

### Frontend

1. Install Node.js dependencies:

   ```bash
   cd frontend
   npm install
   ```

2. Run development server:

   ```bash
   cd frontend
   npm run dev
   ```

   - Opens at `http://localhost:5173`

3. Run tests:

   ```bash
   cd frontend
   npm run test
   ```

4. Run lint:

   ```bash
   cd frontend
   npm run lint
   ```

5. Run TypeScript check:

   ```bash
   cd frontend
   npm run build
   ```

6. Run production build:

   ```bash
   cd frontend
   npm run build
   ```

### Backend

1. Create and activate Python virtual environment:

   ```bash
   cd backend
   py -3.11 -m venv .venv
   .venv\Scripts\activate
   ```

2. Install requirements:

   ```bash
   cd backend
   pip install -r requirements.txt
   ```

3. Start Uvicorn:

   ```bash
   cd backend
   .venv\Scripts\activate
   .venv\Scripts\python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

   - API available at `http://localhost:8000`

4. Run backend tests:

   ```bash
   cd backend
   .venv\Scripts\python -m pytest
   ```

5. Run lint:

   ```bash
   cd backend
   .venv\Scripts\ruff check .
   ```

6. Run formatting:

   ```bash
   cd backend
   .venv\Scripts\ruff format .
   ```

### Environment Configuration

1. Copy the example environment file:

   ```bash
   copy .env.example .env
   ```

2. Edit `.env` with your local values. All placeholders are safe for development.

   - `APP_NAME`, `APP_VERSION`, `ENVIRONMENT`, `DEBUG`, `LOG_LEVEL`
   - `VITE_API_BASE_URL` (frontend proxy target)

## Test Commands

- **Frontend:** `npm run test` — runs vitest with jsdom
- **Backend:** `python -m pytest` — runs pytest with httpx TestClient
- **Both:** Verify `/health` returns `200 {"status":"ok","message":"Backend process is running"}`
- **Both:** Verify `/ready` returns `200 {"status":"ready","message":"Application has completed basic initialization"}`

## Documentation

- `docs/INITIAL_PROJECT_AUDIT.md` — Environment audit and decisions
- `docs/INITIAL_ARCHITECTURE.md` — Architecture overview, component responsibilities, communication flow
- `docs/DEVELOPMENT_SETUP.md` — Local development instructions for Windows (this file)
- `docs/SECURITY_BASELINE.md` — Secret handling, environment configuration, Git exclusion rules
- `docs/PHASE_1_COMPLETION_REPORT.md` — Phase 1 work summary and verification results