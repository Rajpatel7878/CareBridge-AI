# Phase 17 Quality Gates

## 1. Backend Commands

| Gate | Command | Notes |
|---|---|---|
| Full test suite | `python -m pytest -q` | 260 passed, 4 skipped (2026-12-30) |
| Coverage | `python -m pytest --cov=app --cov-report=term-missing` | pytest-cov required |
| Lint | `ruff check .` | 59 errors found (includes pre-existing) |
| Format check | `ruff format --check .` | To be run after ruff-format is configured |

## 2. Frontend Commands

| Gate | Command | Notes |
|---|---|---|
| Tests | `npm run test` | 77 passed (2026-12-30) |
| Lint | `npm run lint` | 10 pre-existing warnings |
| TypeScript | `npx tsc --noEmit` | To be executed |
| Format check | `npx prettier --check .` | To be executed |
| Production build | `npm run build` | To be executed |

## 3. E2E Commands

| Gate | Command | Notes |
|---|---|---|
| Install browsers | `npx playwright install` | One-time setup |
| Run E2E | `npx playwright test` | Requires live servers |
| Phase 17 E2E | `npx playwright test --project=chromium e2e/phase17.e2e.mjs` | To be created |

## 4. Proposed Thresholds

- Backend overall: >= 70% line coverage (baseline pending measurement).
- Backend critical modules: >= 85% (auth, documents, consent, admin).
- Frontend overall: >= 60% line coverage (baseline pending measurement).
- Frontend critical components: >= 75%.
- Ruff lint: zero new errors beyond pre-existing 17 (now 59). Do not introduce new violations.
- Prettier format: zero failing checks.

## 5. Dependencies Required

- Backend: `pytest-cov` installed
- Frontend: `@vitest/coverage-v8` installed, Playwright browsers installed

## 6. Known Blockers

- 17 (now 59) full-repository Ruff errors pre-exist.
- 10 pre-existing frontend lint warnings.
- Docker runtime not verified.
- Real Gemini API not available.
- PostgreSQL availability depends on environment.

## 7. CI-Readiness

Commands documented here should be used in Phase 19 when CI/CD is implemented. Phase 17 does not implement production CI/CD pipeline.
