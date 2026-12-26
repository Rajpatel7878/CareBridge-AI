# Deployment Architecture - CareBridge AI

## 1. Purpose

This document defines the deployment architecture across development, testing, staging, and production. No deployment is performed in Phase 3.

## 2. Environments

### Development
- Local frontend (Vite dev server, port 5173).
- Local FastAPI backend (Uvicorn, port 8000).
- Local SQLite database.
- Local environment variables from `.env`.
- Synthetic data only.
- No Nginx (same-origin deferred).

### Testing
- Automated test runners (Vitest, pytest).
- Isolated test database (SQLite or test PostgreSQL).
- Test file storage (temp directory).
- Mock AI integration.
- CI execution.

### Staging
- Production-like Nginx routing.
- PostgreSQL.
- Secure environment configuration.
- Synthetic data.
- Migration verification.
- End-to-end testing.

### Production
- Nginx reverse proxy.
- Frontend static assets.
- FastAPI service.
- PostgreSQL.
- Private persistent document storage.
- Secret management.
- HTTPS.
- Monitoring.
- Backups.

## 3. Deployment Diagram

```mermaid
flowchart TB
    Internet[Internet]
    Nginx[Nginx Container<br/>ports 80/443]
    FE[Frontend Static Files]
    BE[FastAPI Container]
    DB[(PostgreSQL Container)]
    Storage[(Persistent Volume<br/>Documents)]
    Monitor[Monitoring]

    Internet --> Nginx
    Nginx --> FE
    Nginx --> BE
    BE --> DB
    BE --> Storage
    BE --> Monitor
```

## 4. Container Responsibilities

- Nginx: serve frontend, route API, TLS termination.
- Frontend: built static assets served by Nginx (no separate container needed).
- FastAPI: application logic, API, processing.
- PostgreSQL: data persistence.
- (Optional) Worker: background processing (future).

## 5. Internal Service Communication

- Containers on internal Docker network.
- FastAPI connects to PostgreSQL via service name.
- File storage mounted as volume.
- Only Nginx exposed publicly.

## 6. Public Ports

- 80 (HTTP, redirect to HTTPS).
- 443 (HTTPS).
- No direct access to 8000 or 5432.

## 7. Health Checks

- `/health`: process liveness.
- `/ready`: readiness (DB connectivity, storage accessible).
- Container health checks use these endpoints.

## 8. Readiness Checks

- Database connection.
- Storage volume writable.
- Required config present.

## 9. Environment Variables

See `ENVIRONMENT_CONFIGURATION.md` and `.env.example`.

## 10. Database Migration Process

- Run Alembic migrations before starting the app.
- Migrations in CI/staging before production.
- Backup before migration.
- Rollback plan documented.

## 11. Persistent Volumes

- PostgreSQL data volume.
- Document storage volume.
- Backup volume (external).

## 12. Logging

- Containers log to stdout/stderr.
- Centralized collection in production (future).
- Correlation IDs for tracing.

## 13. Backup and Recovery

- Scheduled PostgreSQL dumps.
- Document storage snapshots.
- Tested restore procedures.
- Recovery time objectives defined later.

## 14. Implementation Boundary

Phase 3 defines architecture only. Deployment occurs in Phase 19.
