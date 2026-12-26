# Nginx Authentication Validation - CareBridge AI

## Overview

This document describes the Nginx authentication validation for CareBridge AI. The same-origin Nginx + FastAPI architecture is preserved and documented.

## Status

**BLOCKED** — Nginx is not available in the current development environment. Configuration is documented but not runtime-verified.

## Architecture

```
Browser → Nginx (port 80/443) → FastAPI (port 8000)
         └── Frontend (static files from /dist)
         └── /api/* → FastAPI backend
```

## Configuration Checks

### Frontend Routing

Nginx serves the built frontend from `frontend/dist`. All non-API paths serve `index.html` for client-side routing (SPA support).

### Backend API Proxying

Nginx proxies `/api/*` requests to the FastAPI backend on port 8000. This ensures same-origin behavior for cookies.

### Same-Origin Behavior

- Frontend and backend share the same origin (domain/port)
- Cookies are automatically included in API requests (no CORS needed)
- CSRF cookie-to-header flow works without cross-origin complications

### Cookie Forwarding

- Session cookie (`session_token`): HttpOnly, forwarded by browser automatically
- CSRF cookie (`csrf_token`): Readable by JavaScript, forwarded automatically
- Nginx does not modify or strip cookies

### CSRF Compatibility

- Frontend reads `csrf_token` cookie via `document.cookie`
- Frontend sends `X-CSRF-Token` header on unsafe requests (POST/PUT/PATCH/DELETE)
- Backend validates cookie value == header value (double-submit)
- Backend validates hash matches session record (session binding)

### Correct Handling of API Errors

- Nginx passes through HTTP status codes (401, 403, 429, etc.)
- Frontend apiClient handles non-2xx responses appropriately
- Error messages propagated from backend to frontend

### No Accidental Exposure of Backend Secrets

- Nginx does not expose backend environment variables
- `.env` files excluded from git via `.gitignore`
- `.env.example` contains placeholders only
- Backend secrets (database URL, session secret) are server-side only

## Configuration Validation (When Nginx Is Available)

### Test Commands

```bash
# Validate Nginx configuration
nginx -t

# Start Nginx
nginx

# Test authentication flow through Nginx
curl -X POST http://localhost/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"test@test.com","password":"password123","role":"patient"}' \
  -c cookies.txt

# Test session restoration
curl http://localhost/api/v1/auth/me -b cookies.txt

# Test logout
curl -X POST http://localhost/api/v1/auth/logout \
  -b cookies.txt \
  -H "X-CSRF-Token: $(grep csrf_token cookies.txt | awk '{print $7}')"
```

## Exact Blocker

Nginx binary is not installed in the current development environment. Cannot validate Nginx configuration or runtime behavior without infrastructure. Architecture is documented and code is designed for same-origin Nginx + FastAPI deployment.