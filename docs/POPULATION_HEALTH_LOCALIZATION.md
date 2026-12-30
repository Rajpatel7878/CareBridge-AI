# Population Health Localization

Date: 2026-12-29

## 1. Scope

New localization keys are added in both:

- `frontend/src/i18n/en.json`
- `frontend/src/i18n/hi.json`

Root keys added:

- `populationHealth` — used for the Admin sidebar navigation label.
- `population` — namespace containing every title, section heading, metric
  label, filter label, validation message, chart title/description/ARIA
  template, legend/series label, workflow status label, workload label,
  referral/appointment insight label, priority label, breakdown notice and
  limitation string used by the new page and chart components.

No existing Phase 1–13 translation keys were removed or renamed.

## 2. Terminology used

| English | Hindi |
| --- | --- |
| Population Health | जनसंख्या स्वास्थ्य |
| Population Health Intelligence | जनसंख्या स्वास्थ्य बुद्धिमत्ता |
| Administrative and service-planning analytics only | केवल प्रशासनिक और सेवा-योजना एनालिटिक्स |
| Total registered patients | कुल पंजीकृत मरीज़ |
| Verified doctors | सत्यापित डॉक्टर |
| Reports awaiting review | समीक्षा की प्रतीक्षा में रिपोर्ट |
| Pending referrals | लंबित रेफ़रल |
| Overdue follow-ups | अतिदेय फ़ॉलो-अप |
| Completion rate | पूर्णता दर |
| Date range | तिथि सीमा |
| Workflow distribution | कार्यप्रवाह वितरण |
| Minimum group size | न्यूनतम समूह आकार |

Terminology reuses existing `priority.levels.*` labels for operational
priority values and existing account/status conventions where applicable.

## 3. Keys and parity verification

- A recursive parity test in `frontend/src/test/population.components.test.tsx`
  compares all keys under `en.population` and `hi.population` in both
  directions and verifies `populationHealth` exists in both languages.
- The test suite passed: **14 frontend Phase 14 component tests passed**
  (including parity, English rendering, and Hindi rendering).
- Full frontend Vitest run: **8 files, 77 tests passed**.

## 4. Labels, errors and accessibility text

Localized items include:

- Header title/subtitle and administrative-only notice.
- Date range filter options, from/to date labels, apply button, and all custom
  range validation errors (required, start <= end, future date, >366 days).
- Range summary ("Showing start to end"), daily/monthly interval labels, and
  trend load error/retry text.
- All metric cards and section headings, including rates and the note that
  rates are workflow completion rates, not clinical outcomes.
- Chart titles, descriptions, empty-range message, ARIA chart label template,
  legend "Total", and hidden data-table column labels.
- Workflow status labels, workload item labels, referral/appointment insight
  labels and rate definition.
- Priority labels, breakdown unavailable explanation, minimum group size and
  limitation bullets.
- Loading, empty database, initial error and retry messages.
- Sidebar navigation label.

Dates are displayed as ISO dates (`YYYY-MM-DD` / `YYYY-MM`) across languages;
percentages use a single decimal place and the `%` symbol. Numbers are standard
digits in both languages.

## 5. Language persistence

The existing language selector in `TopNav` persists selection in
`localStorage` (`cb_language`) and updates `document.documentElement.lang`.
Switching language re-renders the Population Health page with the selected
language and preserves the current route.

## 6. Browser verification

Playwright run (`frontend/e2e/phase14.e2e.mjs`, synthetic data only):

- English desktop and mobile: no page-level horizontal overflow.
- Hindi desktop and mobile: no page-level horizontal overflow; Hindi heading
  (`जनसंख्या स्वास्थ्य बुद्धिमत्ता`), Hindi filter labels, section labels,
  chart headings and breakdown notice rendered; English title was not shown.
- Screenshots captured and visually inspected:
  - `frontend/e2e/artifacts/phase14-admin-desktop-en.png`
  - `phase14-admin-mobile-en.png` (390 px viewport)
  - `phase14-admin-desktop-hi.png`
  - `phase14-admin-mobile-hi.png` (390 px viewport)

## 7. Known fallback behavior

For status values unexpectedly present in the database that are not in the
known list (for example a future status string), the UI falls back to showing
the raw status key via translation `defaultValue`. Known statuses used by the
application are fully translated in both languages. No untranslated strings
were observed on the tested dashboard paths.
