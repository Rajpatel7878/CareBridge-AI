# CSRF Implementation - CareBridge AI

## Same-Origin Architecture (Preserved)

```
Browser
  |
  v
Nginx (same origin)
  |
  +---- /api/* ----> FastAPI
  |
  +---- static ----> Frontend assets
```

Both frontend and API share the same origin. Cookies are scoped to the public origin. No cross-origin cookie issues.

## CSRF Design: Cookie-to-Header (Double-Submit)

1. **Backend issues**: On login, generate a cryptographically random CSRF token (32 bytes). Set it in a readable cookie (`csrf_token`, HttpOnly=false) and store its hash bound to the session record.
2. **Frontend reads**: The API client reads `csrf_token` from `document.cookie` (only cookie accessible to JS).
3. **Frontend sends**: For POST/PUT/PATCH/DELETE, adds `X-CSRF-Token: <value>` header.
4. **Backend validates**: Extracts cookie value and header value; constant-time compares; verifies hash matches stored session hash.
5. **Rejection**: Missing or mismatched token returns 403 with standard error shape.

## Cookie Settings

| Cookie | Name | HttpOnly | Secure | SameSite | Path |
|---|---|---|---|---|---|
| Session | `session_token` | true | env-based | Lax | / |
| CSRF | `csrf_token` | **false** (intentional) | env-based | Lax | / |

### Why CSRF Cookie Is Not HttpOnly

The double-submit design requires JavaScript to read the CSRF cookie value and echo it in the request header. This is an intentional trade-off documented here. Mitigations: short session lifetime, SameSite=Lax, HTTPS in production, no sensitive data in the cookie.

## Validation Rules

- Skip CSRF check for safe methods (GET, HEAD, OPTIONS)
- Skip CSRF check for unauthenticated endpoints (login, register)
- For authenticated state-changing requests: require both cookie and header; compare with `hmac.compare_digest`; verify against session-bound hash
- Reject with 403 if any check fails

## FastAPI Validation Implementation

```python
# app/api/deps.py
def verify_csrf(request: Request, session: SessionRecord):
    cookie_token = request.cookies.get(settings.csrf_cookie_name)
    header_token = request.headers.get(settings.csrf_header_name)
    if not cookie_token or not header_token:
        raise HTTPException(403, "CSRF token missing")
    if not constant_time_compare(cookie_token, header_token):
        raise HTTPException(403, "CSRF token mismatch")
    if session.csrf_token_hash is None or hash_token(cookie_token) != session.csrf_token_hash:
        raise HTTPException(403, "CSRF token invalid")
```

## Frontend Integration

```typescript
// frontend/src/services/apiClient.ts
function getCsrfToken(): string | null {
  const match = document.cookie.match(/(?:^|; )csrf_token=([^;]*)/)
  return match ? decodeURIComponent(match[1]) : null
}

// For non-safe methods, add header:
if (method !== 'GET' && method !== 'HEAD' && method !== 'OPTIONS') {
  const csrf = getCsrfToken()
  if (csrf) headers['X-CSRF-Token'] = csrf
}
```

## Test Coverage

- Valid CSRF request (cookie == header == session-bound) → 200/204
- Missing CSRF token (no cookie or no header) → 403
- Invalid CSRF token (random value) → 403
- Mismatched cookie/header → 403
- Unsafe request without token → 403
- Safe request (GET) without token → allowed (200)