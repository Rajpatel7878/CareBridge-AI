# Phase 17 Test Architecture

## 1. Overview

This document describes the automated testing and quality assurance framework for CareBridge AI across all test layers.

## 2. Test Pyramid Structure

### 2.1 Backend Tests (pytest)

- Framework: pytest 9.2.0
- Test organization: `backend/tests/`
- Fixture lifecycle:
  - `db_session`: function scope, creates in-memory SQLite, yields session, drop_all on teardown
  - `_reset_global_state`: autouse function, resets env and rate limiter after each test
  - `client`: `TestClient` with `get_db` override
- Standard pattern: each test receives `client: TestClient` and optionally `db_session`
- Markers: none currently used; all tests auto-discovered

### 2.2 Frontend Tests (Vitest)

- Framework: vitest 5.1.2 with jsdom
- Location: `frontend/src/test/`
- Mocking: `vi.mock('../services/apiClient', ...)` — all API calls go to mocks
- Component testing: `@testing-library/react` + `userEvent` for interactions
- File conventions: `*.test.tsx` or `*.test.ts`

### 2.3 E2E Tests (Playwright)

- Framework: `@playwright/test` 1.66.1
- Location: `frontend/e2e/`
- Requires live servers: backend on 127.0.0.1:8000, Vite on 127.0.0.1:5173
- Synthetic data only; all users/patients are test fixtures.
- Browser installation: `npx playwright install` required.

## 3. Test Data Strategy

### 3.1 Synthetic Data Only

- All test users have synthetic emails: `<role>@test.com` pattern.
- No real patient information in any test file.
- Emails used: `p@test.com`, `doc@test.com`, `a@test.com`, admin `ui.ph.admin@test.com`, etc.
- Unique identifiers: UUIDs generated per test session or fixtures with explicit IDs.

### 3.2 Database Isolation

- Backend uses in-memory SQLite per function (drop_all after each).
- Optional PostgreSQL if `TEST_DATABASE_URL` environment variable is set.
- All database state is ephemeral; no persistent data across test runs.

### 3.3 Test User Roles

- Patient: `p@test.com`, unverified by default
- Doctor: `doc@test.com`, verification status `pending` initially
- Admin: `ui.ph.admin@test.com`, verified

## 4. Quality Gate Commands (to be defined in PHASE_17_QUALITY_GATES.md)

### 4.1 Backend

```bash
# Run all tests
python -m pytest -q

# Run with coverage
python -m pytest --cov=app --cov-report=term-missing

# Lint
ruff check .

# Format check
ruff format --check .
```

### 4.2 Frontend

```bash
# Run tests
npm run test

# Lint
npm run lint

# TypeScript check
npx tsc --noEmit

# Format check
npx prettier --check .

# Production build
npm run build
```

### 4.3 E2E

```bash
# Install browsers (once)
npx playwright install

# Run E2E suite
npx playwright test

# Run specific phase suite
npx playwright test --project=chromium e2e/phase17.e2e.mjs
```

## 5. Dependencies

### 5.1 Backend (install if missing)

- `pytest-cov` for coverage
- No new runtime deps needed; existing conftest provides all fixtures

### 5.2 Frontend (install if missing)

- `@vitest/coverage-v8` for coverage reporting
- `@playwright/test` already in devDependencies

## 6. Known Environmental Blockers

- No Redis available in audit environment (test_redis_integration.py skipped)
- No PostgreSQL without TEST_DATABASE_URL set
- Real Gemini API not accessible
- Docker runtime not verified
- Frontend lint has 10 pre-existing warnings
- Full-repository Ruff has 17 (now 59) pre-existing errors

## 7. Phase Boundary

- Do NOT start Phase 18 work.
- Do NOT implement CI/CD pipelines.
- Do NOT remove or weaken existing tests.
- Do NOT use real patient data or real Gemini API calls.
