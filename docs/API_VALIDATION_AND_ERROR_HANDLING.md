# API Validation and Error Handling - CareBridge AI Phase 7

## Overview
This document defines the validation and error handling conventions for all CareBridge AI API endpoints.

### 1. Request Validation

#### Pydantic Schemas
- Separate create, update, and response schemas
- Use strict validation where appropriate
- Validate IDs and enum values
- Validate dates and timestamps
- Prevent unexpected fields from changing protected data
- Avoid exposing internal database fields
- Never expose password hashes
- Never expose session tokens
- Never expose private storage paths
- Minimize sensitive patient data in responses

#### Validation Rules

##### ID Validation
- String length: max 36 characters (UUID format)
- Format: Expected to be valid UUID string
- Database lookup: Entity must exist
- Return 404 if not found

##### Enum Validation
- Allowed values defined in schema
- Case-sensitive unless normalized
- Return 422 for invalid values
- Whitelisted values only

##### Date/Time Validation
- ISO 8601 format accepted
- Timezone-aware timestamps preferred
- Return 422 for invalid formats
- Future dates validated where appropriate

##### Numeric Validation
- Minimum and maximum values defined in schema
- Positive integers for counts and durations
- Return 422 for out-of-range values

#### Query Parameter Validation
- `limit`: Integer, 1-100, default 20
- `offset`: Integer, min 0, default 0
- `status`: Whitelisted string values only
- Unrecognized parameters return 422

### 2. Error Response Format

#### Standard Error Response
```json
{
  "detail": "Human-readable error message",
  "status_code": 4XX
}
```

#### HTTP Status Code Usage

| Status Code | Meaning | Usage Examples |
|---|---|---|
| 400 | Bad Request | Invalid input format, validation failure, missing required field |
| 401 | Unauthorized | Missing session cookie, invalid/expired session, session revoked |
| 403 | Forbidden | Insufficient permissions, role mismatch, assignment check failed |
| 404 | Not Found | Entity not found (ID not found), record does not exist |
| 409 | Conflict | Duplicate resource, invalid state transition, cannot perform action |
| 422 | Validation Error | Request body validation failed, query parameter validation failed |
| 429 | Too Many Requests | Rate limit exceeded (5 login attempts per 300s per IP) |
| 500 | Internal Server Error | Unexpected error, database failure |

#### Error Message Guidelines
- **Generic messages**: All error messages are generic, non-specific
- **No sensitive data**: No passwords, session IDs, CSRF tokens, or patient medical data
- **No stack traces**: Stack traces not exposed in production responses
- **No SQL statements**: Database queries not exposed
- **Preserve useful messages**: Validation error messages preserved where helpful
- **Consistent format**: All errors follow `{"detail": "message", "status_code": N}` format

#### Error Response Examples

##### 400 Bad Request
```json
{"detail": "Field required", "status_code": 400}
```

##### 401 Unauthorized
```json
{"detail": "Not authenticated", "status_code": 401}
```

##### 403 Forbidden
```json
{"detail": "Forbidden", "status_code": 403}
```

##### 404 Not Found
```json
{"detail": "Not found", "status_code": 404}
```

##### 409 Conflict
```json
{"detail": "Active assignment already exists", "status_code": 409}
```

##### 422 Validation Error
```json
{"detail": "Validation error", "status_code": 422}
```

### 3. Exception Handlers

#### Global Exception Handlers
- All unhandled exceptions caught by FastAPI exception handlers
- 500 error: Generic message, diagnostic info logged server-side
- 422 errors: Validation errors from Pydantic preserved
- 404 errors: Not found messages preserved
- 403 errors: Forbidden messages preserved
- 400 errors: Bad request messages preserved

#### Custom Exception Classes (Recommended)
```python
class AuthError(HTTPException):
    def __init__(self, detail: str = "Not authenticated", status_code: int = 401):
        super().__init__(status_code=status_code, detail=detail)


class ForbiddenError(HTTPException):
    def __init__(self, detail: str = "Forbidden", status_code: int = 403):
        super().__init__(status_code=status_code, detail=detail)


class NotFoundError(HTTPException):
    def __init__(self, detail: str = "Not found", status_code: int = 404):
        super().__init__(status_code=status_code, detail=detail)
```

### 4. Validation Error Handling

#### Pydantic Validation Errors
- FastAPI automatically handles Pydantic 422 validation errors
- Error format: `{"detail": [...]}` (FastAPI default)
- Recommended: Consistent format `{"detail": "Validation error", "status_code": 422}`

#### Common Validation Errors
| Error Type | Example | Status Code |
|---|---|---|
| Missing required field | "Field required" | 400 |
| Invalid email format | "Invalid email" | 422 |
| Password too short | "Password too short" | 422 |
| Password too long | "Password too long" | 422 |
| Role not allowed | "Role not allowed for self-registration" | 403 |
| Rate limit exceeded | "Too many attempts" | 429 |

#### Handling Strategy
- Client-facing: Display generic error messages
- Server-side: Log detailed diagnostic information
- Never expose: Passwords, tokens, stack traces, database queries
- Always: Log safe diagnostic information for debugging

### 5. Rate Limiting

