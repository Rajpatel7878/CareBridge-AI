# Phase 12 Test Report

Date: 2026-12-27 (remediation update)

## 1. Environment

- Backend: Python 3.11.9, backend `.venv`; FastAPI TestClient; SQLite in-memory
  for standard runs; isolated PostgreSQL 17.12 for PostgreSQL runs.
- Frontend: Node/npm present; Vitest 5.1.2, jsdom; TypeScript build; ESLint;
  Prettier; Playwright 1.66.1 with Chromium.
- OCR: Tesseract 5.4.0.20240606, pypdfium2 5.16.1, Pillow 13.0.0,
  pytesseract 0.3.13, pypdf 7.4.2.
- Data: synthetic only. No real patient data, no real Gemini calls.

## 2. Backend tests

### Full pytest suite (SQLite)

```
cd backend
.venv/Scripts/python.exe -m pytest -q
```

Result:

```
184 passed, 4 skipped, 4 warnings in 92.82s
```

The 4 skipped tests are PostgreSQL-only tests (`test_phase12_postgresql.py`)
when `TEST_DATABASE_URL` is not PostgreSQL. Warnings are existing FastAPI
`on_event` deprecation warnings.

### Phase 11 tests (synthetic fixtures, OCR runtime executed)

```
cd backend
.venv/Scripts/python.exe -m pytest tests/test_phase11_document_processing.py -q
```

Result: `15 passed, 4 warnings in 6.22s`.

Includes scanned-PDF OCR success, multipage scanned OCR, mixed PDF, image OCR
success, text PDF, empty/corrupt/unsupported, dependency-unavailable, page limit,
image pixel limit, upload persistence/original preservation, failure persistence.
Success tests executed on this host with Tesseract installed; not skipped.

### Phase 12 AI tests

52 tests in `backend/tests/test_phase12_ai.py`: consent, authorization, provider
factory/safety, mocked provider errors/retries, schema/safety validation,
prompt-injection defenses, simulated mode, rate limits, CSRF, key leakage,
failure persistence/history/reuse, SQLite Alembic upgrade. All passed in the
full run and PostgreSQL run.

### PostgreSQL tests

Dedicated file: `backend/tests/test_phase12_postgresql.py` (4 tests):
multiple analyses/relationships, consent history/withdrawal/regrant,
constraints/indexes/cascade, rollback/persistence via new engine.

Command:

```
cd backend
TEST_DATABASE_URL=postgresql+psycopg://postgres@127.0.0.1:55432/carebridge_tests \
DATABASE_URL=postgresql+psycopg://postgres@127.0.0.1:55432/carebridge_tests \
ENVIRONMENT=testing .venv/Scripts/python.exe -m pytest \
  tests/test_phase11_document_processing.py tests/test_phase12_ai.py tests/test_phase12_postgresql.py -q
```

Result:

```
71 passed, 4 warnings in 58.79s
```

(15 Phase 11 + 52 Phase 12 AI + 4 PostgreSQL-specific = 71.)

### Migrations

- Fresh SQLite migration test inside pytest:
  `test_alembic_upgrade_head_on_temp_sqlite` passed.
- Dev SQLite `alembic current`: `f1a2b3c4d5e6 (head)`.
- Fresh PostgreSQL DB: ` -> 38389878869f -> c6c40bdf8b4e -> 4461efd8e40f ->
  8f33355c0ccf -> f1a2b3c4d5e6`; current head.
- PostgreSQL upgrade from previous revision: `8f33355c0ccf -> f1a2b3c4d5e6`
  passed.
- Schema inspection confirmed FK actions, non-unique report index, new columns.

### Backend lint/format

```
.venv/Scripts/python.exe -m ruff check app/ tests/test_phase11_document_processing.py tests/test_phase12_ai.py tests/test_phase12_postgresql.py tests/conftest.py
All checks passed!

.venv/Scripts/python.exe -m ruff format --check app/services/document_processing.py app/core/config.py tests/test_phase11_document_processing.py tests/test_phase12_postgresql.py tests/conftest.py
5 files already formatted
```

Note: `ruff check app/ tests/` over all untouched historical test files still
reports 24 pre-existing issues in unrelated files; those were not modified.

## 3. Frontend tests

### Unit/component tests

```
cd frontend
npm run test
```

Result:

```
Test Files  6 passed (6)
     Tests  49 passed (49)
```

(40 existing + 8 AI component tests + 1 new auth session-restore regression test.)

### Lint

`npm run lint` -> `10 problems (0 errors, 10 warnings)`; all warnings are
pre-existing in untouched files.

### Prettier

```
npx prettier --check \
  src/components/ai/ReportAIPanel.tsx src/components/layout/TopNav.tsx \
  src/layouts/PatientLayout.tsx src/layouts/DoctorLayout.tsx \
  src/context/AuthContext.tsx src/pages/patient/PatientReportsPage.tsx \
  src/pages/doctor/DoctorReportsPage.tsx src/services/apiClient.ts \
  src/i18n/en.json src/i18n/hi.json src/test/ai.components.test.tsx \
  e2e/phase12.e2e.mjs
```

Result: `All matched files use Prettier code style!`

Whole-project Prettier baseline drift (97 untouched files reported previously)
was not reformatted, per instruction not to reformat the entire project.

### TypeScript/build

`npm run build` (`tsc -b && vite build`): success (`✓ built in ...`).

## 4. Runtime verification results

| Area | Result |
| --- | --- |
| OCR runtime (Tesseract + pypdfium2) | Verified on this host; 15 Phase 11 tests passed incl. scanned PDF and image OCR success. |
| PostgreSQL migration + tests | Verified on isolated PostgreSQL 17.12; 71 tests passed; fresh + upgrade migrations passed. |
| Nginx same-origin runtime | Verified; 25/25 checks passed (cookies, CSRF, upload, consent, withdrawal, analysis history, authz, logout, session expiry). |
| Browser E2E (Playwright) | Verified; 27/27 checks passed; desktop 1280px and mobile 390px screenshots inspected. |
| Real Gemini provider | **BLOCKED — not executed** (no new key; old key revocation unverifiable). Mocked provider/error/security tests passed. |

## 5. Not run / blockers

- Controlled real Gemini request and real timeout/rate-limit/invalid-key runtime
  checks against Google: not run (blocked pending key revocation and new key).
- Linux Tesseract install path: documented, not executed on this Windows host.
- Whole-project Prettier baseline drift remains untouched by design.
