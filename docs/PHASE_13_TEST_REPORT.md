# Phase 13 Test Report

Date: 2026-12-28

All data used in tests is synthetic. No real patient data was used.

## Backend unit and integration tests

New file: `backend/tests/test_phase13_operational_priority.py`

Command:

```bash
cd backend && py -3 -m pytest tests/test_phase13_operational_priority.py -q
```

Result: **39 passed** (warnings are FastAPI/plugin deprecation warnings, no
failures).

Coverage:

- Unit rules: no open tasks (low), report awaiting review (high), report review
  overdue (urgent), report SLA boundary at exactly 48h (not overdue), overdue
  follow-up (urgent), pending follow-up (normal), appointment within window
  (normal), appointment past due (high), far-future appointment (low), referral
  awaiting action (high), referral past SLA (urgent), multiple simultaneous
  reasons (urgent wins), deterministic evaluation, rule version stored and
  version change creates a new row, reassessment after task completion,
  duplicate prevention, audit event creation, missing patient handled safely,
  inconsistent/completed workflow records safe.
- Scheduled reassessment: a report past the 48-hour SLA is discovered by
  `scheduled_reassessment`, creates an urgent `OPR-002` assessment with
  `triggering_event = scheduled_reassessment` and null actor, records the
  recalculated audit event, and a second run creates no duplicate.
- Overrides: mandatory reason validation, history preservation and audit event,
  only-current-assessment rule (409 on stale), override persists when facts
  unchanged, targeted recalculation counts and second-run duplicate prevention
  and failure count.
- Integration: admin queue admin-only, unauthenticated 401, patient 403,
  explanation/reasons/rule metadata present, `not_clinical: true` on queue and
  item, no extracted/clinical data, filters and pagination and invalid filter
  400, detail/history with audit, doctor queue assigned-patient only,
  cross-doctor/cross-patient isolation, unverified doctor 403, inactive
  assignment hides data, override CSRF and reason/level validation,
  doctor/patient override 403, admin override 200 with prior level and history,
  recalculation CSRF/admin and duplicate prevention, workflow trigger follow-up
  create and review downgrade.

## Backend regression suite

Command:

```bash
cd backend && py -3 -m pytest -q
```

Result: **223 passed, 4 skipped, 11316 warnings in 84.15s**. The 4 skipped
are the PostgreSQL-only tests when `TEST_DATABASE_URL` is not set. Phase 12's
migration test assertion was updated from the old hard-coded head
`f1a2b3c4d5e6` to checking `(head)` because Phase 13 advances the head to
`a7b8c9d0e1f2`. No test was weakened or deleted.

Earlier focused regression run (before the scheduled-reassessment test was
added):

```bash
py -3 -m pytest tests/test_phase13_operational_priority.py \
  tests/test_admin_integration.py tests/test_doctor_integration.py \
  tests/test_auth.py tests/test_health.py -q
```

Result: **125 passed**.

## Scheduler command verification

Command:

```bash
cd backend
DATABASE_URL=sqlite:///./.runtime/phase13-ui.db ENVIRONMENT=development \
  py -3 scripts/reassess_priorities.py
```

Observed output:

```
Reassessed operational priorities: patients=1 created=0 unchanged=1 failed=0
```

Exit code: 0. The database already had a current synthetic assessment, so logic
correctly prevented a duplicate. The same `scheduled_reassessment` function
created an urgent assessment when run against newly seeded 49-hour-old data
(covered by the backend test).

## Backend quality checks

```bash
cd backend && py -3 -m ruff check <changed files>
cd backend && py -3 -m ruff format --check <changed files>
```

Result: **All checks passed**; **5 files already formatted**.

Alembic migration validation:

```bash
DATABASE_URL=sqlite:///./_phase13_mig_test.db py -3 -m alembic upgrade head
DATABASE_URL=sqlite:///./_phase13_mig_test.db py -3 -m alembic current
DATABASE_URL=sqlite:///./_phase13_mig_test.db py -3 -m alembic downgrade f1a2b3c4d5e6
DATABASE_URL=sqlite:///./_phase13_mig_test.db py -3 -m alembic upgrade head
```

Result: upgrade to `a7b8c9d0e1f2 (head)`, downgrade to `f1a2b3c4d5e6`, and
re-upgrade all succeeded on a temporary SQLite database (file deleted after).
The temporary browser-test database also upgraded from scratch to head
`a7b8c9d0e1f2`.

## PostgreSQL verification

PostgreSQL 17.12 temporary cluster `backend/.runtime/pgdata` was started on
`127.0.0.1:55432`.

- Phase 13 + Phase 12 PostgreSQL-specific tests:
  `TEST_DATABASE_URL=postgresql+psycopg://postgres@127.0.0.1:55432/carebridge_tests py -3 -m pytest tests/test_phase13_operational_priority.py tests/test_phase12_postgresql.py -q`
  -> **43 passed** (39 Phase 13 + 4 PostgreSQL-specific).
