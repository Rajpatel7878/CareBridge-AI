# Population Health Architecture

Date: 2026-12-29

## 1. Purpose and boundary

Phase 14 adds an administrative, aggregate-only population health intelligence
module for operational and service-planning analytics. It is not a clinical
diagnosis, prediction, risk-scoring or treatment-recommendation system. It does
not create AI-generated population risk scores and does not claim validated
clinical outcomes.

## 2. System context

The existing Nginx + FastAPI same-origin architecture is preserved:

```
Browser (React SPA)
  -> /api/v1/admin/population-health/* (same origin)
  -> Nginx or Vite dev proxy
  -> FastAPI router (admin RBAC)
  -> population_health_service (SQL aggregation)
  -> existing PostgreSQL/SQLite tables
```

No new database model, table or migration is introduced. Current Alembic head
remains `a7b8c9d0e1f2`.

## 3. Backend components

### 3.1 Service

File: `backend/app/services/population_health_service.py`

Main functions:

- `population_summary(db, now=None)`
- `workflow_distribution(db, now=None)`
- `referral_appointment_aggregates(db, now=None)`
- `operational_priority_distribution(db, now=None)`
- `trend_report(db, range_key, date_from, date_to, now=None)`
- `resolve_trend_range(...)`
- `demographic_geographic_breakdowns(db, dimension=None)`
- `suppress_small_groups(groups, min_group_size=5)`

Implementation notes:

- Counts use SQLAlchemy `func.count`, `func.count(func.distinct(...))` and
  `GROUP BY` queries. Full patient records are not loaded to compute counts.
- Snapshot metrics count statuses from existing tables at request time.
- Time-series data groups stored timestamps by day inside the database
  (`strftime` on SQLite, `to_char` on PostgreSQL), then rolls days into monthly
  buckets in Python when needed. This keeps SQLite/PostgreSQL behavior aligned.
- Date parameters are validated server-side. Invalid ranges return HTTP 400
  with a safe message.
- Every response includes `not_clinical: true`, a disclaimer and
  `definitions_version` (`1.0`). Rate helpers return `null` when the
  denominator is zero.

### 3.2 API router

File: `backend/app/api/v1/endpoints/population_health.py`

- Router prefix: `/admin/population-health`; registered in
  `backend/app/api/v1/api.py` under `/api/v1`.
- All routes are GET and require `Depends(require_roles("admin"))`.
- Each successful request calls `record_audit` with action
  `population_health.viewed`, target type `population_health`, and metadata
  limited to the endpoint name and optional validated range/dimension values.
- Validation errors are converted to HTTP 400; unauthorized requests are
  rejected by the existing auth dependencies (401/403).

### 3.3 Data sources

All metrics come from existing stored tables: `patient_profiles`, `users`,
`doctor_profiles`, `doctor_patient_assignments`, `medical_reports`,
`doctor_reviews`, `referrals`, `appointments`, `follow_ups` and
`operational_priority_assessments`. Details are in
`docs/POPULATION_HEALTH_DATA_SOURCES.md` and
`docs/POPULATION_HEALTH_METRIC_DEFINITIONS.md`.

## 4. Frontend components

Files:

- `frontend/src/pages/admin/AdminPopulationHealthPage.tsx`
- `frontend/src/components/population/TrendChart.tsx`
- `frontend/src/components/population/DistributionList.tsx`
- `frontend/src/App.tsx` (lazy route `/admin/population-health`)
- `frontend/src/layouts/AdminLayout.tsx` (sidebar item `Population Health`)

Page behavior:

- Loads summary, workflow distribution, referral/appointment aggregates,
  priority distribution and breakdown status in parallel.
- Loads trends separately with the selected date range, so changing the range
  reloads only trend data.
- Date range selector supports `7d`, `30d`, `90d`, `12m` and a custom range.
  Custom dates are validated client-side (required, start <= end, not in the
  future, at most 366 days) and revalidated by the backend.
- Displays grouped metric cards, an explicit rates section with rate
  definitions, four accessible trend charts, workflow status distribution
  lists, referral/appointment insights, operational workload and priority
  visualizations, and an honest unavailable breakdown panel.
- Handles initial loading/error/retry, trend loading/error/retry, and empty
  database state. Retry buttons call the real API again.
- Charts are responsive custom SVG line charts with visible legends, point
  tooltips, `role="img"` labels and visually hidden data tables. No chart
  dependency is added.
- The unavailable breakdown panel states the minimum group size (5) and known
  limitations; no map or demographic statistics are fabricated.

## 5. Authorization and privacy flow

1. Browser route `/admin/population-health` is wrapped by the existing
   `ProtectedRoute allowedRoles={['admin']}`; doctor/patient navigation is
   redirected to their own area.
2. Every backend endpoint independently enforces `require_roles("admin")`.
3. Service queries return only aggregate counts/rates; no identifier or
   clinical-content fields are selected into responses.
4. Audit events record admin access without patient identifiers or filter
   payloads beyond endpoint/range/dimension.
5. There is no export endpoint and no patient-level row data to export.
