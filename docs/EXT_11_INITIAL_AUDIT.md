# EXT-11 Initial Audit Report

## Audit Scope

This audit inspects the CareBridge AI repository for EXT-11 (Trusted TLS and Production Domain) compliance. The audit covers Nginx configuration, Docker Compose, frontend, backend, environment configurations, cookie/session/CSRF settings, TLS certificates, health checks, and deployment documentation.

## 1. Nginx Configuration Audit

### `infrastructure/nginx/nginx.conf` (Development)
- `server_name localhost` — hardcoded, not production-ready
- No HTTPS listener (only port 80)
- No security headers
- API proxy passes `http://localhost:8000` (insecure)
- No HTTP-to-HTTPS redirect
- No HSTS

### `infrastructure/nginx/docker.conf` (Staging/Development)
- `server_name localhost` — hardcoded
- Listens on port 8080 (non-root unprivileged user)
- Has security headers but no HSTS (HSTS requires HTTPS)
- API proxy to `http://backend:8000`
- Frontend proxy to `http://frontend:5173`
- No HTTP-to-HTTPS redirect

### `infrastructure/nginx/production.conf` (Production)
- Listens on port 8443 with TLS
- `server_name _` — wildcard, not driven by environment variable
- TLS certificate paths hardcoded: `/etc/nginx/certs/fullchain.pem` and `/etc/nginx/certs/privkey.pem`
- HTTP-to-HTTPS redirect present but routes all traffic to HTTPS unconditionally
- ACME challenge path `/var/www/certbot` configured
- Security headers present (HSTS, X-Content-Type-Options, X-Frame-Options, Referrer-Policy, Permissions-Policy, X-XSS-Protection, Content-Security-Policy)
- TLS 1.2 and 1.3 supported with appropriate cipher suites
- `client_max_body_size 12m`
- Backend proxy to `http://backend:8000`
- Frontend proxy to `http://frontend:5173`
- Health check at `/health`

## 2. Docker Compose Configuration Audit

### `docker-compose.yml`
- Nginx service uses `infrastructure/nginx/docker.conf` (development config)
- No production TLS volume mounts
- No certbot volume
- Environment vars: `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `REDIS_PASSWORD`
- No `APP_DOMAIN`, `ACME_EMAIL`, `TLS_MODE`, or domain-related variables
- Frontend network: `edge`; Backend and Redis on `internal` only
- No restart policy issues; `unless-stopped` used

### `docker-compose.prod.yml`
- Overrides nginx ports to map `80:8080` and `443:8443`
- Volumes: `./infrastructure/nginx/production.conf`, `./certs`, `./certbot-webroot`
- Nginx depends on frontend and backend healthy services
- Postgres and Redis no longer have port mappings (good — internal only)
- `COOKIE_SECURE: "true"` in production override
- `COOKIE_SAMESITE: Lax` in production override
- `AI_SIMULATED_MODE: "false"` 
- No `APP_DOMAIN` or `ACME_EMAIL` env vars defined
- No renewal service configured

## 3. Frontend Configuration Audit

### `frontend/vite.config.ts`
- `VITE_PROXY_TARGET` defaults to `http://127.0.0.1:8000` (insecure HTTP)
- Proxy config for `/api` routes only
- No `PUBLIC_BASE_URL` awareness
- Development proxy mode only

### `frontend/src/services/apiClient.ts`
- `API_BASE_URL` from `import.meta.env.VITE_API_BASE_URL`
- Defaults to `''` (empty) when not set
- Uses `credentials: 'include'` for cookie-based sessions
- CSRF token retrieval from document cookies

### `frontend/.env.example`
- `VITE_API_BASE_URL=http://localhost:8000` — hardcoded development URL
- No `VITE_PUBLIC_BASE_URL` or domain-aware config

## 4. Backend Configuration Audit

### `backend/app/core/config.py`
- No `APP_DOMAIN` setting
- No `PUBLIC_BASE_URL` setting
- `COOKIE_SECURE` defaults to `"true"` in production, `"false"` in development
- `COOKIE_SAMESITE` defaults to `"Lax"`
- `cookie_domain` defaults to `None` (not set from env)
- No `TLS_MODE`, `ACME_EMAIL`, or domain validation settings

### `.env` (current user file)
- `[BLOCKED]` — content not readable, cannot verify

### `.env.example`
- `VITE_API_BASE_URL=http://localhost:8000` — development only
- `COOKIE_SECURE=false` — development default
- `COOKIE_SAMESITE=Lax`
- No `APP_DOMAIN`, `ACME_EMAIL`, `TLS_MODE`, `TLS_CERT_PATH`, `TLS_KEY_PATH`, `HTTP_TO_HTTPS_REDIRECT`, `PUBLIC_BASE_URL`

## 5. Cookie, Session, CSRF, CORS Settings Audit

