# Backend Architecture - CareBridge AI

## 1. Purpose

This document defines the modular FastAPI backend architecture for CareBridge AI. It adapts the proposed structure to the existing project.

## 2. Directory Structure

```
backend/
  app/
    main.py
    api/
      router.py
      v1/
        auth.py
        patients.py
        doctors.py
        admins.py
        reports.py
        consent.py
        processing.py
        reviews.py
        referrals.py
        appointments.py
        followups.py
        notifications.py
        priorities.py
        analytics.py
        audit.py
        health.py
    core/
      config.py
      database.py
      security.py
      logging.py
    models/            # SQLAlchemy models
    schemas/           # Pydantic schemas
    services/          # Business logic
    repositories/      # Data access
    middleware/        # Request middleware
    security/          # Auth, CSRF, password hashing
    integrations/
      ai/
      ocr/
      storage/
    utils/
  tests/
  alembic/
```

The existing `api/`, `core/`, `models/`, `schemas/`, `services/`, `utils/` folders are retained and extended. New folders (`repositories/`, `middleware/`, `security/`, `integrations/`) are added as features require them.

## 3. Component Responsibilities

### API Routers
- Define HTTP endpoints and route handlers.
- Declare request/response schemas.
- Apply dependency injection for auth, DB session, and services.
- Keep handlers thin; delegate to services.

### Pydantic Schemas
- Validate incoming requests.
- Serialize outgoing responses.
- Define structured AI response schemas.
- Separate create/update/read schemas.

### SQLAlchemy Models
- Map database tables.
- Define relationships and constraints.
- Never contain business logic.

### Business Services
- Implement use cases and workflows.
- Enforce business rules and state transitions.
- Coordinate repositories and integrations.
- Raise domain exceptions.

### Database Repositories
- Encapsulate queries and persistence.
- Accept and return model instances or DTOs.
- Keep query logic out of services where possible.

### Authentication
- Verify credentials.
- Create and invalidate sessions.
- Hash passwords with a strong algorithm.

### Authorization
- Enforce role-based access.
- Enforce object-level ownership and assignment.
- Provide reusable dependencies.

### Middleware
- Correlation ID injection.
- Request logging.
- CSRF validation.
- Security headers.

### File Processing
- Validate and store uploads.
- Trigger extraction and OCR.
- Manage processing status.

### OCR
- Extract text from PDFs and images.
- Report status and errors.

### AI Integration
- Build prompts with minimized data.
- Call Gemini and validate responses.
- Handle failures safely.

### Audit Logging
- Record sensitive operations.
- Provide query interfaces for permitted roles.

### Exception Handling
- Map domain exceptions to HTTP errors.
- Return standard error shape.
- Avoid leaking internals.

## 4. Dependency Injection Strategy

- Use FastAPI `Depends` for DB sessions, current user, and services.
- Provide a request-scoped DB session.
- Provide service instances via factory functions.
- Keep dependencies composable and testable.

## 5. Transaction Management

- One DB session per request.
- Services call repositories within the session.
- Commit at the end of a successful request.
- Roll back on exception.
- Audit writes occur in the same transaction where possible.

## 6. Validation Responsibilities

- Pydantic validates request shape and types.
- Services validate business rules and state transitions.
- Database constraints enforce integrity.
- Never trust client input.

## 7. Error Response Format

All errors use a consistent shape:

```json
{
  "error": {
    "code": "string",
    "message": "string",
    "details": {}
  },
  "correlation_id": "string"
}
```

Status codes: 400 (bad request), 401 (unauthenticated), 403 (forbidden), 404 (not found), 409 (conflict), 422 (validation), 500 (server error).

## 8. Pagination and Filtering

- List endpoints accept `limit`, `offset` (or cursor) and filter query params.
- Responses include `items`, `total`, `limit`, `offset`.
- Default limit 20, max 100.
- Sort params validated against an allowlist.

## 9. Logging Strategy

- Structured logs to stdout.
- Correlation ID per request via middleware.
- Log levels by environment.
- No secrets, tokens, or patient identifiers in logs.
- Errors logged with stack traces in non-production.

## 10. Background Processing Requirements

- Document processing may be synchronous initially for simplicity.
- If processing exceeds request timeouts, move to a background queue (Arq or Celery) in a later phase.
- Status polling by the client until processing completes.
- Retries for transient failures with exponential backoff.

## 11. Sensitive Data Handling

- Patient data is treated as sensitive by default.
- Logs exclude patient identifiers.
- Error messages exclude internal details in production.
- Secrets come from environment variables only.
- Database credentials are never logged.

## 12. Implementation Boundary

Phase 3 does not implement all business APIs. This document is a design reference for Phases 4-20.
