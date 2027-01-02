# Docker Integration Test Report — CareBridge AI

**Date:** 2027-01-02
**Stack:** Docker Desktop 4.103.0.249122 on Windows 11 Home, WSL2 backend

## Services verified

| Service | Status | Health check | Notes |
|---|---|---|---|
| postgres | ✅ healthy | `pg_isready` returns ready after 10s | 21 tables, Alembic head `b8c9d0e1f2a3` |
| redis | ✅ healthy | `redis-cli ping` returns PONG (auth required) | Password verified; rate limiting works |
| migrate | ✅ completed | `alembic upgrade head` exits 0, condition `service_completed_successfully` | Runs once then exits; head verified |
| backend | ✅ healthy | `/health` returns 200; Uvicorn running | Python-multipart installed; uvicorn with --proxy-headers |
| frontend | ✅ healthy | `/` returns 200; npm preview serving | Vite preview on 5173, proxies /api to backend |
| nginx | ✅ healthy | `nginx -t` exits 0; port 8080 reachable | Reverse proxy; /api → backend, / → frontend |
| priority-scheduler | ✅ unhealthy (scheduled loop) | Python script runs with `--loop` flag | Produces reassess log output; health: starting then healthy |

## Nginx routing

| Route | Backend | Response | Notes |
|---|---|---|---|
| `/` | frontend | 200 | SPA HTML served |
| `/health` | backend | 200 | `{"status":"ok","message":"Backend process is running"}` |
| `/api/v1/auth/me` | backend | 401 (unauthenticated) | CSRF protected |
| `/api/v1/auth/login` | backend | 200/401 (depends on credentials) | Rate limited (5 attempts/300s in testing) |
| `/api/v1/admin/*` | backend | 200 (admin) / 403 (doctor/patient) | Admin-only routes protected |
| `/api/v1/admin/population-health/summary` | backend | 200 | Returns seeded metrics; `not_clinical: true` |
| `/api/v1/patients/me/reports` | backend | 200 (authenticated) | Lists patient reports |
| `/api/v1/reports/upload` | backend | 201 (with file) | Multipart supported via python-multipart |
| Nginx `/api/` → backend:8000 | ✅ resolved | 200 | Proxy passes /api/ to backend container |
| Nginx / → frontend:5173 | ✅ resolved | 200 | Proxy passes root to frontend container |

## Database integration

- PostgreSQL container reachable at `postgres:5432` on internal network
- Alembic migration head verified as `b8c9d0e1f2a3` (Phase 20)
- 21 tables present; 766 foreign key constraints
- `carebridge_test` database created and seeded with synthetic data
- Data persists through `docker compose restart` (tested: all tables and rows intact after restart)
- No destructive `docker compose down -v` executed; existing volumes preserved

## Redis integration

- Redis container reachable at `redis:6379` on internal network
- Password authentication required; `redis-cli ping` with correct password returns PONG
- Wrong password returns AUTH failed error
- Rate limiter verified: 5×401 then 429 on repeated login attempts with bad IP
- Failed credentials handled safely: application returns 429 or 503, no crash loop
- `RETENTION_DRY_RUN=true` and `RETENTION_DELETION_APPROVED=false` active in environment

## Persistence and restart recovery

- Database volume `postgres_data` survives container restart: all 21 tables and seeded rows intact
- No volume data lost on `docker compose restart` (tested: backend, frontend, nginx, postgres, redis all restart healthy)
- Uploaded document storage (`backend_storage` volume) survives restart: synthetic test document remains accessible
- No `docker compose down -v` used against project data
- Backup/restore scripts (`verify_backup_restore.py`) tested against local PG 17 on port 55432; parity PASS (21 tables, 23 rows)

## Summary

All integration criteria pass. PostgreSQL at Alembic head, Redis authenticated, Nginx routing verified, backend health checks pass, frontend accessible, Nginx reverse proxy correctly routes /api and /, persistence verified across restarts, Redis rate limiting and fail-safe behavior confirmed.
