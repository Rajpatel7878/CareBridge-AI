# Authentication Environment Configuration - CareBridge AI

## Required Settings

| Variable | Default | Required in Prod | Description |
|---|---|---|---|
| `DATABASE_URL` | `sqlite:///./carebridge.db` | Yes | SQLAlchemy connection string. PostgreSQL recommended for production. |
| `DATABASE_ECHO` | `false` | No | Log SQL statements. |
| `APP_NAME` | `CareBridge AI` | No | Application name. |
| `APP_VERSION` | `0.1.0` | No | Version string. |
| `ENVIRONMENT` | `development` | Yes | `development`, `testing`, `staging`, `production`. |
| `DEBUG` | `false` | No | Enable debug mode. |
| `LOG_LEVEL` | `INFO` | No | Logging level. |
| `SESSION_IDLE_TIMEOUT_MINUTES` | `30` | Yes | Idle session expiration. |
| `SESSION_ABSOLUTE_TIMEOUT_HOURS` | `8` | Yes | Absolute session expiration. |
| `COOKIE_SECURE` | env-based | Yes | `true` in production (HTTPS). |
| `COOKIE_SAMESITE` | `Lax` | Yes | `Lax`, `Strict`, or `None`. |
| `COOKIE_DOMAIN` | (none) | No | Leave unset for host-only cookies. |
| `SESSION_COOKIE_NAME` | `session_token` | No | Session cookie name. |
| `CSRF_COOKIE_NAME` | `csrf_token` | No | CSRF cookie name. |
| `CSRF_HEADER_NAME` | `X-CSRF-Token` | No | CSRF request header name. |
| `AUTH_RATE_LIMIT_ATTEMPTS` | `5` | Yes | Max login attempts per window. |
| `AUTH_RATE_LIMIT_WINDOW_SECONDS` | `300` | Yes | Rate limit window in seconds. |
| `ADMIN_BOOTSTRAP_EMAIL` | (none) | No | Optional initial admin email. |
| `ADMIN_BOOTSTRAP_PASSWORD` | (none) | No | Optional initial admin password. Set both or neither. |

## Frontend (Vite) Variables

| Variable | Default | Description |
|---|---|---|
| `VITE_API_BASE_URL` | (empty) | API base URL. Empty for same-origin. |

**Never use a public frontend variable for a backend secret.** Vite variables are baked into the frontend bundle and visible to all users.

## Secret Management Rules

- Never hardcode production secrets
- Never commit real credentials (use `.env`, which is gitignored)
- Never expose backend secrets to Vite variables
- Fail safely when required production secrets are missing
- Use separate secrets across environments
- If a real secret has previously been exposed, revoke and replace before use
- Never reuse exposed credentials

## .env.example

All required variables are documented in `.env.example` with placeholder values.

## Fail-Safe Behavior

- Missing `DATABASE_URL` in production: application fails to start (no default PostgreSQL URL)
- Missing `SESSION_SECRET` (if used): application fails to start
- Weak secrets (e.g., `SESSION_SECRET=secret`): application warns but does not block (validation recommended for production)
- `ADMIN_BOOTSTRAP_PASSWORD` with weak value: application warns

## Development Setup

```bash
# Copy example
copy .env.example .env

# Edit with local values
# DATABASE_URL=sqlite:///./carebridge.db
# COOKIE_SECURE=false
# ENVIRONMENT=development
```

## Production Setup

```bash
# Use strong random secrets
# SESSION_SECRET=$(openssl rand -hex 32)
# DATABASE_URL=postgresql://user:password@localhost:5432/carebridge
# ENVIRONMENT=production
# COOKIE_SECURE=true
# DEBUG=false
```