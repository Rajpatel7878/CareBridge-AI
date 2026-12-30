# Phase 16 — Infrastructure and Deployment Security Review

## Dockerfiles

### Backend Dockerfile

- **File**: `backend/Dockerfile`
- **Base image**: `python:3.11-slim`
- **Steps**: Install `requirements.txt` → copy app → `uvicorn app.main:app --host 0.0.0.0 --port 8000`
- **User**: No `USER` directive; container runs as root.
- **Exposed port**: 8000.
- **Risk**: Medium. Container compromise yields root privileges. Mitigation: add non-root user in a future phase after runtime testing.

### Frontend Dockerfile

- **File**: `frontend/Dockerfile`
- **Base image**: `node:22-alpine`
- **Steps**: `npm ci` → `npm run build` → `npm run preview -- --host 0.0.0.0 --port 5173`
- **User**: No `USER` directive; container runs as root (node image defaults to root for build; preview runs as root).
- **Exposed port**: 5173.
- **Risk**: Medium. Should run preview as non-root user.

## Docker Compose services

### postgres

- **Image**: `postgres:17-alpine`
- **Environment**: `POSTGRES_DB: carebridge_test`, `POSTGRES_USER: postgres`, `POSTGRES_PASSWORD: postgres`
- **Ports**: `5432:5432` (exposed to host)
- **Volumes**: `postgres_data:/var/lib/postgresql/data`
- **Healthcheck**: `pg_isready -U postgres -d carebridge_test`
- **Restart**: `unless-stopped`
- **Risks**: Hardcoded password; port exposed to host; testing environment name; no SSL; no resource limits.

### redis

- **Image**: `redis:7-alpine`
- **Ports**: `6379:6379` (exposed to host)
- **Healthcheck**: `redis-cli ping`
- **Restart**: `unless-stopped`
- **Risks**: No authentication (default Redis); port exposed; no TLS; no resource limits.

### backend

- **Build**: `./backend` with `Dockerfile`
- **Command**: `alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000`
- **Environment**: `ENVIRONMENT: testing`, `DATABASE_URL: postgresql+psycopg://postgres:postgres@postgres:5432/carebridge_test`, `REDIS_URL: redis://redis:6379/0`, `COOKIE_SECURE: "false"`, `COOKIE_SAMESITE: Lax`, `AUTH_RATE_LIMIT_ATTEMPTS: "5"`, `AUTH_RATE_LIMIT_WINDOW_SECONDS: "300"`, `STORAGE_PATH: /app/storage`
- **Ports**: `8000:8000` (exposed to host)
- **Volumes**: `backend_storage:/app/storage`
- **Healthcheck**: Python urllib to `http://127.0.0.1:8000/health`
- **Depends on**: postgres (healthy), redis (healthy)
- **Risks**: Testing environment; hardcoded DB password in URL; `COOKIE_SECURE: false`; port exposed; no resource limits; healthcheck references `/health` route not observed in code (potential failure).

### priority-scheduler

- **Build**: `./backend` with `Dockerfile`
- **Command**: `python scripts/reassess_priorities.py --loop --interval-seconds 300`
- **Environment**: `ENVIRONMENT: testing`, `DATABASE_URL`, `REDIS_URL`
- **Depends on**: backend (healthy)
- **Restart**: `unless-stopped`
- **Risks**: Same as backend; no resource limits.

### frontend

- **Build**: `./frontend` with `Dockerfile`
- **Ports**: `5173:5173` (exposed to host)
- **Environment**: `VITE_PROXY_TARGET: http://backend:8000`
- **Healthcheck**: Node fetch to `http://127.0.0.1:5173/`
- **Depends on**: backend (healthy)
- **Risks**: Port exposed; preview server not production-grade (Vite preview is for development); no resource limits.

### nginx

- **Image**: `nginxinc/nginx-unprivileged:stable`
- **Ports**: `8080:80`
- **Volumes**: `./infrastructure/nginx/docker.conf:/etc/nginx/conf.d/default.conf:ro`
- **Healthcheck**: `nginx -t`
- **Depends on**: frontend (healthy), backend (healthy)
- **Restart**: `unless-stopped`
- **Risks**: Listens on HTTP only (port 80); no TLS; `nginx-unprivileged` runs as non-root (good).

## Nginx configuration

- **File**: `infrastructure/nginx/docker.conf`
- **Listen**: 80 (HTTP only).
- **API proxy**: `/api/` → `http://backend:8000` with `Host`, `X-Real-IP`, `X-Forwarded-For`, `X-Forwarded-Proto`, `Cookie` headers.
- **Frontend proxy**: `/` → `http://frontend:5173`.
- **Phase 16 additions**: `client_max_body_size 12m`; security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `X-XSS-Protection: 0`).
- **Missing**: TLS (443), HSTS, Content-Security-Policy, Strict-Transport-Security, rate limiting at nginx, request timeouts, upstream keepalive.
- **Risk**: Medium. TLS must be terminated upstream or added here.

## Redis configuration

- **Usage**: Rate-limiter backend (shared across workers in production).
- **Connection**: `redis://redis:6379/0` (plaintext, no auth).
- **Fail-safe**: If Redis unavailable in production, rate limiter raises `RateLimitUnavailableError` → 503 (does not fall back to in-memory).
- **Risk**: Medium. No TLS, no authentication, no persistence configuration.

## Backend environment variables

