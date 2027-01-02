# Phase 17 Initial QA Audit

## 1. Audit Scope

This audit inspects the existing backend, frontend, and E2E test infrastructure for CareBridge AI before any Phase 17 changes.

## 2. Backend Test Architecture

- Location: `backend/tests/`
- Framework: pytest 9.2.0
- Test files:
  - `conftest.py` - shared fixtures
  - `test_health.py`
  - `test_auth.py`
  - `test_rate_limiter.py`
  - `test_redis_integration.py`
  - `test_admin_integration.py`
  - `test_doctor_integration.py`
  - `test_phase11_document_processing.py`
  - `test_phase12_ai.py`
  - `test_phase12_postgresql.py`
  - `test_phase13_operational_priority.py`
  - `test_phase14_population_health.py`
  - `test_phase16_security.py`

- Total backend tests: 260 passed, 4 skipped (verified run on 2026-12-30).
- Database strategy: in-memory SQLite by default; optional PostgreSQL via `TEST_DATABASE_URL`.
- Fixtures: function-scoped `db_session` with create_all/drop_all; autouse `_reset_global_state` resets settings and rate limiter.
- HTTP client: FastAPI `TestClient` with `get_db` override.

## 3. Frontend Test Architecture

- Location: `frontend/src/test/` plus `src/App.test.tsx`
- Framework: Vitest 5.1.2 with jsdom
- Test files:
  - `App.test.tsx`
  - `auth.integration.test.tsx`
  - `components.test.tsx`
  - `ai.components.test.tsx`
  - `doctor.components.test.tsx`
  - `priority.components.test.tsx`
  - `population.components.test.tsx`
  - `i18n.test.tsx`
- Total frontend tests: 77 passed (verified run on 2026-12-30).
- Mocking: `vi.mock('../services/apiClient', ...)` pattern.
- No coverage tooling configured for Vitest (no `@vitest/coverage-*` dependency).

## 4. E2E Test Architecture

- Location: `frontend/e2e/`
- Framework: Playwright (via node scripts, `.mjs`)
- Files:
  - `smoke.spec.ts`
  - `phase12.e2e.mjs`
  - `phase13.e2e.mjs`
  - `phase14.e2e.mjs`
  - `phase15.e2e.mjs`
- Requires running backend (127.0.0.1:8000) and Vite dev server (127.0.0.1:5173).
- Uses synthetic data and isolated test users.

## 5. Current Test Counts

| Layer | Tests | Status |
|---|---|---|
| Backend (pytest) | 260 passed, 4 skipped | Passing |
| Frontend (Vitest) | 77 passed | Passing |
| E2E (Playwright) | Not run in this audit | Pending |

## 6. Existing Test Coverage

Backend modules with dedicated tests:
- Authentication and authorization (test_auth.py, 33+ tests)
- Rate limiting (test_rate_limiter.py)
- Redis integration (test_redis_integration.py, skipped without Redis)
- Admin integration (test_admin_integration.py)
- Doctor integration (test_doctor_integration.py)
- Document processing (test_phase11_document_processing.py)
- AI and consent (test_phase12_ai.py)
- PostgreSQL compatibility (test_phase12_postgresql.py, skipped without TEST_DATABASE_URL)
- Operational priorities (test_phase13_operational_priority.py)
- Population health (test_phase14_population_health.py)
- Phase 16 security (test_phase16_security.py)

Frontend modules with dedicated tests:
- App routing and auth integration
- AI components
- Doctor components
- Priority components
- Population health components
- i18n parity (EN/HI)

## 7. Missing Test Categories / Gaps

Backend:
- Session expiration and restoration at the HTTP layer are partially covered; explicit session-expiry clock tests are limited.
- Object-level authorization coverage is good for patients; doctor reassignment access change could use explicit tests.
- Document processing: corrupted PDF, empty document, multi-page, temp-file cleanup, path traversal unit tests exist for storage; broader extraction failure states could be expanded.
- AI: prompt injection and unsafe output rejection are covered in test_phase12_ai.py; verify all listed in audit.
- Population health: backend aggregate tests exist; admin-only and no-leakage verified in E2E phase14.
- PostgreSQL behavior unverified in this environment (no TEST_DATABASE_URL).

Frontend:
- No coverage tooling configured.
- Many pages (patient profile, report upload, appointments, referrals, follow-ups, notifications, clinical notes) have limited or no dedicated component tests.
- Accessibility and keyboard navigation tests are not systematically present.
- Responsive layout tests are manual/E2E only.

E2E:
- phase12/13/14/15 scripts exist but require live servers; not executed in this audit.
- No unified `phase17.e2e.mjs` suite yet.

## 8. Flaky Tests

- No known flaky tests identified from static inspection.
- Potential flakiness: tests relying on ordering or shared mutable state; conftest resets global state per test which mitigates this.
- E2E scripts depend on seeded synthetic users and live servers; flakiness possible but not measured.

## 9. Duplicated Tests

- Frontend `auth.integration.test.tsx` and `App.test.tsx` may overlap on session restoration; review before adding more.
- Backend auth tests are comprehensive; no major duplication noted.

## 10. Untested Critical Workflows

- Full patient workflow end-to-end (upload -> consent -> analyze -> withdraw) is covered in E2E phase12 but not in automated backend integration as a single flow.
- Doctor reassignment changing access is not explicitly tested.
- Population health trend date-range validation is tested in frontend; backend invalid date ranges need verification.

## 11. Existing Infrastructure Limitations

1. 17 pre-existing full-repository Ruff errors (now reported as 59 by current ruff; discrepancy tracked).
2. 10 pre-existing frontend lint warnings.
3. Docker runtime verification pending.
4. Real Gemini API verification pending.
5. PostgreSQL availability depends on environment.
6. Phase 16 retention and data-rights gaps.
7. TLS and production secrets configuration pending.
8. No approved production backup/restore procedure.
9. No pytest-cov / coverage package installed.
10. No frontend coverage tooling installed.

## 12. Recommended Improvements

- Install and configure pytest-cov and @vitest/coverage-v8 for baseline measurement.
- Add targeted backend tests for session expiry, doctor reassignment, invalid date ranges.
- Add frontend component tests for patient/doctor/admin key pages.
- Create phase17 E2E suite reusing existing helpers.
- Document quality gate commands.
- Establish justified coverage thresholds after baseline measurement.

## 13. Audit Conclusion

The application has substantial existing test coverage (260 backend + 77 frontend). Phase 17 will focus on gap-filling, coverage reporting, E2E consolidation, and documentation without weakening existing tests.
