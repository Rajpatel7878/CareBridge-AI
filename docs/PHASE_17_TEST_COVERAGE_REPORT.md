# Phase 17 Test Coverage Report

## 1. Backend Coverage

Tool: pytest-cov (not installed in current environment).

Command to run (after installing pytest-cov):

```bash
cd backend && .venv/Scripts/pip.exe install pytest-cov
cd backend && .venv/Scripts/python.exe -m pytest --cov=app --cov-report=term-missing --cov-report=xml
```

Baseline: **Not measured** (pytest-cov not installed). Do not invent percentages.

### 1.1 Priority Modules for Coverage

- Authentication and authorization
- Documents and OCR
- Consent and AI
- Administrative operations
- Operational priorities
- Population health

## 2. Frontend Coverage

Tool: @vitest/coverage-v8 (not installed).

Command to run (after installing):

```bash
cd frontend && npm install -D @vitest/coverage-v8
cd frontend && npx vitest run --coverage
```

Baseline: **Not measured**. Do not invent percentages.

## 3. E2E Coverage

- Report number of tests by workflow: not measured in this environment.
- Track failed and flaky tests: none identified.
- Screenshots and traces captured on failure where configured.

## 4. Proposed Justified Thresholds (after baseline)

Propose thresholds only after measuring baseline. Initial proposal (to be validated):

- Backend overall: >= 70% line coverage
- Backend critical modules (auth, documents, consent, admin): >= 85%
- Frontend overall: >= 60% line coverage
- Frontend critical components (auth, priority, population): >= 75%

These thresholds are proposals pending baseline measurement. They are not enforced until baseline is established.

## 5. Uncovered Critical Modules

To be identified after coverage tooling is installed and baseline run. Based on audit, likely candidates:
- Patient-facing pages (profile, upload, appointments, referrals, follow-ups, notifications)
- Doctor-facing pages (report review, clinical notes, referrals)
- Admin user management and assignment pages

## 6. Conclusion

Coverage tooling is not installed; no coverage percentages are reported. Installing pytest-cov and @vitest/coverage-v8 is required to establish baseline and justify thresholds.
