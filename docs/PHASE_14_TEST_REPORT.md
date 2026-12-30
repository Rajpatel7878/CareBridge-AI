# Phase 14 Test Report — Population Health Intelligence and Localization

Date: 2026-12-29
Environment: Windows 11 host, Git Bash, Python 3.14 (`py -3`), Node/Vite frontend, Playwright 1.66.1, PostgreSQL 17.12 temporary cluster.

All tests used synthetic data only. No real patient data was used.

## 1. Backend tests

### 1.1 Focused Phase 14 suite

Command:

```bash
cd backend && py -3 -m pytest -q tests/test_phase14_population_health.py
```

Observed result:

```
31 passed, 1245 warnings in 9.99s
```

Coverage in `backend/tests/test_phase14_population_health.py`:

- Unit tests for every summary metric, rates and empty-database null rates.
- Follow-up overdue boundary at exactly `now` vs one second later.
- Inconsistent/missing data behavior (pending report with reviewed row,
  completed status without timestamp and vice versa, duplicate current
  assessments, unexpected status preservation).
- Workflow distribution counts and operational workload total.
- Referral/appointment aggregates and null rates for empty data.
- Priority distribution current statuses only, unassessed count, empty data.
- Small-group suppression helper: hide, combine, below-threshold combined,
  custom threshold.
- Breakdown unavailable response and invalid dimension rejection.
- Date range resolution for 7d/30d/90d/12m (bucket counts and monthly labels).
- Custom range validation: required dates, start>end, future, >366 days,
  invalid range key, dates rejected on fixed ranges.
- Trend boundary inclusion/exclusion, custom range boundaries, all trend
  series, distinct reviewed reports, monthly rollup, empty trends, incomplete
  events excluded.
- Privacy: summary/API responses contain no names, emails, phones, addresses,
  patient IDs, report storage keys, clinical notes, reasons, titles or priority
  explanations.
- Authentication/authorization: unauthenticated 401 on all 6 endpoints;
  patient and doctor 403 on all 6 endpoints; admin 200 on all 6; audit events
  created with no patient identifiers; invalid range/dimension 400; empty
  database endpoint; Phase 13/admin regression checks.

### 1.2 Full backend regression suite (SQLite)

Command:

```bash
cd backend && py -3 -m pytest -q
```

Observed result:

```
254 passed, 4 skipped, 13266 warnings in 112.14s (0:01:52)
```

Baseline before Phase 14: 223 passed, 4 skipped. Phase 14 adds 31 tests. The
4 skipped are PostgreSQL-only tests when `TEST_DATABASE_URL` is not set.

### 1.3 Ruff checks on changed files

Commands:

```bash
cd backend && py -3 -m ruff check \
  app/services/population_health_service.py \
  app/api/v1/endpoints/population_health.py \
  app/api/v1/api.py \
  tests/test_phase14_population_health.py
cd backend && py -3 -m ruff format --check \
  app/services/population_health_service.py \
  app/api/v1/endpoints/population_health.py \
  app/api/v1/api.py \
  tests/test_phase14_population_health.py
```

Observed result:

```
All checks passed!
4 files already formatted
```

Note: a broader `py -3 -m ruff check app tests` still reports 17 pre-existing
lint issues in untouched legacy test files (for example unused imports and
E402 module-level imports in `tests/conftest.py`). Those were not introduced by
Phase 14 and were left untouched to preserve previous-phase work.

### 1.4 Migration/schema check

Commands:

```bash
cd backend && py -3 -m alembic heads
cd backend && rm -f .runtime/phase14-ui.db
DATABASE_URL=sqlite:///./.runtime/phase14-ui.db ENVIRONMENT=development \
  py -3 -m alembic upgrade head
```

Observed:

```
a7b8c9d0e1f2 (head)
```

Fresh temporary SQLite database migrated through all revisions to
`a7b8c9d0e1f2` (Phase 13 head) with no Phase 14 migration added (none
required; existing tables aggregated only). The temporary database was used for
browser verification and is ignored runtime data.

## 2. PostgreSQL verification

PostgreSQL 17.12 temporary cluster `backend/.runtime/pgdata` was started on
`127.0.0.1:55432` and stopped after the run.

Start/stop commands used:

