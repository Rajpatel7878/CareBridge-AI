# Deployment and Rollback

## 1. Scope

This document covers controlled staging deployment only. Production deployment is not automated and is out of scope.

## 2. Deployment Preconditions

1. CI workflow (`ci.yml`) passes on the target commit.
2. Docker workflow (`docker.yml`) passes (images build, scans pass, non-root verified).
3. Security workflow (`security.yml`) passes.
4. Images are tagged with the commit SHA.
5. A maintainer approves the staging deployment.

## 3. Image Tagging

Images are tagged with the full commit SHA:
- `carebridge-backend:<sha>`
- `carebridge-frontend:<sha>`

This provides traceability between a deployment and its source commit.

## 4. Staging Deployment Steps

1. Pull the tagged images.
2. Run database migrations: `alembic upgrade head` (never destructive; only additive changes).
3. Start PostgreSQL and Redis.
4. Start backend container; wait for `/health` to return 200.
5. Start frontend container; wait for root path to return 200.
6. Start Nginx; verify `nginx -t`.
7. Run smoke tests (homepage loads, health endpoint reachable).
8. Record deployment version, timestamp, and operator in the deployment history.

## 5. Migration Safety

- Migrations are additive only (create tables, add columns, add indexes).
- No `DROP TABLE`, `DROP COLUMN`, or data-destructive operations.
- Backup the database before any migration that touches existing tables.
- Test migrations on a copy of staging data first.
- If a migration fails, stop the deployment and do not start the application.

## 6. Health Checks

After deployment, verify:
- Backend `/health` returns 200.
- Frontend root returns 200.
- Nginx proxy routes `/api/` to backend.
- PostgreSQL accepts connections.
- Redis responds to `PING`.

## 7. Smoke Tests

- Homepage loads with the correct title.
- Health endpoint returns 200.
- Login page renders.
- No console errors on initial load.

## 8. Rollback Procedure

Rollback is manual and documented. It is not automated.

1. Identify the previous known-good image tags.
2. Stop the current backend and frontend containers.
3. Start containers using the previous image tags.
4. If the failed deployment included a migration, restore the database from the pre-migration backup. Do not attempt to reverse migrations automatically.
5. Re-run health checks and smoke tests.
6. Record the rollback in the deployment history.

## 9. Rollback Limitations

- Rollback of database schema changes is not automatic.
- Data written after a migration may not be compatible with the previous schema.
- Backups must exist before risky migrations.
- Rollback has not been tested in this phase; it is documented only.

## 10. Status

Deployment procedure is documented. No staging deployment has been executed or verified in this phase.
