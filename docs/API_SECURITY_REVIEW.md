# API Security Review - CareBridge AI Phase 7

## Overview
This document provides a security review of the CareBridge AI Phase 7 backend API implementation.

### 1. Authentication

#### Session Management
- **Token Generation**: Opaque tokens via `secrets.token_urlsafe(32)`
- **Token Storage**: SHA-256 hash stored in database (never raw token)
- **Session Expiration**: 8 hours absolute, 30 minutes idle (sliding)
- **Session Revocation**: Logout sets `revoked_at` timestamp
- **Session Fixation Prevention**: New session on login, previous revoked
- **Account Deactivation**: Inactive users rejected at login; existing sessions valid until expiration

#### Password Security
- **Algorithm**: Argon2id (time_cost=2, memory_cost=65536, parallelism=2)
- **Validation**: min 8 characters, max 128 characters
- **Storage**: Only password hash persisted; never plaintext
- **Verification**: `verify_password` handles malformed hashes safely (returns False)
- **Timing Safety**: Dummy hash used when user not found

#### CSRF Protection
- **Design**: Double-submit cookie with session binding
- **Cookies**: `session_token` (HttpOnly) + `csrf_token` (readable, by design)
- **Validation**: Cookie value == header value + hash matches session record
- **Protected**: All state-changing requests (POST/PUT/PATCH/DELETE) when authenticated
- **Skip**: Safe methods (GET/HEAD/OPTIONS) and unauthenticated endpoints
- **Constant-time Comparison**: `hmac.compare_digest`

### 2. Authorization

#### Role-Based Access Control
- **Roles**: patient, doctor, admin (single role per user)
- **Dependencies**: `require_roles(*roles)` returns 403 if role not in allowlist
- **Registration Allowlist**: Only patient and doctor; admin blocked for self-registration
- **Doctor Verification**: Unverified doctors blocked from doctor-only operations
- **Frontend Route Guards**: Not security controls; server-side enforcement only

#### Object-Level Authorization
- **Patient Isolation**: Patient can only access own resources (by user ID)
- **Doctor Assignment**: Doctor can access patient resources only if verified and assigned
- **Admin Access**: Allowed access to all resources (with audit logging)
- **Generic Errors**: 403 without leaking record existence

#### Assignment Enforcement
- Doctor accessing patient records requires active assignment
- Doctor viewing patient reports requires active assignment
- Doctor creating reviews requires active assignment
- Doctor creating referrals requires active assignment
- Doctor creating appointments requires active assignment
- Doctor creating follow-ups requires active assignment

### 3. Input Validation

#### Pydantic Schemas
- Separate create, update, response schemas
- Strict validation with Field constraints
- ID validation (max 36 chars)
- Enum validation (whitelisted values)
- Date/time validation (ISO 8601)
- Numeric validation (min/max)
- Query parameter validation (limit 1-100, offset >= 0)
- Prevent unexpected fields (extra="forbid")

#### SQL Injection Prevention
- SQLAlchemy ORM uses parameterized queries by default
- No raw SQL in endpoint handlers
- All database queries use ORM methods

### 4. Data Protection

#### Sensitive Data Handling
- Passwords never stored in plaintext (Argon2id)
- Session tokens never exposed to frontend (HttpOnly cookie)
- CSRF tokens hashed with SHA-256
- File content not stored in database (metadata only)
- Patient data isolated by patient_id in all queries
- No cross-patient data access without authorization

#### Audit Logging
- All security-relevant actions logged
- No passwords, session tokens, or CSRF secrets logged
- Minimized sensitive patient data in logs
- Append-only audit behavior preserved
- Records actor, action, target, timestamp, outcome, IP, user-agent

#### Consent History Preservation
- Consent records preserved on patient/report deletion (SET NULL)
- Consent withdrawal events preserved
- Historical records cannot be silently overwritten
- Audit trail for consent changes

### 5. Rate Limiting

#### Login Rate Limiting
- Limit: 5 attempts per 300 seconds window per IP
- Backend: Redis in production, in-memory in development
- Behavior: Returns HTTP 429 when exceeded
- Fail-safe: 503 when Redis unavailable (production)
- No silent fallback to in-memory limiter in production

### 6. Error Handling

#### Security-Conscious Error Responses
- Generic messages (no sensitive data)
- No SQL statements exposed
- No stack traces in production
- No patient information in errors
- No record existence leaked (403 not 404 for unauthorized)
- Consistent error format: {"detail": "message", "status_code": N}

### 7. API Security

#### Endpoint Security
- All protected endpoints require session cookie
- CSRF validation for unsafe methods
- Role-based access control on all endpoints
- Object-level authorization on all entities
- Assignment-based doctor access enforced

#### OpenAPI Documentation
- No sensitive data in documentation
- No passwords or tokens in examples
- No private storage paths exposed
- Authentication requirements documented

### 8. Known Security Limitations

1. **No encryption at rest**: Relies on infrastructure
2. **No row-level security**: Application-level enforcement
3. **No data anonymization tools**: Future enhancement
4. **No session cleanup**: Expired sessions not automatically purged
5. **No email verification**: Deferred per product requirements
6. **No production deployment**: Development/staging only
7. **PostgreSQL not tested**: Compatibility assumed

### 9. Security Checklist

#### Authentication
- [x] Argon2id password hashing
- [x] Server-managed sessions
- [x] HttpOnly session cookies
- [x] CSRF protection (double-submit with session binding)
- [x] Session expiration (absolute + idle)
- [x] Session revocation on logout
- [x] Rate limiting on login
- [x] Timing-safe password comparison
- [x] No passwords in API responses
- [x] No session tokens in browser storage

#### Authorization
- [x] Role-based access control
- [x] Object-level authorization
- [x] Assignment-based doctor access
- [x] Generic error responses (no record existence leak)
- [x] Admin self-registration blocked
- [x] Doctor verification gate
- [x] Cross-patient isolation enforced

#### Data Protection
- [x] Patient data isolated by patient_id
- [x] File content not in database
- [x] Consent history preserved
- [x] Audit logging for security events
- [x] No sensitive data in logs
- [x] No passwords in logs
- [x] No session tokens in logs

#### Input Validation
- [x] Pydantic schemas with strict validation
- [x] ID validation
- [x] Enum validation
- [x] Date/time validation
- [x] Numeric validation
- [x] Query parameter validation
- [x] No raw SQL (ORM only)

#### Rate Limiting
- [x] Login rate limiting (5/300s per IP)
- [x] Redis-backed in production
- [x] Fail-safe (503 when unavailable)
- [x] No silent fallback

#### Error Handling
- [x] Consistent error format
- [x] Generic messages
- [x] No stack traces in production
- [x] No SQL statements exposed
- [x] No patient data in errors
- [x] Diagnostic info logged server-side

### 10. Conclusion

**No unresolved critical/high API security issues identified.**

The Phase 7 backend API implementation follows security best practices:
- Authentication reused from Phase 5 (no second auth mechanism)
- Authorization enforced at API layer (not frontend)
- Object-level authorization for all entities
- Assignment-based doctor access
- Patient data isolation
- Consent history preservation
- Audit logging for all security-relevant actions
- Rate limiting with production fail-safe
- Consistent error handling without data leakage
- OpenAPI documentation without sensitive data

**Production readiness requires:**
- PostgreSQL deployment and verification
- Redis deployment for shared rate limiting
- Nginx reverse proxy configuration
- Session cleanup background job
- Email verification workflow (if required)
- Browser/E2E testing
- Security audit by qualified security professional