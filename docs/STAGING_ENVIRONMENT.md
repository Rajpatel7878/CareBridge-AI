# Staging Environment

## 1. Purpose

Staging mirrors the intended production architecture. It uses synthetic data only. Real patient records must never be copied into staging.

## 2. Components

- Nginx reverse proxy (TLS termination in production; plain HTTP acceptable only in isolated local staging).
- React frontend (built assets served via Vite preview or Nginx).
- FastAPI backend (Uvicorn).
- PostgreSQL 17 (persistent volume).
- Redis 7 (sessions, rate limiting, caching).
- Persistent storage volume for uploaded documents.
- Health checks for each service.
- Centralized logs (container stdout/stderr collected by the host or log aggregator).

## 3. Architecture Diagram (Logical)

```
Client -> Nginx -> Frontend (static assets)
                -> Backend (FastAPI) -> PostgreSQL
                                    -> Redis
                                    -> Storage volume
```

## 4. Environment Variables

Staging uses a separate environment file or secret store. Required variables:

- `ENVIRONMENT=staging`
- `DATABASE_URL` (staging PostgreSQL, separate credentials)
- `REDIS_URL`
- `SESSION_SECRET` (staging-only, strong random)
- `COOKIE_SECURE=true`
- `COOKIE_SAMESITE=Strict` (or Lax per policy)
- `GEMINI_API_KEY` (backend only; separate key from development)
- `AI_SIMULATED_MODE=false` only if real key is available and approved
- `STORAGE_PATH` pointing to the persistent volume
- `VITE_API_BASE_URL` empty (same-origin via Nginx)

Staging secrets must differ from development and production.

## 5. Health Checks

- Backend: `GET /health` returns 200.
- Frontend: root path returns 200.
- PostgreSQL: `pg_isready`.
- Redis: `redis-cli ping`.
- Nginx: `nginx -t`.

## 6. Data Policy

- Synthetic data only.
- No real patient records, emails, or identifiers.
- Seed scripts use synthetic users and documents.
- Database backups are stored in a separate, access-controlled location.

## 7. Security Controls

- Non-root containers.
- Secrets stored in GitHub Actions secrets or a secret manager.
- TLS required before public exposure.
- Rate limiting enabled.
- CSRF protection enabled.
- Debug endpoints disabled.

## 8. Logs and Monitoring

- Application logs to stdout/stderr.
- Nginx access and error logs.
- Health check failures trigger restart via Compose `restart: unless-stopped`.
- No patient information, tokens, or secrets in logs.

## 9. Status

Configured in repository (Compose file and Nginx config). Not deployed or runtime-verified in this phase.