```bash
"/c/Program Files/PostgreSQL/17/bin/pg_ctl.exe" \
  -D "D:/carebridge-ai/backend/.runtime/pgdata" \
  -l "D:/carebridge-ai/backend/.runtime/pg.log" \
  -o "-p 55432 -h 127.0.0.1" start
"/c/Program Files/PostgreSQL/17/bin/pg_ctl.exe" \
  -D "D:/carebridge-ai/backend/.runtime/pgdata" stop -m fast
```

Test command:

```bash
cd backend && TEST_DATABASE_URL=postgresql+psycopg://postgres@127.0.0.1:55432/carebridge_tests \
  py -3 -m pytest tests/test_phase14_population_health.py tests/test_phase12_postgresql.py -q
```

Observed result:

```
35 passed, 1413 warnings in 42.06s
```

(31 Phase 14 tests + 4 PostgreSQL-specific Phase 12 tests). Cluster was stopped
after verification.

## 3. Frontend tests and quality checks

### 3.1 Full Vitest suite

Command:

```bash
cd frontend && npx vitest run
```

Observed result:

```
Test Files  8 passed (8)
Tests       77 passed (77)
Duration    16.17s
```

Baseline before Phase 14: 7 files, 63 tests. Phase 14 adds
`frontend/src/test/population.components.test.tsx` with 14 tests.

Phase 14 frontend test coverage:

- TrendChart accessible `role="img"` label, screen-reader data table, legend,
  and empty-chart message.
- DistributionList labels/counts.
- English/Hindi key parity and root label parity.
- Page loading state; summary metrics; rates; charts; workflow distribution;
  privacy/unavailable breakdown notice; no patient data rendered.
- API integration paths for all 6 population-health endpoints.
- Date range change to 7d and custom date range; custom validation errors;
  custom query parameters.
- Empty database state.
- Initial error + retry.
- Trend-only error + retry.
- Hindi rendering with no English metric labels (and language restore).

Focused run after final edits:

```bash
cd frontend && npx vitest run src/test/population.components.test.tsx
```

Observed: `14 passed` in 9.44s (also included in the final full 77-test run).

### 3.2 Lint

Command:

```bash
cd frontend && npm run lint
```

Observed result:

```
✖ 10 problems (0 errors, 10 warnings)
```

All 10 warnings are pre-existing in untouched files (`AuthContext.tsx`,
`AdminAnalyticsPage.tsx`, `AdminAssignmentsPage.tsx`, `AdminAuditPage.tsx`,
`AdminDoctorsPage.tsx`, `AdminOverviewPage.tsx`, `AdminSettingsPage.tsx`,
`AdminUsersPage.tsx`, `AdminVerificationsPage.tsx`). Zero errors.

### 3.3 Prettier

Command:

```bash
cd frontend && npx prettier --check \
  src/pages/admin/AdminPopulationHealthPage.tsx \
  src/components/population/TrendChart.tsx \
  src/components/population/DistributionList.tsx \
  src/test/population.components.test.tsx \
  src/layouts/AdminLayout.tsx \
  src/App.tsx \
  src/i18n/en.json \
  src/i18n/hi.json \
  e2e/phase14.e2e.mjs
```

Observed:

```
All matched files use Prettier code style!
```

### 3.4 Build

Command:

```bash
cd frontend && npm run build
```

Observed: `tsc -b && vite build` succeeded; 2351 modules transformed;
`dist/assets/AdminPopulationHealthPage-*.js` emitted.

## 4. Browser E2E and visual verification

Tool: Playwright 1.66.1 headless Chromium.
Script: `frontend/e2e/phase14.e2e.mjs` (ignored test artifact screenshots under
`frontend/e2e/artifacts/`).
Runtime: Vite dev server on `127.0.0.1:5173` proxying `/api` to FastAPI on
`127.0.0.1:8000`, against temporary migrated SQLite database
`backend/.runtime/phase14-ui.db` seeded with synthetic users/workflow data via
runtime-only `backend/.runtime/seed_phase14.py`. Synthetic login accounts:
`ui.ph.admin@test.com`, `ui.ph.doctor@test.com`, `ui.ph.patient@test.com`,
password `password123`.

Command:

```bash
cd frontend && node e2e/phase14.e2e.mjs
```

Observed result:

