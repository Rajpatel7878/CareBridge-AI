# Initial Architecture - CareBridge AI

## Architecture Overview

```
Users
  |
  | HTTP (browser)
  v
React + Vite Frontend (dev: port 5173)
  |
  | (future) Nginx Reverse Proxy (same origin)
  v
FastAPI Backend (dev: port 8000)
  |
  v
PostgreSQL Database (future)
```

Future supporting components:

- Document processing (PDF text extraction, OCR)
- Consent management
- Gemini AI integration
- Operational prioritization (explainable)
- Audit logging
- Monitoring
- Backup and recovery

## Component Responsibilities

- **React + Vite Frontend**: Renders the user interface, manages client-side routing, and calls backend APIs.
- **Nginx Reverse Proxy (future)**: Serves frontend static files, forwards API requests to FastAPI, provides a single application origin.
- **FastAPI Backend**: Exposes REST API endpoints, handles configuration, logging, and (in later phases) authentication, business logic, and data access.
- **PostgreSQL Database (future)**: Persists application data (users, patients, documents, consents, audit logs).

## Communication Flow

1. User interacts with the React frontend in the browser.
2. Frontend makes HTTP requests to the backend API.
3. In development, the frontend (port 5173) and backend (port 8000) run on separate ports.
4. In production (future), Nginx will serve both the frontend and API under a single origin, forwarding `/api/*` requests to FastAPI.

## Security Considerations

- Secrets are managed via environment variables; `.env` is gitignored.
- `.env.example` contains placeholders only.
- No credentials or API keys are hardcoded in source.
- No real patient data is included.
- CORS and CSRF considerations will be addressed when authentication is added (later phases).
- Structured logging avoids printing secrets.

## Future Expansion Points

- Authentication and authorization (JWT/OAuth).
- Database models and migrations (SQLAlchemy + Alembic).
- Document upload and processing pipeline.
- OCR and PDF text extraction.
- Gemini AI integration for report understanding.
- Consent management workflows.
- Operational prioritization engine.
- Audit logging.
- Monitoring and observability.
- Backup and recovery procedures.

## Reasons for Retaining Same-Origin Routing

The earlier project used a readable CSRF cookie. Splitting the frontend and API across different domains can break expected cookie behavior unless deliberately redesigned and validated. Therefore, Nginx will serve both the frontend static files and the API under a single origin in production. This preserves cookie-based CSRF protection and simplifies CORS handling. Separate frontend/backend domains are not the default architecture.

In Phase 1, Nginx and production Docker deployment are not implemented; only the development servers run on separate ports. The same-origin design will be introduced when deployment is configured in a later phase.