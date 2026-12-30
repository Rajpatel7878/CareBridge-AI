# Nginx Same-Origin Verification

Date: 2026-12-27

## 1. Architecture preserved

- React/Vite frontend production build (`frontend/dist`).
- Nginx reverse proxy serving static frontend and proxying `/api/` to FastAPI.
- FastAPI backend (`uvicorn app.main:app` on `127.0.0.1:8000`).
- Same-origin browser access at `http://127.0.0.1:8088`: frontend and API share
  one origin; server-managed session cookie and CSRF double-submit cookie remain
  unchanged.
- `infrastructure/nginx/nginx.conf` was not replaced or edited. For local
  Windows runtime verification, an equivalent temporary config
  (`backend/.runtime/nginx.conf`, ignored) was used with the same `location /`
  static/SPA fallback and `location /api/` proxy blocks, paths pointing to
  `frontend/dist` and port `8088`.

## 2. Runtime used

- Nginx 1.31.11 (installed via winget) with `nginx -t` configuration test passed.
- Backend: `uvicorn` on `127.0.0.1:8000` against isolated PostgreSQL verification
  database (`backend/.runtime/pgdata`, port 55432, database `carebridge_verify`).
- Runtime env: `ENVIRONMENT=development`, `COOKIE_SECURE=false`,
  `AI_SIMULATED_MODE=true`, `GEMINI_API_KEY` unset, `REDIS_URL` unset.
- Synthetic test users/report only.

## 3. Verification script and results

Script: `backend/.runtime/verify_nginx.py` (runtime-only, ignored;
uses `httpx` and `psycopg`).

Observed result:

```
25/25 Nginx checks passed.
```

All checks passed:

| Check | Result |
| --- | --- |
| Frontend index loads through Nginx | PASS |
| Frontend JS asset served with correct `application/javascript` type | PASS |
| SPA fallback route loads frontend | PASS |
| `/api/` reaches FastAPI and unauthenticated `/auth/me` returns JSON 401 | PASS |
| Unknown API route returns 404 JSON (not SPA HTML) | PASS |
| Registration through public origin | PASS (201) |
| Login through public origin | PASS (200) |
| Session cookie `session_token`: HttpOnly, SameSite=Lax, Path=/ | PASS |
| CSRF cookie `csrf_token`: readable by script, not HttpOnly | PASS |
| Upload without CSRF header rejected | PASS (403) |
| Authenticated report upload with CSRF header | PASS (201) |
| Extraction ran (`text_extracted`, `Hemoglobin` in extracted text) | PASS |
| AI consent grant through public origin | PASS (201) |
| AI analysis ran in explicit simulated mode (`simulated: true`, label present) | PASS |
| Consent withdrawal | PASS (200, `withdrawn`) |
| Subsequent AI analysis rejected with `consent_withdrawn` | PASS (409) |
| Analysis history preserved after withdrawal | PASS |
| Sensitive report/download/processing/AI/admin routes reject unauthenticated calls | PASS (all 401) |
| Cross-patient report access rejected | PASS (403) |
| No API key/credential in responses | PASS |
| Logout with CSRF token | PASS (204) |
| Session invalid after logout | PASS (401) |
| Revoked session cookie cannot be reused | PASS (401) |
| Fresh login session valid | PASS (200) |
| Expired session (`sessions.expires_at` moved to the past) rejected | PASS (401) |

## 4. Notes

- For Docker Compose, a separate `infrastructure/nginx/docker.conf` is used.
  It proxies `/api/` to `backend:8000` and `/` to `frontend:5173`. The existing
  `infrastructure/nginx/nginx.conf` remains the host-run configuration.
- `COOKIE_SECURE=false` was used only because local verification runs over HTTP;
  production default remains secure cookies (`COOKIE_SECURE=true` default when
  `ENVIRONMENT=production`).
- No sensitive API or document route became publicly accessible.
- Browser E2E (`BROWSER_E2E_VERIFICATION.md`) ran against the same Nginx origin
  and passed 27/27 checks.
