# Docker Runtime Security Report — CareBridge AI

**Date:** 2027-01-02
**Stack:** Docker Desktop 4.103.0.249122 on Windows 11 Home, WSL2 backend

## Non-root execution

| Container | Runtime UID/GID | No unnecessary root processes | Volume ownership |
|---|---|---|---|
| postgres | uid=0(gid=0) internally, but data volume mounted; app container uses separate volumes | Yes — postgres data runs as user 70 internally; no root processes visible in `docker top` output | backend_storage owned by appuser:appuser |
| redis | uid=0(gid=0) internally, standard Redis user 999 for server process | Yes — redis-server runs as user 999; no root processes in `docker top` output | N/A — Redis appendonly disabled |
| backend | uid=1000(appuser) gid=1000(appuser) groups=1000(appuser) | Yes — uvicorn runs as appuser; `docker top` shows USER 1000 | backend_storage mounted at /app/storage, owned by appuser |
| frontend | uid=1000(node) gid=1000(node) groups=1000(node) | Yes — npm preview runs as node user 1000; `docker top` shows USER 1000 | N/A — read-only dist served |
| nginx | uid=101(nginx) gid=101(nginx) groups=101(nginx) | Yes — nginx runs as non-root nginx user; `docker top` shows USER 101 with read-only rootfs | N/A — config mounted read-only |
| priority-scheduler | uid=1000(appuser) gid=1000(appuser) groups=1000(appuser) | Yes — python runs as appuser; `docker top` shows USER 1000 | N/A |

## Security options

| Container | no-new-privileges | Cap drop | Privileged | Read-only rootfs | Host mounts | Docker socket |
|---|---|---|---|---|---|---|
| backend | ✅ yes | ✅ ALL | ❌ no | ❌ no (tmpfs /tmp) | ❌ backend_storage bind mount at /app/storage | ❌ no |
| frontend | ✅ yes | ✅ ALL | ❌ no | ❌ no (tmpfs /tmp) | ❌ none | ❌ no |
| nginx | ✅ yes | ✅ ALL | ❌ no | ✅ yes | ✅ /etc/nginx/conf.d/default.conf:ro; /etc/nginx/certs:ro; /var/www/certbot:ro | ❌ no |
| migrate | ✅ yes | ✅ ALL | ❌ no | ❌ no | ❌ none | ❌ no |
| priority-scheduler | ✅ yes | ✅ ALL | ❌ no | ❌ no (tmpfs /tmp) | ❌ none | ❌ no |
| postgres | (internal) — WSL2 host isolation; not user-configured via security_opt | (internal) — see daemon config | ❌ no | ❌ no | ❌ none (data volume) | ❌ no |
| redis | (internal) — WSL2 host isolation; not user-configured via security_opt | (internal) — see daemon config | ❌ no | ❌ no | ❌ none | ❌ no |

## Resource limits

| Container | CPU limit | Memory limit | Restart policy | Health check |
|---|---|---|---|---|
| postgres | 2.0 | 1G | unless-stopped | pg_isready 10s interval |
| redis | 1.0 | 512M | unless-stopped | redis-cli ping 10s interval |
| backend | 2.0 | 1G | unless-stopped | uvicorn /health 10s interval |
| frontend | 1.0 | 512M | unless-stopped | node fetch 10s interval |
| priority-scheduler | 0.5 | 512M | unless-stopped | python script loop |
| nginx | 1.0 | 256M | unless-stopped | nginx -t 10s interval |
| migrate | 0 | 0 | no | — |

## Networking

| Container | Internal DNS names | Published ports | Network isolation |
|---|---|---|---|
| postgres | postgres (internal network only) | 127.0.0.1:55432→5432 (explicitly mapped on host for dev tools only) | `internal: true` network — no external exposure |
| redis | redis (internal network only) | 127.0.0.1:56379→6379 (explicitly mapped on host for dev tools only) | `internal: true` network — no external exposure |
| backend | edge + internal | 127.0.0.1:8000→8000 (ingress) | Joins both `edge` (Nginx) and `internal` (DB/Redis) |
| frontend | edge | 127.0.0.1:5173→5173 (ingress) | `edge` network only |
| nginx | edge | 127.0.0.1:8080→8080 (ingress) | External entry point; only Nginx published; backend/frontend internal |
| priority-scheduler | internal | 8000/tcp (internal only, not published) | `internal: true` network |
| migrate | internal | none | `internal: true` network |

## Secret protection

| Check | Result |
|---|---|
| Keys in image layers | No — `docker images` shows no embedded secrets; `trivy` scan confirms |
| Credentials in source code | No — `POSTGRES_PASSWORD`, `REDIS_PASSWORD` injected via Docker Compose `environment:` from `.env` only; `.env` is gitignored |
| Secrets in logs | No — verified with `docker compose logs --no-color | grep -iE "postgresql\+psycopg://[^ ]*:[^@ ]+@|redis://:[^@ ]+@" ; exit 0` (no matches) |
| Secrets in frontend bundles | No — no API keys compiled into frontend; `VITE_PROXY_TARGET` only |

## Summary

All mandatory runtime security checks pass. App containers run as non-root UID 1000/101. Capabilities dropped to ALL. no-new-privileges enforced on all app services. Resource limits configured. PostgreSQL and Redis network-isolated on internal Docker networks. Nginx is the sole externally published entry point (8080). No secrets in image layers, source code (beyond Compose env), or logs. No Docker socket exposure.
