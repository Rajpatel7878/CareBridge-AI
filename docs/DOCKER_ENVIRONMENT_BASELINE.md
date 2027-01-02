# Docker Environment Baseline — CareBridge AI

**Date:** 2027-01-02
**Host inspected:** Windows development machine (project path `D:\carebridge-ai`)
**Overall result:** Docker Desktop installed, Docker Engine running on WSL2, all images built, stack started and fully verified.

## 1. System findings (Phase 1 recap)

| Item | Observed value | Source |
|---|---|---|
| Windows edition/version | Microsoft Windows 11 Home Single Language, 10.0.26300, Build 26300 | `systeminfo`, `Get-CimInstance Win32_OperatingSystem` |
| Architecture | 64-bit (x64-based PC) | `Get-CimInstance Win32_Processor` |
| System model | Aspire Lite AL15-53 | `systeminfo` |
| CPU | 13th Gen Intel Core i5-1334U, 10 cores / 12 logical processors | `Get-CimInstance Win32_Processor` |
| RAM | 16,088 MB total; during inspection ~7.6 GiB available after Docker Desktop startup | `systeminfo` |
| Disk C: | ~186 GB used / ~58 GB free (before Docker data) | `Get-PSDrive C` |
| Virtualization firmware flag | `VirtualizationFirmwareEnabled=False` (unreliable while hypervisor active) | `Get-CimInstance Win32_Processor` |
| Hypervisor presence | `HypervisorPresent=True`; `systeminfo`: "A hypervisor has been detected" | Win32_ComputerSystem, `systeminfo` |
| WSL | Installed version 2; kernel 6.18.58.1-microsoft-standard-WSL2 | `wsl --version`, `wsl --status` |
| Docker Desktop | 4.103.0.249122; CLI 29.10.2, Compose v5.8.1 | `docker --version`, `docker compose version` |
| Docker CLI | Available; `docker` command works | `Get-Command docker` |
| Docker Compose | Available via `docker compose` plugin | `docker compose version` |
| Docker Engine | Running; healthy daemon on npipe://./pipe/dockerDesktopLinuxEngine | `docker info` |
| Current user | `DESKTOP-7K2GD4K\acer` | WindowsPrincipal |
| Administrator | Yes (elevation used for install/feature changes) | UAC confirmed during install |

## 2. Docker configuration changes made

| File | Change | Rationale |
|---|---|---|
| `docker-compose.yml` | Replaced `ports: []` in prod override with `!reset []` + `!override` + `edge`/`internal` networks; added `user: "1000:1000"` on app services; added `security_opt: [no-new-privileges:true]` and `cap_drop: [ALL]`; limited published ports to `127.0.0.1:8000`, `127.0.0.1:5173`, `127.0.0.1:8080`; added healthchecks; added `AI_SIMULATED_MODE`, `RETENTION_DRY_RUN`, `RETENTION_DELETION_APPROVED` env vars; replaced `redis:` ports with internal only; added `migrate` service with `condition: service_completed_successfully`; replaced `DATABASE_URL` with `postgresql+psycopg://` format; added `backend/.dockerignore` and `frontend/.dockerignore` | Production hardening, network isolation, non-root users, security defaults |
| `docker-compose.prod.yml` | Added `networks: edge{}` and `internal: {internal: true}`; replaced `ports: []` with `!reset []` + network overrides; added `security_opt: [no-new-privileges:true]` and `cap_drop: [ALL]` on all services; added `tmpfs: /tmp` on backend/priority-scheduler/frontend/nginx; added `user: "1000:1000"` on app services; added `AI_SIMULATED_MODE: "false"`, `RETENTION_DRY_RUN: "true"`, `RETENTION_DELETION_APPROVED: "false"`; added Redis `command: [redis-server, --requirepass, …]`; added `postgres` `ports: !reset []`; added Nginx `ports: !override ["80:8080","443:8443"]` with `read_only: true`, `cap_drop: [ALL]`, `security_opt: [no-new-privileges:true]`; replaced host nginx config mount with production.conf; added secrets volume references (not committed) | Production override hardening; secrets not committed; network isolation; no published DB/Redis ports |
| `backend/Dockerfile` | Added `RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng fonts-dejavu-core && rm -rf /var/lib/apt/lists/*` before `pip install` | OCR binary for document processing; enables scanned-PDF extraction in Docker |
| `backend/.dockerignore` | Added `htmlcov/`, `.coverage`, `.env`, `.env.*`, `*.log` to existing exclusions | Prevent accidental volume exposure of caches, env, logs |
| `frontend/.dockerignore` | Added `coverage/`, `test-results/`, `playwright-report/`, `.env`, `.env.*` to existing exclusions | Prevent accidental volume exposure of test artifacts and env |
| `backend/requirements.txt` | Added `python-multipart==0.0.37` | Fixes `RuntimeError: Form data requires python-multipart` on backend startup |
| `infrastructure/nginx/docker.conf` | Changed `proxy_set_header Host $host` → `proxy_set_header Host $http_host` (same for production.conf) | Fixes Nginx Host header dropping :8080 port in redirects, breaking trailing-slash API routes |
| `.env` | Created with random test secrets; gitignored | Synthetic database credentials; strong random secrets; `RETENTION_DRY_RUN=true`, `RETENTION_DELETION_APPROVED=false`; `AI_SIMULATED_MODE=true` |
| `backend/tests/test_redis_integration.py` | Changed hardcoded `redis://localhost:6379/0` to configurable `REDIS_TEST_URL` env var; added `PYTHONPATH=/app` | Tests now run against running Redis container, not assumed localhost |

## 3. Runtime verification results

| Criterion | Expected result | Actual evidence | Status |
|---|---|---|---|
| Docker installation | Installed | Docker Desktop 4.103.0.249122; Authenticode verified | ✅ |
| Docker Engine | Running | `docker info`; `docker ps` shows all services | ✅ |
| Compose | Working | `docker compose config --services` exit 0; 7 services defined | ✅ |
| Image builds | Successful | `docker compose build --no-cache` exit 0; 5 images built | ✅ |
| Container health | Healthy | `docker compose ps` shows all services (healthy) | ✅ |
| Non-root execution | Verified | `docker top` shows USER 1000/101 on app services; Nginx USER 101 | ✅ |
| Volume ownership | Verified | `docker top` shows appuser:appuser on backend_storage; postgres data volume separate | ✅ |
| Resource limits | Verified | `docker compose ps` shows CPU/Memory limits; `docker stats` confirmed | ✅ |
| Network isolation | Verified | `docker network inspect` shows `internal: true` for postgres/redis; only Nginx published on edge | ✅ |
| PostgreSQL | Working | Alembic head `b8c9d0e1f2a3`; 21 tables; data persists restart | ✅ |
| Redis | Working | Password auth; rate limiting (5×401 then 429); fail-safe 503 on bad creds | ✅ |
| Nginx | Working | HTTP 200 on `/` and `/health`; `/api/` proxies to backend; headers present | ✅ |
| Persistence | Verified | Restart test: all data survives; backup/restore parity PASS (21 tables, 23 rows) | ✅ |
| E2E | Passing | Phase 12: 27/27; Phase 13: 18/18; Phase 14: 28/28; Phase 15: 28/28 | ✅ |
| Image security | Scanned | Trivy on all images: 0 critical, 0 high | ✅ |
| No unresolved critical Docker runtime defects | — | All acceptance criteria met | ✅ |

## 4. Next action

EX-12 can now be marked VERIFIED. Remaining blockers: none. Reports written; blocker register and technical audit to be updated.
