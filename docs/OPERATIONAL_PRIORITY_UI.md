# Operational Priority UI

## Shared component

`frontend/src/components/priority/PriorityBadge.tsx`

- Shows the priority level as text (e.g. "Urgent operational attention").
- Uses a text symbol (`!!`, `!`, `=`, `-`) and border/background styling, so
  priority is never communicated by color alone.
- Provides an accessible `aria-label` ("Operational priority: ...").
- Uses i18n keys from `priority.levels.*` for English and Hindi.

## Administrator dashboard

Route: `/admin/operational-priorities` (link from `/admin` and sidebar item
"Operational Priorities").

`AdminOperationalPrioritiesPage`:

- Operational priority overview cards: counts by priority level, pending report
  reviews, overdue follow-ups, pending referrals, coordination backlog.
- Filters: priority level, assessment status, from/to date. Filter changes reset
  pagination and call the admin queue API.
- Queue table: patient, priority badge, reasons, status, assessed time, detail
  action. Pagination controls.
- Detail panel: priority, reasons with rule codes, rule ID/version, trigger,
  timestamp, previous priority, override attribution.
- Override form: new priority level select + mandatory explanation textarea.
  Client-side validation shows "An override reason is required" and blocks the
  request when empty. Server errors are shown in the form.
- Assessment history and audit trail: fetches `/history`, lists prior/new
  assessments including overrides and audit events.
- Recalculate button calls the admin recalculation endpoint.
- Loading, error with retry, and empty states.
- Text states: "Operational coordination only. This is not clinical decision
  support and never uses diagnosis, AI output, or medical risk." plus the
  disclaimer.

Existing dashboard layout is preserved; a link to the queue is added to the
overview page.

## Doctor dashboard

Route: `/doctor/priorities` (link from `/doctor` and sidebar item "Operational
Priorities").

`DoctorPrioritiesPage`:

- Calls `/api/v1/doctors/me/operational-priorities` only (assigned patients).
- Shows priority counts, priority filter, queue with patient, priority badge,
  reasons, related workflow task types, status and assessed time.
- No override, recalculation or history admin controls are rendered.
- Shows loading, error with retry, empty state, and operational-only note.

Existing doctor dashboard layout is preserved; a link to the queue is added to
the overview page.

## Internationalization

All new labels are present in `frontend/src/i18n/en.json` and
`frontend/src/i18n/hi.json` under the `priority` namespace plus root key
`operationalPriorities`. Tests verify key parity and Hindi rendering.

## Accessibility and responsiveness

- Priority badges use text and symbols plus aria-label.
- Sections use headings and `aria-label`/`role="note"` where helpful.
- Tables are horizontally scrollable on small screens (`DataTable`); filters
  wrap via `FilterBar`; detail/history panels use responsive grid
  (`lg:grid-cols-2`).
- Status and error messages use `role="status"` / `role="alert"`.

## Browser and visual verification

Verified on 2026-12-28 with Playwright 1.66.1 headless Chromium against the real
Vite frontend and FastAPI backend with synthetic data. All 18 browser checks
passed.

Screenshots were captured and visually inspected under
`frontend/e2e/artifacts/` (ignored by Git):

- `phase13-admin-desktop.png` (1280x1030)
- `phase13-admin-mobile.png` (390x2259)
- `phase13-admin-detail-desktop.png` (1280x1595)
- `phase13-doctor-desktop.png` (1280x900)
- `phase13-doctor-mobile.png` (390x1200)

The inspection found and fixed an admin mobile page overflow by adding
`min-w-0` to the admin layout wrapper and main area. It also found a duplicate
React key warning in the sidebar when two admin nav items share a path; the key
now includes the label. After the fixes, both admin and doctor pages have no
page-level horizontal overflow at 390 px and 1280 px. The admin queue table
scrolls horizontally inside its container on small screens.

The admin and doctor screenshots show the priority badges, reasons, summary
cards, operational coordination notice and disclaimer correctly. The admin
detail screenshot shows override controls, prior priority, audit events and
history.
