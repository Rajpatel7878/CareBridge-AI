# Environment Configuration - CareBridge AI

## 1. Purpose

This document defines the configuration strategy for CareBridge AI across environments.

## 2. Configuration Principles

- Configuration via environment variables.
- `.env` for local development only; never committed.
- `.env.example` contains placeholders only.
- Validate required production settings at startup.
- Fail safely when required production config is missing.

## 3. Required Environment Variables

### Application
- `APP_NAME` (default: CareBridge AI)
- `APP_VERSION` (default: 0.1.0)
- `ENVIRONMENT` (development | testing | staging | production)
- `DEBUG` (true/false)
- `LOG_LEVEL` (DEBUG/INFO/WARNING/ERROR)

### Database
- `DATABASE_URL` (e.g., postgresql+asyncpg://user:pass@host:5432/db)
- `DATABASE_ECHO` (true/false, dev only)

### Authentication
- `JWT_SECRET` or `SESSION_SECRET` (strong random string)
- `SESSION_IDLE_TIMEOUT_MINUTES`
- `SESSION_ABSOLUTE_TIMEOUT_HOURS`

### Cookie
- `COOKIE_SECURE` (true in prod)
- `COOKIE_SAMESITE` (Lax/Strict/None)
- `COOKIE_DOMAIN` (optional)

### CSRF
- `CSRF_COOKIE_NAME` (default: csrf_token)
- `CSRF_HEADER_NAME` (default: X-CSRF-Token)

### AI (Gemini)
- `GEMINI_API_KEY` (secret)
- `GEMINI_MODEL` (default model name)
- `AI_TIMEOUT_SECONDS`
- `AI_SIMULATED_MODE` (true only in dev)

### File Storage
- `STORAGE_PATH` (local path or volume)
- `MAX_UPLOAD_SIZE_MB`
- `ALLOWED_MIME_TYPES`

### OCR
- `TESSERACT_CMD` (path to tesseract binary)
- `OCR_LANGUAGE` (eng, hin, etc.)

### CORS (if needed)
- `CORS_ORIGINS` (comma-separated; empty in same-origin prod)

### Frontend (Vite)
- `VITE_API_BASE_URL`

## 4. Development vs Testing vs Staging vs Production

| Setting | Development | Testing | Staging | Production |
|---|---|---|---|---|
| Database | SQLite | SQLite/in-memory | PostgreSQL | PostgreSQL |
| DEBUG | true | true | false | false |
| LOG_LEVEL | DEBUG | INFO | INFO | WARNING/INFO |
| COOKIE_SECURE | false | false | true | true |
| AI_SIMULATED_MODE | true | true | false | false |
| Storage | local temp | temp | volume | volume |
| CORS | permissive | permissive | restricted | same-origin (none) |

## 5. Validation

- At startup, validate required settings for the environment.
- In production, fail if `SESSION_SECRET`, `DATABASE_URL`, or (if AI enabled) `GEMINI_API_KEY` missing.
- Log configuration summary without secrets.

## 6. .env.example

See repository `.env.example`. It contains placeholders only and is updated to reflect planned variables (commented where not yet used).

## 7. Implementation Boundary

Phase 3 defines configuration design. Full validation implementation occurs in later phases.
