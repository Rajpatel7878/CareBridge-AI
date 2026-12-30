# Population Health Privacy and Security

Date: 2026-12-29

## 1. Access control

- Backend RBAC is enforced on every population-health route with
  `require_roles("admin")`. Doctor and patient accounts receive HTTP `403`;
  unauthenticated requests receive HTTP `401`.
- Frontend route `/admin/population-health` uses the existing
  `ProtectedRoute allowedRoles={['admin']}` guard. Doctor and patient accounts
  are redirected to their own areas and cannot open the admin page.
- The Admin sidebar item is only present inside `AdminLayout`.
- No new state-changing endpoints exist. Existing CSRF protection remains in
  place for all state-changing application routes; population-health routes are
  GET-only and read-only.

## 2. Aggregate-only responses

The service returns only aggregate counts, rates, status distributions and
time buckets. It does not return:

- Patient names, emails, phone numbers, addresses or row-level patient IDs.
- Report filenames, storage keys, file contents, extracted text or OCR text.
- Clinical notes, referral reasons, appointment titles/notes/locations, or
  follow-up titles/notes.
- AI analysis records, prompts, responses or AI-generated content.
- Patient-level exports or downloadable row data.

Queries use SQL aggregate functions (`COUNT`, `COUNT(DISTINCT)`, `GROUP BY`) so
patient records are not loaded into application memory to compute counts.
Responses are fixed-shape aggregates with bounded time buckets and no unbounded
list endpoint.

## 3. Small-group suppression

- No demographic or geographic breakdown is currently exposed because no
  reliable approved structured fields exist.
- `suppress_small_groups(groups, min_group_size=5)` is implemented and tested
  for future approved breakdown dimensions:
  - groups with count below the minimum are hidden;
  - combined hidden groups are shown only as `other_small_groups` when their
    combined total reaches the minimum;
  - hidden counts below the minimum are not disclosed.
- `GET /breakdowns` reports `minimum_group_size: 5` and returns no groups or
  maps. `PatientProfile.address` and contact fields are not parsed, geocoded or
  used for inference.

## 4. Free-text and inference controls

- Free-text patient address, names, phone numbers, report descriptions and
  clinical text are excluded from all analytics queries.
- No missing demographic attribute is inferred.
- No discriminatory, unsupported or comparative population claims are
  generated.
- No clinical prediction, diagnosis, treatment recommendation or population
  risk score is produced.

## 5. Audit logging

- Every successful admin access to a population-health endpoint records an
  `AuditEvent` with action `population_health.viewed`, target type
  `population_health`, actor ID/role, outcome and UTC timestamp.
- Metadata contains only the endpoint name and validated non-patient filters
  (for example range key/dates or breakdown dimension). It does not include
  patient IDs, emails, names or clinical content.
- Tests verify audit creation and absence of patient identifiers in audit
  metadata.

## 6. Safe errors and validation

- Invalid range parameters and invalid breakdown dimensions return HTTP `400`
  with a safe validation message.
- Authentication/authorization failures use the existing safe dependencies.
- The service does not leak SQL errors, patient records or query internals in
  responses.
- Date ranges are bounded (maximum 366 days custom; fixed ranges 7/30/90 days
  or 12 months), and bucket counts are bounded.

## 7. Interpretation and residual risk

- Administrators can see small aggregate counts (for example `1` verified
  doctor or `1` overdue follow-up). Aggregate counts are not a guarantee
  against re-identification when an administrator already knows the
  surrounding context. Population-health access is restricted to trusted admin
  roles and audited.
- The dashboard does not implement differential privacy or statistical noise;
  it relies on access control, aggregate-only queries, absence of row-level
  data, and suppression for future sensitive breakdowns.
- This module is an administrative/service-planning feature and makes no
  regulatory compliance claim.
