# Phase 13 Completion Report — Operational Prioritization and Auditability

Date: 2026-12-28

## 1. Implementation summary

Phase 13 adds a deterministic, rules-based operational priority system that
prioritizes administrative coordination tasks from persisted workflow facts
only. It does not use AI, diagnosis, inferred medical risk, demographics, or
hidden model scores.

Implemented:

- Extended existing `OperationalPriorityAssessment` for append-only history,
  rule metadata, lifecycle status and override attribution (no duplicate model).
- New `operational_priority_service.py` with rules `OPR-000` to `OPR-008`,
  `OPR-OVERRIDE`, deterministic evaluation, duplicate prevention, targeted
  recalculation, failure-safe reassessment, scheduled reassessment and admin
  override.
- New migration `a7b8c9d0e1f2`.
- New API endpoints for admin queue/summary/detail/recalculate/override/history
  and doctor queue (active assignments only); patients explicitly forbidden.
- Workflow reassessment triggers on report upload/review, follow-up
  create/update, referral create/update, appointment create/update/cancel,
  assignment change, plus manual recalculation. Review endpoint now also updates
  `MedicalReport.review_status = reviewed` when a review is completed.
- Standalone scheduled reassessment worker:
  `backend/scripts/reassess_priorities.py` (one-shot or loop mode), an optional
  `priority-scheduler` Docker Compose service, and cron documentation. It calls
  `scheduled_reassessment` every 300 seconds by default.
- Frontend: `PriorityBadge`, `AdminOperationalPrioritiesPage`,
  `DoctorPrioritiesPage`, routes, sidebar items, overview links, English and
  Hindi translations.
- Operational-only boundary enforced: API responses include `not_clinical: true`
  and a disclaimer; the UI shows an operational coordination notice.
- 39 backend tests, 14 frontend tests, a Playwright browser check with visual
  screenshots, and 11 required documentation files.

## 2. Files changed / added

Backend (changed):
- `backend/app/core/config.py`
- `backend/app/models/operational_priority_assessment.py`
- `backend/app/api/v1/api.py`
- `backend/app/api/v1/endpoints/admin.py`
- `backend/app/api/v1/endpoints/appointments.py`
- `backend/app/api/v1/endpoints/follow_ups.py`
- `backend/app/api/v1/endpoints/referrals.py`
- `backend/app/api/v1/endpoints/reports.py`
- `backend/app/api/v1/endpoints/reviews.py`
- `backend/requirements.txt` (`redis` declared with existing OCR packages)
- `backend/tests/test_phase12_ai.py` (migration head assertion only)
- `.env.example`

Backend (new):
- `backend/app/services/operational_priority_service.py`
- `backend/app/schemas/operational_priority.py`
- `backend/app/api/v1/endpoints/operational_priorities.py`
- `backend/alembic/versions/a7b8c9d0e1f2_phase_13_operational_priority_auditability.py`
- `backend/scripts/reassess_priorities.py`
- `backend/tests/test_phase13_operational_priority.py`

Project and frontend (changed):
- `docker-compose.yml` (fixed runtime config and optional `priority-scheduler`)
- `backend/Dockerfile`, `frontend/Dockerfile`
- `backend/.dockerignore`, `frontend/.dockerignore` (new)
- `infrastructure/nginx/docker.conf` (new Compose nginx config)
- `frontend/vite.config.ts` (dev and preview proxy for `/api`)
- `frontend/src/App.tsx`
- `frontend/src/layouts/AdminLayout.tsx` (mobile overflow fix)
- `frontend/src/layouts/DoctorLayout.tsx`
- `frontend/src/components/layout/Sidebar.tsx` (unique nav item key)
- `frontend/src/pages/admin/AdminOverviewPage.tsx`
- `frontend/src/pages/doctor/DoctorOverviewPage.tsx`
- `frontend/src/i18n/en.json`
- `frontend/src/i18n/hi.json`

Frontend (new):
- `frontend/src/components/priority/PriorityBadge.tsx`
- `frontend/src/pages/admin/AdminOperationalPrioritiesPage.tsx`
- `frontend/src/pages/doctor/DoctorPrioritiesPage.tsx`
- `frontend/src/test/priority.components.test.tsx`
- `frontend/e2e/phase13.e2e.mjs`

