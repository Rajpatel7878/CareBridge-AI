# GitHub Actions Configuration

## 1. Workflow Files

| File | Purpose |
|---|---|
| `.github/workflows/ci.yml` | Backend, frontend, PostgreSQL, and E2E checks |
| `.github/workflows/docker.yml` | Docker build and container security checks |
| `.github/workflows/security.yml` | Dependency and secret scanning |

## 2. Required Secrets

Configure these in GitHub repository settings (Settings -> Secrets and variables -> Actions). Do not commit them.

| Secret | Used By | Notes |
|---|---|---|
| `GEMINI_API_KEY` | Backend runtime (if enabled) | Backend only; never exposed to frontend |
| `SESSION_SECRET` | Backend | Strong random value |
| `DATABASE_URL` | Staging deployment | Staging PostgreSQL credentials |
| `REDIS_URL` | Staging deployment | Staging Redis URL |
| `GITHUB_TOKEN` | Provided automatically | Used by Gitleaks and dependency review |

## 3. Environment Variables in Workflows

CI uses non-secret values:
- `ENVIRONMENT=testing`
- `DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/carebridge_test`
- `TEST_DATABASE_URL` (same as above for test runs)
- `REDIS_URL=redis://localhost:6379/0`
- `COOKIE_SECURE=false` (testing only)
- `COOKIE_SAMESITE=Lax`

## 4. Recommended Repository Protection

These settings must be applied in the GitHub UI by an authorized maintainer. They are not changed by this phase.

- Protect the `main` branch.
- Require pull requests before merging.
- Require status checks: `backend`, `frontend`, `backend-postgres`, `docker-build`, `compose-validate`, `secret-scan`.
- Prevent force pushes.
- Restrict direct pushes to `main`.
- Require at least one review before merge where team size permits.
- Dismiss stale reviews on new commits.
- Require conversation resolution before merge.
- Require linear history where appropriate.

## 5. Concurrency

Workflows use a concurrency group keyed by workflow and ref. In-progress runs are cancelled on new pushes to reduce resource use.

## 6. Artifact Retention

Artifacts are retained for the default period. Sensitive data is excluded. Coverage reports do not contain patient data or tokens.

## 7. Status

Workflows are configured but not executed in this environment. Execution requires GitHub Actions runners.