#### Login Rate Limiting
- **Limit**: 5 attempts per 300 seconds window
- **Scope**: Per IP address
- **Backend**: Redis in production, in-memory in development
- **Behavior**: Returns HTTP 429 when exceeded
- **Fail-safe**: Redis unavailable = reject request (503)

#### Rate Limit Headers (Recommended)
- `X-RateLimit-Limit`: Limit value
- `X-RateLimit-Remaining`: Remaining attempts
- `X-RateLimit-Reset`: Reset time (epoch seconds)

### 6. Transaction Rollback

#### Transaction Handling
- Critical operations use SQLAlchemy transactions
- Atomic assignment creation and audit recording
- Atomic referral status changes and audit recording
- Atomic appointment updates
- Safe notification read updates
- Correct rollback on failures
- Avoid partial updates
- Avoid race conditions in critical operations

#### Rollback Behavior
- Failed operations: Transaction rolled back
- Partial updates: Avoided (use atomic operations)
- Race conditions: Handled at database level (constraints, locking)
- Error cases: Session rolled back, error response returned

### 7. Audit Logging

#### Audit Event Creation
- Record actor (user ID and role)
- Record action (verb describing action)
- Record target (entity type and ID)
- Record timestamp (created_at)
- Record outcome (success/failure)
- Record IP address (for security events)
- Record user agent (for security events)
- Record metadata (additional context)

#### What NOT to Log
- Passwords (never)
- Session tokens (never)
- CSRF secrets (never)
- Private medical data (minimize)
- API keys (never)

#### Audit Event Types
- `auth.register`: Successful registration
- `auth.login_success`: Successful login
- `auth.login_failed`: Failed login (no password)
- `auth.logout`: Successful logout
- `assignment.created`: Assignment created
- `assignment.terminated`: Assignment terminated
- `review.created`: Review created
- `referral.created`: Referral created
- `appointment.created`: Appointment created
- `appointment.cancelled`: Appointment cancelled
- `followup.created`: Follow-up created
- Administrative actions
- Authorization failures (where appropriate)

### 8. Pagination Error Handling

#### Invalid Pagination Parameters
- `limit > 100`: Clamped to 100 or return 400
- `limit < 1`: Clamped to 1 or return 400
- `offset < 0`: Clamped to 0
- Non-integer values: Return 422 Validation Error

#### Empty Results
- Empty item list returned with total=0
- Not treated as error (200 OK with empty items)
- Clients should handle empty lists gracefully

### 9. Sorting Error Handling

#### Invalid Sort Parameters
- Unrecognized sort fields: Ignored, default ordering applied
- Descending/ascending: Default to descending (newest first)
- Invalid direction: Ignored, default applied

#### No Sort Parameter
- Default ordering applied (created_at descending)
- Stable ordering guaranteed

### 10. Filtering Error Handling

#### Invalid Filter Parameters
- Unrecognized filter fields: Return 422 Validation Error
- Whitelisted filters only accepted
- Invalid filter values: Return 422 Validation Error
- Case sensitivity: Defined per filter (typically case-insensitive for strings)

#### Mixed Filters
- AND logic: All filter conditions must pass
- OR logic: Not supported in Phase 7
- No filters: All entities returned with default ordering

### 10. Summary Checklist

#### Validation
- [ ] Pydantic schemas separate for create/update/response
- [ ] ID validation (UUID format, database lookup)
- [ ] Enum validation (whitelisted values)
- [ ] Date/time validation (ISO 8601)
- [ ] Numeric validation (min/max values)
- [ ] Query parameter validation (limit, offset, status)
- [ ] Unrecognized parameters return 422

#### Error Handling
- [ ] Standard error format (`{"detail": "...", "status_code": N}`)
- [ ] 400 Bad Request for validation failures
- [ ] 401 Unauthorized for missing/invalid session
- [ ] 403 Forbidden for insufficient permissions
- [ ] 404 Not Found for missing entities
- [ ] 409 Conflict for duplicate/invalid state
- [ ] 422 Validation Error for request validation
- [ ] 429 Too Many Requests for rate limiting
- [ ] 500 Internal Server Error for unexpected errors
- [ ] Generic messages, no sensitive data
- [ ] Diagnostic info logged server-side
- [ ] No stack traces in production
- [ ] No SQL statements exposed
- [ ] No patient data in errors

#### Exception Handling
- [ ] Global exception handlers registered
- [ ] Custom exception classes for common cases
- [ ] Correct rollback on transaction failures
- [ ] Atomic operations for critical sections
- [ ] Race condition prevention

#### Rate Limiting
- [ ] Login: 5 attempts per 300s per IP
- [ ] 429 when exceeded
- [ ] 503 when Redis unavailable
- [ ] Headers recommended (X-RateLimit-Limit/Remaining/Reset)

#### Audit Logging
- [ ] Record actor, action, target, timestamp
- [ ] Record outcome, IP, user-agent
- [ ] Never log passwords, tokens, secrets
- [ ] Minimize sensitive medical data
- [ ] Append-only audit behavior

#### Pagination/Sorting/Filtering
- [ ] Pagination: limit/offset with defaults
- [ ] Sorting: default by created_at descending
- [ ] Filtering: whitelisted fields only
- [ ] Empty results: 200 OK with empty items
- [ ] Invalid parameters: 422 Validation Error