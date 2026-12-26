# System Architecture - CareBridge AI

## 1. Purpose

This document describes the high-level system architecture of CareBridge AI, including component communication, request flow, and responsibilities. It preserves the Nginx + FastAPI same-origin architecture.

## 2. Architecture Diagram

```mermaid
flowchart LR
    Browser[User Browser]
    Nginx[Nginx Reverse Proxy]
    FE[React Frontend<br/>Static Assets]
    BE[FastAPI Backend]
    DB[(PostgreSQL)]
    FS[(Private File Storage)]
    AI[Gemini API]
    OCR[OCR / PDF Processing]

    Browser -->|HTTPS| Nginx
    Nginx -->|static assets| FE
    Nginx -->|/api/*| BE
    BE --> DB
    BE --> FS
    BE --> AI
    BE --> OCR
    OCR --> FS
```

## 3. Component Responsibilities

### User Browser
- Renders the React application.
- Stores authentication session cookie (HttpOnly) and readable CSRF cookie.
- Sends API requests with credentials and CSRF header.
- Handles client-side routing and localization.

### Nginx Reverse Proxy
- Serves frontend static assets.
- Routes `/api/*` requests to FastAPI.
- Terminates TLS in production.
- Provides a single public origin for frontend and API.
- Sets security headers.

### React Frontend
- Renders role-specific dashboards and public pages.
- Manages client state, forms, and validation.
- Calls backend APIs through the same origin.
- Reads the CSRF cookie and sends it as a header.
- Displays loading, error, and empty states.

### FastAPI Backend
- Exposes REST API under `/api/v1`.
- Validates input with Pydantic schemas.
- Enforces authentication and authorization.
- Manages business logic via services.
- Accesses the database via repositories.
- Handles file upload, storage, and processing.
- Integrates with OCR and AI services.
- Generates audit events.

### PostgreSQL
- Persists users, profiles, reports, consent, reviews, referrals, appointments, follow-ups, notifications, priorities, and audit events.
- Enforces constraints and referential integrity.

### Private File Storage
- Stores uploaded medical documents outside public web roots.
- Access controlled by backend authorization.
- Supports retention and deletion policies.

### AI Service (Gemini)
- External service called only from the backend.
- Receives minimized, consented text.
- Returns structured explanations.

### OCR / PDF Processing
- Extracts text from PDFs and images.
- Runs as part of backend processing (in-process or queued).
- Records status and failures.

## 4. Request Flows

### 4.1 User Request Flow
1. User enters the public URL.
2. Nginx serves the frontend HTML and assets.
3. The React app loads and renders.
4. The app calls `/api/v1/...` on the same origin.
5. Nginx forwards the request to FastAPI.
6. FastAPI processes the request and returns JSON.
7. Nginx returns the response to the browser.

### 4.2 Authentication Flow
1. User submits credentials to `/api/v1/auth/login`.
2. FastAPI validates credentials and creates a session.
3. FastAPI sets an HttpOnly session cookie and a readable CSRF cookie.
4. Subsequent requests include both cookies and the CSRF header.
5. FastAPI validates the session and CSRF token.

### 4.3 Authorization Flow
1. FastAPI extracts the user identity from the session.
2. Route dependencies check the required role.
3. Service layer checks object-level ownership and assignment.
4. Access is granted or denied with a standard error response.

### 4.4 Database Access
1. API layer calls service methods.
2. Services call repository methods.
3. Repositories use SQLAlchemy sessions.
4. Transactions are committed or rolled back per request.
5. Errors are translated to standard API errors.

### 4.5 File Upload and Retrieval
1. Client uploads a file via multipart request.
2. FastAPI validates authentication, authorization, consent (where required), file type, size, and signature.
3. File is stored in private storage with a generated name.
4. A report record is created in the database.
5. Retrieval requires authorization and is streamed through FastAPI.

### 4.6 OCR Processing
1. After upload and consent, processing is triggered.
2. The file is read from private storage.
3. For readable PDFs, text is extracted directly.
4. For scanned PDFs/images, pages are converted to images and OCR is run.
5. Extraction status and result are stored.
6. Failures are recorded and surfaced.

### 4.7 AI Processing
1. Consent is verified before any AI call.
2. Extracted text is minimized and sent to the backend AI service.
3. The backend calls Gemini with a structured prompt.
4. The response is validated against a Pydantic schema.
5. The validated explanation is stored as an AI analysis record, labelled as explanation.
6. Failures result in an "AI unavailable" status without fabricated findings.

### 4.8 Audit Event Generation
1. Sensitive operations trigger audit event creation.
2. Audit events are written in the same transaction where possible.
3. Events include actor, action, target, timestamp, outcome, and correlation ID.
4. Audit records are append-only.

### 4.9 Error Handling
1. FastAPI exception handlers convert errors to a standard JSON shape.
2. Validation errors return 422 with field details.
3. Auth errors return 401; permission errors return 403.
4. Not found returns 404; conflicts return 409.
5. Unexpected errors return 500 without leaking internals.
6. Errors are logged with correlation IDs.

### 4.10 Logging
- Structured logs to stdout.
- Correlation ID per request.
- No secrets or patient identifiers in logs.
- Log levels configurable by environment.

### 4.11 Deployment Communication
- Containers communicate over an internal Docker network.
- Only Nginx exposes public ports (80/443).
- FastAPI, PostgreSQL, and storage are internal.
- Health and readiness endpoints support orchestration checks.

## 5. Same-Origin Requirement

The browser accesses the frontend and API through the same public origin. Nginx routes API requests to FastAPI. This preserves cookie-based CSRF protection and avoids cross-domain cookie issues. Separate frontend and backend domains are not the default.

## 6. Data Flow Summary

Browser -> Nginx -> FastAPI -> (PostgreSQL, File Storage, OCR, Gemini)

All sensitive data stays behind FastAPI authorization. The frontend never receives secrets or direct storage access.