Documentation (new/updated):
- `docs/PHASE_13_INITIAL_REVIEW.md`
- `docs/OPERATIONAL_PRIORITY_ARCHITECTURE.md`
- `docs/OPERATIONAL_PRIORITY_RULES.md`
- `docs/OPERATIONAL_PRIORITY_DATA_MODEL.md`
- `docs/OPERATIONAL_PRIORITY_API.md`
- `docs/PRIORITY_REASSESSMENT_WORKFLOW.md`
- `docs/PRIORITY_OVERRIDE_AND_AUDIT_POLICY.md`
- `docs/OPERATIONAL_PRIORITY_SECURITY.md`
- `docs/OPERATIONAL_PRIORITY_UI.md`
- `docs/PHASE_13_TEST_REPORT.md`
- `docs/PHASE_13_COMPLETION_REPORT.md`
- `docs/BROWSER_E2E_VERIFICATION.md` (Phase 13 browser section)
- `docs/DOCKER_COMPOSE_VERIFICATION.md`

No commit or push was created.

## 3. Database migrations

- New revision: `a7b8c9d0e1f2` (down_revision `f1a2b3c4d5e6`).
- Adds `previous_priority_level`, `previous_assessment_id`, `rule_id`,
  `rule_version`, `triggering_event`, `assessment_status` (NOT NULL default
  `active`), `is_override` (NOT NULL default false), `override_reason`,
  `overridden_by` (FK `users.id` ON DELETE SET NULL), plus indexes on
  `assessment_status` and `overridden_by`.
- SQLite upgrade to head, downgrade and re-upgrade verified.
- PostgreSQL upgrade to head, downgrade and re-upgrade verified on an isolated
  temporary database.

## 4. Priority rules

Deterministic operational rules (version `2026.12-v1`):

- `OPR-001` report awaiting review -> high
- `OPR-002` report review beyond `PRIORITY_REPORT_REVIEW_SLA_HOURS` (48)
  -> urgent
- `OPR-003` follow-up overdue -> urgent
- `OPR-004` follow-up pending coordination -> normal
- `OPR-005` appointment coordination within
  `PRIORITY_APPOINTMENT_COORDINATION_WINDOW_HOURS` (72) -> normal
- `OPR-006` scheduled appointment past due -> high
- `OPR-007` referral pending/awaiting action -> high
- `OPR-008` referral pending beyond `PRIORITY_REFERRAL_PENDING_SLA_HOURS` (48)
  -> urgent
- `OPR-000` no open operational tasks -> low
- `OPR-OVERRIDE` admin manual override -> chosen level

The defaults 48/48/72 hours were approved by the human reviewer on 2026-12-28
and remain configurable. Level is the highest-severity matching reason. Details
and boundary behaviour are in `docs/OPERATIONAL_PRIORITY_RULES.md`.

## 5. Override and audit behavior

- Admin-only, CSRF-protected override endpoint.
- Mandatory non-empty reason (max 1000 chars) and valid level.
- Only the current assessment can be overridden (409 otherwise).
- Override appends a new `overridden` row with previous level/ID, actor,
  explanation, evaluated facts signature; previous row is marked `superseded`
  with its original priority/reasons unchanged.
- Audit events: `operational_priority.assessed`,
  `operational_priority.overridden`, `operational_priority.recalculated`.
  Scheduled runs use `triggering_event = scheduled_reassessment` with
  `actor_id = null`.
- History endpoint shows all patient assessments and related audit events.
- No update/delete API exists for assessment history.

## 6. Backend test results

- Phase 13 tests: **39 passed** (includes scheduled reassessment SLA-crossing
  and duplicate-prevention test, plus `not_clinical` response assertions).
- Full pytest (SQLite): **223 passed, 4 skipped, 11316 warnings in 84.15s**
  (4 skipped are PG-only).
- Ruff check changed backend files: **All checks passed**.
- Ruff format check changed backend files: **5 files already formatted**.
- Scheduled command one-shot run against the temporary synthetic database:
  `patients=1 created=0 unchanged=1 failed=0`, exit 0.
- SQLite migration upgrade to `a7b8c9d0e1f2 (head)` verified on the temporary
  browser-test database; earlier downgrade/re-upgrade verification passed.

## 7. Frontend and browser results

- Full Vitest: **7 files, 63 tests passed** (14 new Phase 13 tests).
- Lint: **0 errors, 10 pre-existing warnings**.
- Prettier check on all changed frontend files, i18n, Vite config and Phase 13
  E2E script: **passed**.
- TypeScript + production build: **success**.
- Playwright browser check (`frontend/e2e/phase13.e2e.mjs`):
  **18/18 checks passed** against the real frontend dev server and FastAPI
  backend with synthetic data.
