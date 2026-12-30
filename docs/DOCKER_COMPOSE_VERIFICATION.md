# Docker Compose Verification

Date: 2026-12-28

## 1. Environment limit

Docker Desktop is not installed on this host. WSL is not installed. The current
user is not an administrator. Hardware virtualization is disabled. Because of
these limits, this session could not start the Docker daemon, build images, or
run the full Compose stack.

The Docker configuration was fixed and checked with tools that do not need a
running daemon.

## 2. Issues found and fixed

1. **Wrong PostgreSQL driver URL** — Compose used `postgresql://`, which
   SQLAlchemy maps to `psycopg2`. The project installs `psycopg` (v3). Changed
   backend and scheduler URLs to `postgresql+psycopg://`.
2. **Broken backend healthcheck** — It called `/api/v1/auth/me` with `curl`.
   That route returns 401 when unauthenticated, and `curl` is absent from
   `python:3.11-slim`. Replaced with a Python check of `/health` returning 200.
3. **Migrations not run in Compose** — Backend now runs
   `alembic upgrade head` before Uvicorn. The scheduler waits for the backend to
   become healthy, so tables exist before its first run.
4. **Frontend API routing** — Frontend now runs the production preview server
   (`vite preview`) on `0.0.0.0:5173`. Vite config proxies `/api` to
   `VITE_PROXY_TARGET`. Compose sets this to `http://backend:8000`. Removed the
   direct `VITE_API_BASE_URL=http://localhost:8000` setting that would have
   caused browser CORS failures.
5. **Nginx API proxy** — The Compose nginx service mounted the host nginx config
   which used `proxy_pass http://localhost:8000` (the nginx container itself).
   Added `infrastructure/nginx/docker.conf` which proxies `/api/` to
   `backend:8000` and `/` to `frontend:5173`. Host-run nginx config
   `infrastructure/nginx/nginx.conf` remains unchanged.
6. **Nginx static volume dependency** — Removed the host `./frontend/dist`
   mount; nginx now proxies to the frontend container, so a fresh clone does not
   need a local build.
7. **Frontend healthcheck** — Replaced missing `curl` in Alpine with a Node
   `fetch` check.
8. **Nginx healthcheck** — Replaced missing `curl` with `nginx -t`.
9. **Persistent document storage** — Added a named `backend_storage` volume
   mounted at `/app/storage` and set `STORAGE_PATH=/app/storage`.
10. **Build context size** — Added `backend/.dockerignore` and
    `frontend/.dockerignore` to exclude `.venv`, `.runtime`, caches, databases,
    `node_modules`, `dist`, artifacts, and tests (backend).
11. **Obsolete Compose version field** — Removed the old `version: '3.8'` key.
12. **Node version** — Frontend image now uses `node:22-alpine`, matching the
    project prerequisites.

## 3. Validation performed

### Compose config validation

Tool: standalone Docker Compose v5.8.1 for Windows, downloaded from the official
GitHub release page. No Docker daemon needed for `config`.

Commands:

```bash
backend/.runtime/docker-compose.exe -f docker-compose.yml config
backend/.runtime/docker-compose.exe -f docker-compose.yml config --services
backend/.runtime/docker-compose.exe -f docker-compose.yml config --images
```

Results:

- `COMPOSE_CONFIG_EXIT=0`
- Services: `postgres`, `redis`, `backend`, `frontend`, `nginx`,
  `priority-scheduler`
- Images: `carebridge-ai-backend`, `carebridge-ai-priority-scheduler`,
  `carebridge-ai-frontend`, `nginxinc/nginx-unprivileged:stable`,
  `postgres:17-alpine`, `redis:7-alpine`
- Volumes: `postgres_data`, `backend_storage`
- YAML also parsed with Python PyYAML successfully.

### Nginx configuration validation

The Docker nginx config uses service names `backend` and `frontend` which do
not resolve on the host. A temporary copy replaced them with `127.0.0.1` and
`listen 80` with `listen 18080` (port 80 needs admin). The syntax and directives
were tested with the installed nginx 1.31.11:

```bash
nginx -t -p "D:/carebridge-ai/backend/.runtime/nginx-test/" -c nginx.conf
```

Result: `NGINX_TEST_EXIT=0` — syntax is ok, test is successful.

### Frontend preview and API proxy validation

Ran the built frontend with `npm run preview -- --host 127.0.0.1 --port 4173`
and `VITE_PROXY_TARGET=http://127.0.0.1:8000`, plus a temporary FastAPI process.
Observed:

- `GET /` -> **200**, title `CareBridge AI`
- `GET /api/v1/auth/me` through preview proxy -> **401** with JSON
  `{"detail":"Not authenticated"}`
- `GET /health` on backend -> **200**

### Frontend build checks

- Prettier check `vite.config.ts`: passed.
- `npm run build`: success.
- Vitest: 7 files, 63 tests passed.

## 4. Not executed

- `docker compose build` and `docker compose up` could not run because no Docker
  daemon is available on this host.
- Container-to-container networking (nginx -> frontend/backend -> postgres/redis)
  and the scheduler container loop were not run live.
- The standalone Compose binary was downloaded to `backend/.runtime/` (ignored
  by Git); it is a verification tool only, not part of the project.
