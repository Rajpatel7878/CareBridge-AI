# Authentication and Security Architecture - CareBridge AI

## 1. Purpose

This document defines authentication, authorization, and CSRF architecture for CareBridge AI. It preserves the same-origin Nginx design and the readable CSRF cookie behavior.

## 2. Registration

- Registration creates a user with a role.
- Patient self-registration may be allowed; doctor/admin accounts created by admins (final policy TBD).
- Validate email uniqueness, password strength, and required fields.
- Send a welcome notification after creation.
- Record an audit event.

## 3. Login

- Accept email and password over HTTPS.
- Verify password against stored hash.
- Create a session on success.
- Set session cookie (HttpOnly) and CSRF cookie (readable).
- Return user profile (without sensitive fields).
- Record authentication event.

## 4. Logout

- Invalidate the session server-side.
- Clear session and CSRF cookies.
- Record authentication event.

## 5. Password Hashing

- Use a strong, slow algorithm (Argon2id preferred; bcrypt acceptable).
- Never store plaintext passwords.
- Enforce minimum password length and complexity policy.
- Support password reset via secure token (later phase).

## 6. Session or Token Strategy

- Server-side sessions stored in the database or a cache.
- Session ID in an HttpOnly cookie.
- Session expiration: idle timeout (e.g., 30 minutes) and absolute timeout (e.g., 8 hours).
- Sliding expiration on activity.
- Concurrent session policy TBD.

## 7. Secure Cookie Settings (Production)

- Session cookie: HttpOnly, Secure, SameSite=Lax, Path=/, HttpOnly true.
- CSRF cookie: HttpOnly false (must be readable by JS), Secure, SameSite=Lax, Path=/.
- Domain: not set (host-only) unless subdomain sharing needed.
- Expiration aligned with session.

## 8. CSRF Token Creation and Validation

- On login, generate a random CSRF token.
- Store it server-side bound to the session and set it in a readable cookie.
- Frontend reads the cookie and sends it as `X-CSRF-Token` header on state-changing requests.
- Backend compares header value to stored token using constant-time comparison.
- Reject requests with missing or mismatched token with 403.

### CSRF Cookie Is Not HttpOnly

The CSRF cookie must remain readable by JavaScript because the double-submit/cookie-to-header design requires the frontend to read it. This is an intentional trade-off documented here. Mitigations: short session lifetime, SameSite=Lax, HTTPS, and no sensitive data in the cookie.

## 9. Nginx Routing

- Nginx serves frontend and routes `/api/*` to FastAPI on the same origin.
- Cookies are scoped to the public origin.
- No cross-domain cookie issues because frontend and API share the origin.

## 10. How Frontend Reads and Sends the Token

1. After login, the browser stores the CSRF cookie.
2. The API client reads the cookie value via `document.cookie`.
3. For POST/PUT/PATCH/DELETE, the client adds `X-CSRF-Token: <value>` header.
4. Credentials are included via `credentials: 'include'`.

## 11. How FastAPI Validates It

1. Middleware or dependency extracts the CSRF cookie and the `X-CSRF-Token` header.
2. Compare using `hmac.compare_digest`.
3. On mismatch or missing, return 403 with standard error shape.
4. Skip CSRF check for safe methods (GET, HEAD, OPTIONS) and for unauthenticated endpoints.

## 12. Role-Based Authorization

- Roles: patient, doctor, admin.
- Endpoint dependencies require specific roles.
- A user has exactly one role (no multi-role in v1).
- Role changes are admin-only and audited.

## 13. Object-Level Permissions

- Patient: own profile and records only.
- Doctor: assigned patients only; verified doctors only.
- Admin: user management and assignments; not automatic access to full medical content.
- Checks performed in service layer, not just route.

## 14. Patient Data Isolation

- All patient-owned queries filter by patient_id.
- Doctor queries join through assignments.
- No endpoint returns another patient's data.
- Tests verify isolation.

## 15. Doctor Assignment Restrictions

- Only verified doctors can be assigned.
- Assignment changes are admin-only.
- Assignment history preserved.
- Access updates immediately on reassignment.

## 16. Administrator Permissions

- Manage users within policy.
- Verify doctors with evidence.
- Manage assignments.
- View permitted aggregate analytics and audit events.
- No automatic access to full medical report contents.
- Cannot modify audit history.

## 17. Session Expiration and Renewal

- Idle and absolute timeouts.
- Sliding renewal on activity.
- Force logout on password change or role change.

## 18. Implementation Boundary

Phase 3 designs only. Authentication implementation occurs in Phase 4.
