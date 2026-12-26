# API Architecture - CareBridge AI Phase 7

## Overview
This document defines the API architecture for CareBridge AI Phase 7: Backend API Implementation and Validation.

### 1. Versioning Strategy

#### API Version
- **Current Version**: v1
- **Base Path**: `/api/v1/`
- **Stability**: Semantic versioning (MAJOR.MINOR.PATCH)
- **Deprecation Policy**: Minor version deprecation, Major version removal

#### Version Selection Rationale
- Frontend built with React and TypeScript expects stable API contracts
- Existing Phase 5 auth endpoints at `/api/v1/auth/`
- New Phase 7 endpoints follow consistent `/api/v1/` prefix
- Backward compatibility maintained through version isolation

### 2. Router Structure

#### Main Router (backend/app/api/v1/api.py)
```python
v1_router = APIRouter(prefix="/api/v1")

# Included routers with their prefixes:
v1_router.include_router(auth_endpoint.router)                                          # /api/v1/auth
v1_router.include_router(patients_endpoint.router, prefix="/patients")                 # /api/v1/patients
v1_router.include_router(doctors_endpoint.router, prefix="/doctors")                    # /api/v1/doctors
v1_router.include_router(assignments_endpoint.router, prefix="/assignments")            # /api/v1/assignments
v1_router.include_router(reports_endpoint.router, prefix="/reports")                     # /api/v1/reports
v1_router.include_router(consents_endpoint.router, prefix="/consents")                   # /api/v1/consents
v1_router.include_router(reviews_endpoint.router, prefix="/reviews")                      # /api/v1/reviews
v1_router.include_router(referrals_endpoint.router, prefix="/referrals")                 # /api/v1/referrals
v1_router.include_router(appointments_endpoint.router, prefix="/appointments")           # /api/v1/appointments
v1_router.include_router(follow_ups_endpoint.router, prefix="/follow-ups")               # /api/v1/follow-ups
v1_router.include_router(notifications_endpoint.router, prefix="/notifications")         # /api/v1/notifications
v1_router.include_router(admin_endpoint.router, prefix="/admin")                        # /api/v1/admin
```

### 3. Endpoint Inventory

#### Authentication Endpoints
| Method | Path | Tags | Description |
|---|---|---|---|
| POST | /api/v1/auth/register | auth | Register new user |
| POST | /api/v1/auth/login | auth | Login user |
| POST | /api/v1/auth/logout | auth | Logout user |
| GET | /api/v1/auth/me | auth | Get current user info |

#### Patient Endpoints
| Method | Path | Tags | Description |
|---|---|---|---|
| GET | /api/v1/patients/me | patients | Get current patient profile |
| GET | /api/v1/patients/{patient_id} | patients | Get patient profile by ID |
| PATCH | /api/v1/patients/me | patients | Update current patient profile |
| GET | /api/v1/patients/me/summary | patients | Get patient summary |

#### Doctor Endpoints
| Method | Path | Tags | Description |
|---|---|---|---|
| GET | /api/v1/doctors/me | doctors | Get current doctor profile |
| GET | /api/v1/doctors/{doctor_id} | doctors | Get doctor profile by ID |
| PATCH | /api/v1/doctors/me | doctors | Update current doctor profile |
| GET | /api/v1/doctors/me/assigned-patients | doctors | List assigned patients |

#### Assignment Endpoints (Admin Only)
| Method | Path | Tags | Description |
|---|---|---|---|
| POST | /api/v1/assignments | assignments | Create assignment |
| GET | /api/v1/assignments | assignments | List assignments |
| GET | /api/v1/assignments/{assignment_id} | assignments | Get assignment by ID |
| PATCH | /api/v1/assignments/{assignment_id} | assignments | Update assignment |
| POST | /api/v1/assignments/{assignment_id}/terminate | assignments | Terminate assignment |

#### Report Endpoints
| Method | Path | Tags | Description |
|---|---|---|---|
| GET | /api/v1/patients/me/reports | reports | List patient's reports |
| GET | /api/v1/reports/{report_id} | reports | Get report metadata |
| GET | /api/v1/doctors/me/reports | reports | List doctor's assigned patient reports |

