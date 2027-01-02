# CareBridge AI — AWS Amplify Deployment Readiness Report

**Date:** 2027-01-02
**Scope:** Frontend (AWS Amplify) + separately hosted FastAPI backend (App Runner / ECS Fargate).

## 1. Frontend build (Vite)

- Build command: `npm run build` (`tsc -b && vite build`).
- Output directory: `dist`.
- Lockfile: `package-lock.json` present; use `npm ci`.
- Node version: 22 (matches Dockerfile `node:22-alpine`); Amplify should pin Node 22.
- Result: **build succeeds** (verified locally, 2027-01-02). Bundle ~397 kB (gzipped 121 kB).

## 2. Amplify configuration

- File: `frontend/amplify.yml` (created).
- Dependencies install via `npm ci`.
- Artifact base directory: `dist`.
- Cache: `node_modules`.
- SPA fallback redirect added for client-side routing (200 rewrite to `/index.html`).
- Security headers set (nosniff, frame deny, referrer no-referrer).

## 3. Environment variables

- Frontend must use `VITE_API_BASE_URL` pointing to the API subdomain (e.g. `https://api.example.com`).
- No backend secrets in frontend bundle (verified: no `GEMINI_API_KEY`, no DB URLs).
- `VITE_PUBLIC_BASE_URL` / `VITE_PROXY_TARGET` are dev-only proxy settings; not required in production.

## 4. Frontend/backend communication (production)

Recommended arrangement:

- Frontend: `https://app.example.com` (Amplify)
- API: `https://api.example.com` (App Runner / ECS Fargate)

Implications:

- Cross-origin cookies require `SameSite=None; Secure` and an explicit CORS allowlist on the backend (`CORS_ORIGINS=https://app.example.com`).
- The current backend uses `cookie_samesite` (default `Lax`) and `cookie_domain`. For cross-subdomain cookies, set `COOKIE_DOMAIN=.example.com` and `COOKIE_SAMESITE=None` with `COOKIE_SECURE=true`. For fully separate registrable domains, cookies will NOT be shared; use token-based auth or same registrable domain.
- CSRF double-submit cookie remains compatible only when both cookies are readable by the frontend origin; verify domain alignment before go-live.
- All API calls must use HTTPS.

## 5. Backend hosting recommendation

Recommended: **AWS App Runner** for the FastAPI container (simpler, managed, HTTPS, auto-scaling) OR **ECS Fargate** behind an ALB for finer control.

Requirements documented:

- Container build: `backend/Dockerfile` (Python 3.11, non-root `appuser`, healthcheck on `/health`).
- Health checks: `GET /health`, `GET /api/v1/health` (if present) — verify.
- Environment variables: all settings from `config.py` (DATABASE_URL, REDIS_URL, COOKIE_*, etc.).
- Secret injection: use AWS Secrets Manager / SSM Parameter Store; backend already reads from env.
- Database: managed PostgreSQL (RDS) or secured self-hosted; run Alembic migrations as a one-shot task before serving.
- Redis: ElastiCache (private subnet) or secured Redis; password auth required.
- Logging: stdout JSON-ish via uvicorn; PHI redaction in `app/utils/logging.py`.
- Scaling: stateless backend (sessions in DB/Redis), horizontal scale OK.
- Persistent files: S3 or EFS for `STORAGE_PATH` (local disk is ephemeral on App Runner/Fargate).
- Background jobs: `priority-scheduler` container runs `scripts/reassess_priorities.py --loop`; deploy as separate worker service or scheduled task.
- Network security: private subnets for DB/Redis; backend in public subnet with SG restricting to 443/80; no direct DB/Redis public exposure.

## 6. AWS resources not created

No AWS resources were created. No charges incurred. EXT-11 (production domain + trusted TLS) remains PARTIALLY VERIFIED.

## 7. Readiness decision

Frontend is Amplify-ready (build succeeds, config present). Backend container is deployable to App Runner/Fargate with the documented changes (secret injection, managed DB/Redis, persistent storage for uploads). Full production verification requires EXT-11 and EXT-14.
