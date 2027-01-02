# CI/CD Architecture

## 1. Overview

CareBridge AI uses GitHub Actions for continuous integration. The pipeline is defined in three workflow files under `.github/workflows/`:

- `ci.yml`: main build, test, lint, and integration pipeline.
- `docker.yml`: Docker image build and container security checks.
- `security.yml`: dependency vulnerability scanning and secret scanning.

No production deployment is automated. Staging deployment is designed but requires manual approval and is not yet executed.

## 2. Triggers

All workflows trigger on:
- Push to `main`.
- Pull requests targeting `main`.
- Manual `workflow_dispatch`.
- Security workflow also runs on a weekly schedule.

## 3. Permissions

Workflows use least-privilege permissions. The default is `contents: read`. Elevated permissions (`security-events: write`, `pull-requests: write`) are granted only where required.

## 4. Backend Pipeline

Steps:
1. Checkout repository.
2. Set up Python 3.11.
3. Install dependencies from `backend/requirements.txt`.
4. Run Ruff lint (`ruff check .`).
5. Run Ruff format check (`ruff format --check .`).
6. Run pytest with coverage (`--cov=app`).
7. Upload coverage and test artifacts.

## 5. Frontend Pipeline

Steps:
1. Checkout repository.
2. Set up Node.js 22.
3. Install dependencies with `npm ci`.
4. Run ESLint (`npm run lint`).
5. Run TypeScript check (`npx tsc --noEmit`).
6. Run Prettier check (`npm run format`).
7. Run Vitest with coverage.
8. Run production build (`npm run build`).
9. Upload coverage artifacts.

## 6. Integration Pipeline

The `backend-postgres` job:
- Starts PostgreSQL 17 and Redis 7 service containers.
- Installs backend dependencies.
- Runs Alembic migrations (`alembic upgrade head`).
- Runs the full pytest suite with `TEST_DATABASE_URL`.

The `e2e` job:
- Starts PostgreSQL and Redis.
- Installs backend and frontend dependencies.
- Runs migrations and builds the frontend.
- Installs Playwright browsers.
- Starts backend and frontend preview servers.
- Runs Playwright tests.
- Collects reports on failure.

## 7. Docker Pipeline

The `docker.yml` workflow:
- Builds backend and frontend images without pushing.
- Validates Docker Compose configuration.
- Lints Dockerfiles with Hadolint.
- Runs Trivy image scans for CRITICAL and HIGH severity.
- Verifies non-root container users.
- Scans build context for secrets with Gitleaks.

## 8. Security and Supply Chain

The `security.yml` workflow:
- Audits Python dependencies with `pip-audit`.
- Audits Node dependencies with `npm audit`.
- Runs dependency review on pull requests.
- Scans for secrets with Gitleaks.
- Builds and scans container images with Trivy.

Severity thresholds:
- Python/Node: high and above.
- Trivy: CRITICAL and HIGH, ignoring unfixed.
- Dependency review: high and above.

## 9. Artifact Handling

Artifacts include:
- Backend coverage XML.
- Backend test cache.
- Frontend coverage directory.
- Playwright reports and test results.
- Docker image tarballs (CI only, not published).

Artifacts do not contain secrets, patient data, or authentication tokens.

## 10. Configured vs Verified

- Configured: all workflow files and Dockerfile changes.
- Verified locally: Ruff, Prettier, TypeScript, frontend build, backend import.
- Not verified: GitHub Actions execution, Docker builds, Trivy scans, Playwright E2E (no Docker runtime or GitHub runner in this environment).