#### Consent Endpoints
| Method | Path | Tags | Description |
|---|---|---|---|
| GET | /api/v1/patients/me/consents | consents | List patient's consent records |
| GET | /api/v1/reports/{report_id}/consents | consents | List report's consent records |

#### Review Endpoints
| Method | Path | Tags | Description |
|---|---|---|---|
| GET | /api/v1/reports/{report_id}/reviews | reviews | List report reviews |
| POST | /api/v1/reports/{report_id}/reviews | reviews | Create review (doctor only) |

#### Referral Endpoints
| Method | Path | Tags | Description |
|---|---|---|---|
| GET | /api/v1/referrals | referrals | List referrals |
| POST | /api/v1/referrals | referrals | Create referral |
| GET | /api/v1/referrals/{referral_id} | referrals | Get referral by ID |
| PATCH | /api/v1/referrals/{referral_id} | referrals | Update referral |

#### Appointment Endpoints
| Method | Path | Tags | Description |
|---|---|---|---|
| GET | /api/v1/appointments | appointments | List appointments |
| POST | /api/v1/appointments | appointments | Create appointment |
| GET | /api/v1/appointments/{appointment_id} | appointments | Get appointment by ID |
| PATCH | /api/v1/appointments/{appointment_id} | appointments | Update appointment |
| POST | /api/v1/appointments/{appointment_id}/cancel | appointments | Cancel appointment |

#### Follow-up Endpoints
| Method | Path | Tags | Description |
|---|---|---|---|
| GET | /api/v1/follow-ups | follow-ups | List follow-ups |
| POST | /api/v1/follow-ups | follow-ups | Create follow-up |
| GET | /api/v1/follow-ups/{follow_up_id} | follow-ups | Get follow-up by ID |
| PATCH | /api/v1/follow-ups/{follow_up_id} | follow-ups | Update follow-up |

#### Notification Endpoints
| Method | Path | Tags | Description |
|---|---|---|---|
| GET | /api/v1/notifications | notifications | List user's notifications |
| GET | /api/v1/notifications/unread-count | notifications | Get unread count |
| POST | /api/v1/notifications/{notification_id}/read | notifications | Mark as read |

#### Admin Endpoints (Admin Only)
| Method | Path | Tags | Description |
|---|---|---|---|
| GET | /api/v1/admin/users | admin | List users |
| GET | /api/v1/admin/doctors | admin | List doctors |
| GET | /api/v1/admin/assignments | admin | List assignments |
| GET | /api/v1/admin/audit-events | admin | List audit events |

### 4. Request/Response Conventions

#### Request Payloads
- Use JSON content type (`application/json`)
- Separate create, update, and response schemas
- Validate IDs and enum values
- Validate dates and timestamps
- Prevent unexpected fields from changing protected data
- Avoid exposing internal database fields

#### Response Structures
- **Success**: `{"detail": "description"}` or entity object
- **Error**: `{"detail": "error message", "status_code": 4XX}`
- **Paginated**: `{"items": [...], "total": N, "limit": N, "offset": N}`
- **Standard Error**: See API Validation and Error Handling doc

#### Authentication Requirements
- **Public endpoints**: Login, Register (no auth required)
- **Protected endpoints**: All others require session cookie
- **CSRF**: Double-submit cookie pattern required for unsafe methods
- **Session**: HttpOnly session cookie automatically included with credentials: 'include'

### 5. Authorization Conventions

#### Role-Based Access Control
- `require_roles("patient")`: Only patients
- `require_roles("doctor")`: Only verified doctors
- `require_roles("admin")`: Only administrators
- Returns 403 if role not in allowlist

#### Object-Level Authorization
- Patients can only access own resources (by user_id)
- Doctors can access patient resources only if verified and assigned
- Admins have access to all resources (with filtering)
- Generic 403 responses without leaking record existence

### 6. Pagination Conventions

#### Query Parameters
| Parameter | Type | Default | Description |
|---|---|---|---|
| limit | int | 20 | Maximum items per page (1-100) |
| offset | int | 0 | Number of items to skip |
| status | str | None | Filter by status field |

#### Response Format
```json
{
  "items": [...],
  "total": 123,
  "limit": 20,
  "offset": 0
}
```

#### Maximum Page Size
- Default: 20
- Maximum: 100
- Clients should respect the limit parameter