### Backend (`auth_service.py`)
- `create_session` sets `secure=_config_mod.settings.cookie_secure`
- `create_session` uses `samesite=_config_mod.settings.cookie_samesite`
- `create_session` uses `domain=_config_mod.settings.cookie_domain` (currently `None`)
- CSRF token handling: generates raw CSRF token, stores hash in session
- CSRF validation in middleware: compares cookie token with header token
- Session validation checks expiry and idle timeout

### Cookie Settings (from config)
- `cookie_secure`: defaults to `"false"` in development, `"true"` in production
- `cookie_samesite`: defaults to `"Lax"`
- `cookie_domain`: not set (None)

### CSRF Protection
- CSRF tokens generated per session
- Token comparison in middleware
- Csrf cookies and header-based validation
- No evidence of CSRF token leakage in logs/responses

### CORS
- No CORS middleware visible in the inspected code
- Frontend `apiClient.ts` does not set explicit CORS headers
- Frontend Vite proxy has `changeOrigin: true` but no origin restrictions

## 6. TLS Certificate Audit

### Existing Certificate Paths
- `production.conf` references `/etc/nginx/certs/fullchain.pem` and `/etc/nginx/certs/privkey.pem`
- No certificates currently exist in the repository
- No certificate renewal scripts present
- No Certbot or ACME configuration in the repository
- Docker volumes mount certs read-only: `./certs:/etc/nginx/certs:ro`
- Certbot webroot: `./certbot-webroot`

### Certificate Status
- No valid TLS certificates in the repository
- No self-signed certificates present (good — none to audit)
- No renewal cronjobs or systemd timers
- No certificate expiration monitoring

## 7. Health Checks and Service Dependencies Audit

### PostgreSQL
- Health check: `pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"`
- Interval: 10s, timeout: 5s, retries: 5
- Depends on by: `migrate`, `backend`, `priority-scheduler`

### Redis
- Health check: `redis-cli -a "$REDIS_PASSWORD" ping | grep PONG`
- Interval: 10s, timeout: 5s, retries: 5
- Depends on by: `backend`, `priority-scheduler`

### Backend
- Health check: `python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"`
- Interval: 10s, timeout: 5s, retries: 5
- Depends on: `postgres`, `redis`, `migrate`

### Frontend
- Health check: `node -e "fetch('http://127.0.0.1:5173/').then(...)"`
- Interval: 10s, timeout: 5s, retries: 5
- Depends on: `backend`

### Nginx
- Health check: `nginx -t`
- Interval: 10s, timeout: 5s, retries: 5
- Depends on: `frontend`, `backend`

## 8. Deployment Documentation Audit

### Existing docs referenced:
- `docs/PRODUCTION_SECURITY_CHECKLIST.md` — referenced in production.conf but not found in audit
- `docs/FINAL_TECHNICAL_AUDIT_REPORT.md` — general audit report
- `docs/FINAL_EXTERNAL_BLOCKERS_REGISTER.md` — external blocker tracking
- `docs/EXT_12_CLOSURE_REPORT.md` — previous closure report
- Multiple phase completion reports (PHASE_1 through PHASE_20)
- `docs/DOCKER_ENVIRONMENT_BASELINE.md` — Docker environment baseline
- `docs/DOCKER_IMAGE_SECURITY_REPORT.md` — Docker image security
- `docs/DOCKER_INTEGRATION_TEST_REPORT.md` — Docker integration tests
- `docs/DOCKER_RUNTIME_SECURITY_REPORT.md` — Docker runtime security

## 9. Configuration References to Remove

### Hardcoded development references found:
- `localhost` in `nginx.conf` server_name
- `127.0.0.1` in backend health check
- `http://localhost:8000` in `docker-compose.yml` comments
- `http://127.0.0.1:8000` in frontend health check
- `http://127.0.0.1:5173` in frontend health check
- `http://backend:8000` in nginx docker.conf proxy (internal, acceptable)
- `http://frontend:5173` in nginx docker.conf proxy (internal, acceptable)
- Development-only env defaults

## 10. Summary of Issues to Fix

1. **No production domain configuration** — no `APP_DOMAIN` or `PUBLIC_BASE_URL` env vars
2. **No TLS certificate setup** — no Certbot, no ACME configuration, no certificate paths in compose
3. **Nginx server_name is `_` wildcard** in production.conf, not environment-driven
4. **Frontend proxy target hardcoded** to `http://127.0.0.1:8000` in vite.config.ts
5. **No HTTP-to-HTTPS redirect** configuration that respects ACME challenges
6. **Cookie settings not fully production-ready** — need domain-aware configuration
7. **No certificate renewal mechanism** — no scheduled renewal, no post-renewal nginx reload
8. **DNS and external dependencies not addressed** — no domain registration, no DNS records
9. **Development URLs leaked in configs** — `localhost`, `127.0.0.1` references
10. **No domain validation** — no rejection of invalid domain formats