- Visual inspection completed using screenshots at 1280x900 and 390x844:
  `frontend/e2e/artifacts/phase13-admin-desktop.png`,
  `phase13-admin-mobile.png`, `phase13-admin-detail-desktop.png`,
  `phase13-doctor-desktop.png`, `phase13-doctor-mobile.png`.
- Admin desktop and mobile screenshots show overview cards, operational-only
  notice, priority badge, reasons, filters, override form and history/audit.
- Mobile screenshots are 390 px wide with no page-level horizontal overflow.
  DataTable scrolls horizontally inside its container.
- Browser inspection found and fixed an admin mobile page overflow by adding
  `min-w-0` to the admin layout wrapper and main area.
- Browser inspection also found a duplicate React key warning in the sidebar
  navigation when two items share a path; the key now includes the label.

## 8. PostgreSQL results

- Phase 13 + Phase 12 PostgreSQL-specific tests:
  `TEST_DATABASE_URL=postgresql+psycopg://postgres@127.0.0.1:55432/carebridge_tests`
  -> **43 passed** (39 Phase 13 + 4 PostgreSQL-specific).
- Fresh PostgreSQL migration on an isolated temporary database: upgrade to
  `a7b8c9d0e1f2 (head)`, downgrade to `f1a2b3c4d5e6`, re-upgrade to head:
  **passed**.
- Temporary PostgreSQL cluster was stopped after verification.

## 9. Resolved blockers and remaining constraints

Resolved:

1. **SLA defaults approval** — human reviewer approved 48/48/72 hours on
   2026-12-28; docs and config comments now mark them approved.
2. **No scheduled reassessment** — added `scheduled_reassessment`, one-shot and
   loop management command, optional `priority-scheduler` Compose service, cron
   docs, and tests.
3. **UI not visually inspected** — Playwright browser workflow and screenshot
   visual inspection completed; admin mobile overflow and sidebar key warning
   fixed and re-verified.
4. **Operational-only boundary** — this is an administrative workflow queue, not
   clinical decision support by design. API responses return `not_clinical: true`
   with a disclaimer; the UI displays an explicit operational coordination
   notice; docs state the boundary.
5. **Host Python dependencies** — `pillow`, `pypdf`, `pypdfium2`, `pytesseract`
   and `redis` are present in `backend/requirements.txt`; imports were verified
   on the host Python 3.14 environment, and the full suite ran successfully.

Docker work:

- Fixed Compose/Dockerfile/nginx issues: `postgresql+psycopg` URL, backend
  `/health` healthcheck, Alembic migrations before Uvicorn, scheduler waiting for
  backend health, frontend preview server and `/api` proxy, separate Docker
  nginx config, volume for document storage, and `.dockerignore` files.
- Validated `docker-compose.yml` with standalone Docker Compose v5.8.1:
  `config`, `config --services`, and `config --images` all exited 0.
- Validated the Docker nginx config with `nginx -t` (temporary port 18080 copy):
  passed.
- Validated the frontend preview proxy natively: `/` returned 200 with title
  `CareBridge AI`, and `/api/v1/auth/me` through the proxy returned 401 JSON
  from FastAPI.

Remaining constraints:

- Docker Desktop and WSL are not installed, the user is not admin, and
  hardware virtualization is disabled. The Docker daemon and full Compose stack
  could not be run in this environment. See `docs/DOCKER_COMPOSE_VERIFICATION.md`.
- Existing unrelated frontend lint warnings remain in untouched files.
- No commit or push was created.

## 10. Documentation paths

- `docs/PHASE_13_INITIAL_REVIEW.md`
- `docs/OPERATIONAL_PRIORITY_ARCHITECTURE.md`
- `docs/OPERATIONAL_PRIORITY_RULES.md`
- `docs/OPERATIONAL_PRIORITY_DATA_MODEL.md`
- `docs/OPERATIONAL_PRIORITY_API.md`
- `docs/PRIORITY_REASSESSMENT_WORKFLOW.md`
- `docs/PRIORITY_OVERRIDE_AND_AUDIT_POLICY.md`
- `docs/OPERATIONAL_PRIORITY_SECURITY.md`
- `docs/OPERATIONAL_PRIORITY_UI.md`
- `docs/PHASE_13_TEST_REPORT.md`
- `docs/PHASE_13_COMPLETION_REPORT.md`
- `docs/BROWSER_E2E_VERIFICATION.md`
- `docs/DOCKER_COMPOSE_VERIFICATION.md`

## 11. Final Phase 13 status

**COMPLETE**

STOP after Phase 13. Phase 14 was not started. Wait for human review.