### 7. Filtering Conventions

#### Supported Filters
- `status`: Filter by entity status field
- Custom filters per entity type

#### Whitelisting
- Only whitelisted filter fields are accepted
- Unrecognized filter parameters return 422 Validation Error

### 8. Sorting Conventions

#### Default Ordering
- Entities ordered by created_at descending (newest first)
- Explicit sort parameter optional where supported
- Stable ordering guaranteed by primary key or timestamp

### 9. Error Response Format

#### Standard Error Response
```json
{
  "detail": "Human-readable error message",
  "status_code": 4XX
}
```

#### HTTP Status Codes
| Code | Meaning | Usage |
|---|---|---|
| 400 | Bad Request | Invalid input, validation failure |
| 401 | Unauthorized | Missing/invalid session |
| 403 | Forbidden | Insufficient permissions |
| 404 | Not Found | Entity not found |
| 409 | Conflict | Duplicate resource, invalid state transition |
| 422 | Validation Error | Request validation failed |
| 429 | Too Many Requests | Rate limit exceeded |
| 500 | Internal Server Error | Unexpected error |

#### Error Message Guidelines
- Generic, non-specific messages for security
- No SQL statements or stack traces exposed
- No patient information in error details
- Preserve useful validation messages
- Log safe diagnostic information server-side

### 10. OpenAPI Documentation

#### Documentation Standards
- Every endpoint has appropriate `@router.tags`
- Clear summaries for each route
- Request schemas documented in `responses`
- Response schemas documented with `response_model`
- Authentication requirements documented in tags
- Status codes documented in `responses`
- Validation descriptions included where needed

#### Documentation Endpoints
- **Swagger UI**: `/docs` (interactive)
- **OpenAPI JSON**: `/openapi.json` (machine-readable)

#### Sensitive Data Exclusion
- No passwords in responses
- No session tokens in responses
- No private storage paths exposed
- Minimize sensitive patient data

### 11. API Stability Policy

#### v1 (Current)
- Initial stable release
- No breaking changes expected within v1
- Bug fixes only within v1

#### Future Versions
- v2: New features in separate version
- Deprecation: 6-month notice before endpoint deprecation
- Removal: 12-month notice before endpoint removal

### 12. Dependencies

#### FastAPI Dependencies Used
- `get_current_session`: Validates session cookie
- `get_current_user`: Returns authenticated User
- `require_roles(*roles)`: RBAC checker
- `verify_csrf`: CSRF token validation
- `get_db`: Database session dependency

#### Security Dependencies
- `hash_token`: SHA-256 token hashing
- `constant_time_compare`: HMAC constant-time comparison
- `verify_password`: Argon2id password verification

### 12. Testing Integration

#### Test Client
- Uses FastAPI TestClient
- Session cookies managed via TestClient
- CSRF tokens read from cookie headers
- Authentication flows tested end-to-end

#### Test Coverage Minimum
- Authentication: 28 existing tests
- Patient APIs: Own profile access, unauthorized access, invalid updates
- Doctor APIs: Profile access, assigned patient access, unassigned rejection
- Assignment APIs: Administrator creates, unauthorized user cannot assign, doctor cannot self-assign
- Report APIs: Patient accesses own metadata, cannot access another patient's metadata
- Consent APIs: Consent history retrieval, purpose-specific handling
- Review APIs: Authorized doctor creates review, unauthorized rejected
- Referral APIs: Valid referral, invalid patient/doctor relationship
- Appointment APIs: Valid creation, invalid duration/timestamps, unauthorized update, cancellation
- Follow-up APIs: Creation, completion, invalid ownership, invalid status transition
- Notification APIs: Own notification retrieval, other user rejection, read status update
- Admin APIs: Admin access, patient/doctor access rejected
- General API behavior: Pagination, filtering, sorting, validation errors, transaction rollback, audit events

### 13. Migration Between API Versions

#### v1 → v2 (Planned)
- New endpoints added without removing v1
- v1 endpoints marked deprecated with 6-month notice
- Client migration guide provided
- Parallel support during transition period

#### Backward Compatibility
- Same-version changes are backward compatible
- Minor version changes add optional fields
- Major version changes provide migration path
- No silent breaking changes