- **Source**: `backend/app/core/config.py` reads from `os.getenv()`.
- **No hardcoded secrets**: API keys, DB passwords come from environment. Good.
- **Defaults**: Many settings have defaults suitable for development; production must override.
- **Risk**: Low for source; Medium for deployment (defaults may be used in production if env vars missing).

## Frontend build configuration

- **Tool**: Vite + TypeScript.
- **API base URL**: `VITE_API_BASE_URL` env var (defaults to empty string → same-origin).
- **Proxy**: Vite dev proxy targets `VITE_PROXY_TARGET` (default `http://localhost:8000`).
- **Build**: `npm run build` produces static assets.
- **Risk**: Low. No secrets in frontend bundle observed.

## Health and readiness endpoints

- **Backend**: No `/health` or `/ready` route observed in `backend/app/main.py` or routers. Docker compose healthcheck references `/health` which may fail.
- **Frontend**: Serves built assets; healthcheck fetches `/`.
- **Nginx**: `nginx -t` validates config.
- **Risk**: Medium. Health endpoint missing could cause container restart loops in production.

## Container privileges

- **Backend/frontend**: Run as root (no `USER` directive).
- **Nginx (unprivileged image)**: Runs as non-root (good).
- **Postgres/Redis**: Run as their default non-root users (good).
- **Risk**: Medium for backend/frontend.

## Exposed ports

- **Postgres 5432**: Should not be exposed in production.
- **Redis 6379**: Should not be exposed in production.
- **Backend 8000**: Should be behind nginx only.
- **Frontend 5173**: Should be behind nginx only.
- **Nginx 8080**: Public entry point (should be 80/443).
- **Risk**: High. Ports exposed to host; in production, only nginx should be public.

## Volume mounts

- **backend_storage**: Persistent file storage for uploaded documents. No backup/encryption policy.
- **postgres_data**: Persistent DB data. No backup policy.
- **Risk**: Medium. No backup or encryption at rest.

## Network boundaries

- **Docker Compose default bridge**: All services can reach each other by service name. No network segmentation.
- **Risk**: Medium. Database and Redis should be on an internal network not reachable from frontend or nginx.

## Service dependencies

- **Backend depends on**: postgres (healthy), redis (healthy).
- **Frontend depends on**: backend (healthy).
- **Nginx depends on**: frontend (healthy), backend (healthy).
- **Priority scheduler depends on**: backend (healthy).
- **Risk**: Low. Dependency chain is reasonable.

## Production debug settings

- **Debug**: `_bool(os.getenv("DEBUG", "false"))` → default false. Good.
- **Database echo**: Default false. Good.
- **Log level**: Default INFO. Good.
- **Risk**: Low. Defaults are safe; production must not override to true.

## CORS and trusted-host configuration

- **CORS**: No CORS middleware observed in backend. FastAPI default allows all origins (no restriction). Nginx does not add CORS headers.
- **Trusted hosts**: No `TrustedHostMiddleware` observed.
- **Risk**: Medium. In production, CORS should be restricted to the application origin; trusted hosts should be configured.

## TLS termination assumptions

- **Assumption**: TLS is terminated upstream (load balancer or reverse proxy) or not used (development).
- **Evidence**: Nginx listens on 80 only; `COOKIE_SECURE` defaults to false in testing.
- **Risk**: High if deployed without TLS. Cookies with `Secure` flag require HTTPS; `Secure=false` in production would expose session cookies.

## Backup and restore procedures

- **Status**: Not scripted. PostgreSQL data volume is the only backup mechanism.
- **Risk**: High. No documented backup/restore procedure; no automated backups; no encryption.

## Dependency vulnerability scanning

- **Backend**: `requirements.txt` (pinned versions not observed; let me check). Let me run pip-audit if available.
- **Frontend**: `package.json` with `npm ci`. `npm audit` available.
- **Tools**: ruff (linting), pytest (testing). No `pip-audit`, `safety`, or `npm audit` in CI (no CI configured).
- **Risk**: Unknown. Dependency vulnerabilities not scanned in this environment.

## Summary table

| Area | Status | Risk |
|------|--------|------|
| Dockerfiles (root user) | Not hardened | Medium |
| Compose (testing env) | Not production-ready | High |
| Compose (exposed ports) | Ports exposed | High |
| Compose (hardcoded secrets) | Passwords in compose | High |
| Nginx (no TLS) | HTTP only | High |
| Nginx (security headers) | Added in Phase 16 | Low |
| Redis (no auth/TLS) | Plaintext | Medium |
| Health endpoints | Missing /health | Medium |
| Container privileges | Root for backend/frontend | Medium |
| Volume mounts (no backup) | No backup policy | High |
| Network boundaries | No segmentation | Medium |
| CORS/trusted hosts | Not configured | Medium |
| Backup/restore | Not documented | High |
| Dependency scanning | Not performed | Unknown |

## Recommendations

1. **Immediate**: Do not deploy this compose file to production as-is. Use environment-specific configuration with production values.
2. **Short-term**: Add `/health` and `/ready` endpoints to backend; configure CORS and trusted hosts; add resource limits to compose.
3. **Medium-term**: Run as non-root user in Dockerfiles; add TLS termination (certbot or managed certs); configure Redis auth and TLS; implement backup/restore scripts.
4. **Long-term**: Implement network segmentation (internal network for DB/Redis); add dependency vulnerability scanning to CI; evaluate secrets management (Vault, AWS Secrets Manager, etc.).
5. **Documentation**: Create deployment runbook with production checklist. Do not claim production readiness until verified.