- Fresh PostgreSQL migration on a new `carebridge_phase13` database:
  `alembic upgrade head` reached `a7b8c9d0e1f2 (head)` through all revisions;
  `alembic downgrade f1a2b3c4d5e6` and re-upgrade to head succeeded. Temporary
  database was dropped after the check.
- Cluster was stopped after the test run.

## Frontend tests

Command:

```bash
cd frontend && npx vitest run
```

Result: **7 test files, 63 tests passed** (49 pre-existing + 14 new).

New file: `frontend/src/test/priority.components.test.tsx` (14 tests):

- PriorityBadge text/symbol/aria-label and Hindi rendering; en/hi key parity.
- Admin page: loading, overview/reasons/not-clinical note, error + retry,
  priority filter API call, detail history + audit trail, mandatory override
  reason validation, valid override payload, recalculate call.
- Doctor page: doctor-only endpoint, reasons shown, no override/recalculate
  controls, empty state, error + retry.

## Frontend quality checks

```bash
cd frontend && npm run lint
cd frontend && npx prettier --check <changed files>
cd frontend && npm run build
```

Results:

- Lint: **0 errors, 10 pre-existing warnings** (warnings in untouched files and
  an unused eslint-disable in AdminOverviewPage).
- Prettier check on all changed frontend files, i18n JSON, Vite config and the
  Phase 13 E2E script: **All matched files use Prettier code style**.
- TypeScript + production build (`npm run build`): **success**.

## Browser E2E and visual inspection

Tool: Playwright 1.66.1 headless Chromium.
Script: `frontend/e2e/phase13.e2e.mjs`.
Runtime: Vite dev server on `127.0.0.1:5173` with `/api` proxy to FastAPI on
`127.0.0.1:8000`, against a temporary migrated SQLite database with synthetic
users and workflow tasks. No real patient data was used.

Command:

```bash
cd frontend && node e2e/phase13.e2e.mjs
```

Result: **18/18 browser checks passed**, no unexpected console errors or page
errors. Expected initial 401 responses before login were excluded from the
unexpected-error check; intentional doctor 403 API check was also expected.

Checks covered:

- Admin login, operational priority page heading, operational-only notice,
  synthetic patient and urgent priority, reason descriptions, summary cards.
- Admin queue details, reasons, rule ID `carebridge-operational-priority-SYSTEM`
  and audit event.
- Mandatory override reason validation, successful override to low priority,
  updated badge and override audit event.
- Doctor login, assigned patient queue, override reason shown, operational-only
  notice, no override/recalculate controls.
- No page-level horizontal overflow on desktop (1280x900) or mobile (390x844)
  for admin and doctor pages.
- Admin API returns `not_clinical: true` and disclaimer; doctor gets 403 on
  admin API.

Visual inspection:

- Screenshots saved under `frontend/e2e/artifacts/` (ignored by Git):
  - `phase13-admin-desktop.png` (1280x1030)
  - `phase13-admin-mobile.png` (390x2259)
  - `phase13-admin-detail-desktop.png` (1280x1595)
  - `phase13-doctor-desktop.png` (1280x900)
  - `phase13-doctor-mobile.png` (390x1200)
- Images were opened and inspected. Admin and doctor layouts are readable and
  consistent with existing dashboards. Priority badges show text and symbols,
  not color alone. The operational-only notice and disclaimer are visible.
- Issues found and fixed during inspection:
  1. Admin mobile page width was 737 px due to missing flex width constraint.
     Added `min-w-0` to `AdminLayout` wrapper and main; re-run produced a
     390 px-wide screenshot and passed the no-overflow check.
  2. Sidebar logged a duplicate React key warning because two admin nav items
     share `/admin/users`. Changed the key to include the label; warning gone.

## Docker configuration validation

The Docker configuration was fixed and validated offline because Docker Desktop
and WSL are not installed on this host (no Docker daemon). Details are in
`docs/DOCKER_COMPOSE_VERIFICATION.md`.

- Standalone Docker Compose v5.8.1 `config`, `config --services` and
  `config --images`: **exit 0**, 6 services and 2 named volumes.
- Docker nginx config tested with `nginx -t` using a temporary high-port copy:
  **passed**.
- Frontend production preview proxy tested natively with FastAPI:
  `/` -> 200 with title `CareBridge AI`; `/api/v1/auth/me` -> 401 JSON.
- Fixed: `postgresql+psycopg` URL, backend `/health` healthcheck, migrations
  before Uvicorn, scheduler waits for backend health, frontend preview server
  and `/api` proxy, Docker nginx proxy targets, document storage volume,
  `.dockerignore` files, and Node 22 image.

## Not executed

- No real external AI call (not relevant to deterministic prioritization; no AI
  is used for priority).
- `docker compose build` / `docker compose up` could not run because no Docker
  daemon is available on this host.
