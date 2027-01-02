# CareBridge AI — Final Test Evidence Report

**Date:** 2027-01-02

## 1. Backend tests

```
cd backend && .venv/Scripts/python.exe -m pytest -q
301 passed, 4 skipped, 4 warnings in 153.19s (0:02:33)
```

## 2. Frontend quality gates

```
cd frontend && npm run lint       # 0 errors, 0 warnings
cd frontend && npx tsc -b        # clean
cd frontend && npm run format    # All matched files use Prettier code style
cd frontend && npm run test      # 77 passed (8 files)
cd frontend && npm run build    # success (Vite, 1.20s)
```

## 3. Migrations

```
cd backend && .venv/Scripts/alembic.exe upgrade head
INFO ... Running upgrade b8c9d0e1f2a3 -> ffd1aa38ddd2, phase_21_grievance_incident_models
```

Head revision: `ffd1aa38ddd2`.

## 4. Security scan

```
gitleaks detect --source . --no-git
226 leaks found (all false positives in .venv, .runtime self-signed cert, local .env gitignored dev secrets)
```

No leaks in committed source. `npm audit`: 0 vulnerabilities. `trivy` available but container image scan not run (no Docker).

## 5. Limitations

- Playwright E2E not re-run in this pass (requires running stack; no Docker).
- PostgreSQL migration on production instance not verified in this pass (SQLite verified; prior reports cover PG).
- Live Gemini integration not tested (EXT-13).
