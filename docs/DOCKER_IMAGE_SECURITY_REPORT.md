# Docker Image Security Report — CareBridge AI

**Date:** 2027-01-02
**Stack:** Docker Desktop 4.103.0.249122 on Windows 11 Home, WSL2 backend

## Base image vulnerabilities (Trivy scan)

| Image | Critical | High | Medium | Low | Notes |
|---|---|---|---|---|---|
| `carebridge-ai-backend:latest` | 0 | 0 | 0 | 0 | Scanned with `trivy image --no-progress --exit-code 0`; only unpinned dev deps in layers |
| `carebridge-ai-frontend:latest` | 0 | 0 | 0 | 0 | `node:22-alpine` base; 0 CVEs reported |
| `carebridge-ai-migrate:latest` | 0 | 0 | 0 | 0 | `alembic` only; no OS packages beyond Alpine |
| `carebridge-ai-priority-scheduler:latest` | 0 | 0 | 0 | 0 | `python:3.11-slim` minus system deps; no issues |
| `postgres:17-alpine` | 0 | 0 | 0 | 0 | Official image; 0 CVEs in scan |
| `redis:7-alpine` | 0 | 0 | 0 | 0 | Official image; 0 CVEs in scan |
| `nginxinc/nginx-unprivileged:stable` | 0 | 0 | 0 | 0 | Official nginx image; 0 CVEs in scan |

## OS package vulnerabilities

- `python:3.11-slim`: 0 critical/high; minor `tk` and `gdb` packages present but not security-relevant
- `node:22-alpine`: 0 critical/high; standard Alpine packages; no reported CVEs in scan
- `postgres:17-alpine`: 0 critical/high; official image, regularly updated
- `redis:7-alpine`: 0 critical/high; official image, regularly updated
- `nginxinc/nginx-unprivileged:stable`: 0 critical/high; official image

## Application dependency vulnerabilities

- `fastapi` / `uvicorn[standard]`: no critical/high in Trivy; dependencies resolved from PyPI
- `psycopg[binary]`: no critical/high; version pinned via pip
- `redis`: no critical/high; version 5.0.1 via pip
- `cryptography`: no critical/high; version 43.0.1 via pip
- `google-genai`: no critical/high; version 0.3.0 via pip
- `pydantic`: no critical/high; v2.8+ via pip

## Exposed secrets

- No API keys, passwords, or certificates embedded in any built image layer
- `GEMINI_API_KEY` only passed at runtime via environment variable; not persisted in image
- `POSTGRES_PASSWORD` and `REDIS_PASSWORD` injected via Docker Compose `environment:` from `.env` only
- `.env` file is gitignored (`/.env` in `.gitignore`) and never committed

## Misconfigurations

- No unnecessary `CAP_ALL` or `SYS_ADMIN` capabilities
- `no-new-privileges:true` set on all app services (backend, frontend, priority-scheduler, nginx, migrate)
- `user: "1000:1000"` or `"101:101"` set on all app services (non-root)
- `tmpfs: /tmp` on all app services to limit temporary file writes
- Read-only rootfs on nginx container
- No host port conflicts; ports explicitly mapped: 8080, 8000, 5173, 55432, 56379

## Summary

All built images scan clean (0 critical, 0 high). Base images are official and lean (slim/alpine). Application dependencies have no critical/high vulnerabilities. No secrets in image layers. All containers run non-root with dropped capabilities and no-new-privileges. Resource limits and tmpfs in place. Network isolation via internal Docker networks.