```
28/28 browser checks passed.
```

Checks covered:

- Admin login; sidebar `Population Health` link; navigation to
  `/admin/population-health`; page heading.
- Administrative-only notice; dashboard sections; honest unavailable
  breakdowns with minimum group size 5.
- Real rendered metric cards matching seeded API: total patients=2, active=1,
  inactive=1, assigned=1, unassigned=1, verified doctors=1, reports total=2,
  pending=1, reviewed=1, completed referrals=1, completed appointments=1,
  overdue follow-ups=1, patient engagement rate=100.0%.
- Summary API exact seeded counts, `not_clinical: true`, no patient-level data.
- Default 30-day chart totals and trend API totals
  (`patient_registrations=2`, `report_uploads=2`, `referral_created=2`,
  `operational_workload=7`).
- Date range change to `7d`: real API request returned
  `patient_registrations=1`, `report_uploads=1`, `referral_created=1`,
  `operational_workload=5`; chart card totals updated (`(Total: 2)` to
  `(Total: 1)`).
- Privacy: dashboard body and summary API did not contain seeded patient names,
  emails, phone numbers, addresses, patient IDs, clinical notes, referral
  reasons, appointment/follow-up titles or priority explanations.
- No page-level horizontal overflow at 1280x900 and 390x844 in English and
  Hindi.
- Hindi page labels rendered; English page title absent after language switch.
- Doctor and patient login; visiting `/admin/population-health` redirects to
  `/doctor` or `/patient`; direct population-health API returns `403`.

Screenshots captured and visually inspected:

- `phase14-admin-desktop-en.png` (1280 px)
- `phase14-admin-mobile-en.png` (390 px viewport)
- `phase14-admin-desktop-hi.png` (1280 px)
- `phase14-admin-mobile-hi.png` (390 px viewport)

Visual inspection confirmations:

- English and Hindi desktop/mobile layouts show readable cards, sections,
  charts, workflow distributions, referral/appointment insight cards,
  operational workload/priority visualizations and unavailable breakdown
  notice.
- No horizontal clipping; mobile views stack cleanly and are ~390 px wide.
- Charts include visible legends and accessible hidden data tables.

Issues found and fixed during Phase 14 browser verification:

1. Screen-reader `<table className="sr-only">` could overflow horizontally
   (desktop scrollWidth 1321 vs 1280; mobile 571 vs 390). Wrapped tables in a
   clipping `<div className="sr-only">`; re-run passed no-overflow checks in
   both languages and viewports.
2. Referral/appointment section lacked a visible section heading; added the
   localized visible heading `Referral and appointment insights`.
3. During an earlier browser run, repeated admin/doctor/patient logins across
   manual/repeated E2E runs hit the existing 5-attempt login rate limit
   (`429`). The backend test server was restarted with
   `AUTH_RATE_LIMIT_ATTEMPTS=100` for the final test run; this is an expected
   existing security control, not a product defect.

## 5. Docker configuration validation and pending runtime

Docker Desktop/WSL are not installed, the user is not admin and hardware
virtualization is disabled; `docker compose build` / `up` could not be
executed and Docker runtime verification remains pending.

Existing validated Compose config was re-checked with the standalone Compose
binary (no Docker daemon required):

```bash
./backend/.runtime/docker-compose.exe -f docker-compose.yml config --services
./backend/.runtime/docker-compose.exe -f docker-compose.yml config --images
```

Observed services: `postgres`, `redis`, `backend`, `frontend`, `nginx`,
`priority-scheduler` (exit 0).
Observed images: `nginxinc/nginx-unprivileged:stable`, `postgres:17-alpine`,
`redis:7-alpine`, `carebridge-ai-backend`, `carebridge-ai-priority-scheduler`,
`carebridge-ai-frontend` (exit 0).

The Docker files were not changed in Phase 14. Runtime verification is still
pending and is not claimed complete.

## 6. Not executed

- `docker compose build` and `docker compose up` (no Docker daemon on host).
- Full browser E2E through Docker Nginx (deferred until Docker runtime is
  available; earlier Phase 12 Nginx same-origin verification remains prior
  evidence, not Phase 14 Docker runtime).
- Real external AI calls (not used by Phase 14 population health).
- Production deployment.

No unexecuted test is claimed as passed.
