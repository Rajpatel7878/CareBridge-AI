# API Authorization Matrix - CareBridge AI Phase 7

## Overview
This document defines the authorization rules for all CareBridge AI API endpoints.

### 1. Role Definitions

#### Patient
- **Description**: Healthcare consumer with access to own records
- **Permissions**: Access own profile, view own reports, view own consents, view own appointments, view own referrals, view own follow-ups, view own notifications
- **Restrictions**: Cannot access other patients' records, cannot change role, cannot assign doctors, cannot access internal doctor notes, cannot view admin audit records

#### Doctor
- **Description**: Healthcare provider with assigned patients
- **Verification**: Must be verified (verification_status == "verified") for most operations
- **Permissions**: View own profile, view assigned patients, view assigned patient reports, access permitted consent status, create authorized review records, coordinate referrals, manage permitted appointments, create follow-ups for authorized patients
- **Restrictions**: Cannot access arbitrary patient records, cannot assign themselves patients, cannot change admin privileges, cannot access other doctors' private records without authorization

#### Administrator
- **Description**: System administrator with full access
- **Permissions**: Manage permitted user records, manage doctor verification status, create and terminate doctor-patient assignments, view operational records, access authorized audit information
- **Restrictions**: Cannot bypass audit requirements, cannot modify historical consent records without auditable process, cannot access or change passwords

### 2. Endpoint Authorization Matrix

#### Authentication Endpoints
| Method | Path | Patient | Doctor | Admin | Notes |
|---|---|---|---|---|---|
| POST | /api/v1/auth/register | ✅ | ✅ | ❌ | Admin blocked for self-registration |
| POST | /api/v1/auth/login | ✅ | ✅ | ✅ | Rate limited per IP |
| POST | /api/v1/auth/logout | ✅ | ✅ | ✅ | Requires CSRF |
| GET | /api/v1/auth/me | ✅ | ✅ | ✅ | Returns safe user info |

#### Patient Endpoints
| Method | Path | Patient | Doctor | Admin | Notes |
|---|---|---|---|---|---|
| GET | /api/v1/patients/me | ✅ | ❌ | ❌ | Own profile only |
| GET | /api/v1/patients/{patient_id} | ✅ | ✅ | ✅ | Patient: own only; Doctor: assigned only; Admin: any |
| PATCH | /api/v1/patients/me | ✅ | ❌ | ❌ | Update own profile |
| GET | /api/v1/patients/me/summary | ✅ | ❌ | ❌ | Own summary only |

#### Doctor Endpoints
| Method | Path | Patient | Doctor | Admin | Notes |
|---|---|---|---|---|---|
| GET | /api/v1/doctors/me | ❌ | ✅ | ❌ | Own profile only |
| GET | /api/v1/doctors/{doctor_id} | ❌ | ✅ | ✅ | Doctor: own only; Admin: any |
| PATCH | /api/v1/doctors/me | ❌ | ✅ | ❌ | Update own profile |
| GET | /api/v1/doctors/me/assigned-patients | ❌ | ✅ | ❌ | Assigned patients only |

#### Assignment Endpoints (Admin Only)
| Method | Path | Patient | Doctor | Admin | Notes |
|---|---|---|---|---|---|
| POST | /api/v1/assignments | ❌ | ❌ | ✅ | Create assignment |
| GET | /api/v1/assignments | ❌ | ❌ | ✅ | List all assignments |
| GET | /api/v1/assignments/{assignment_id} | ❌ | ❌ | ✅ | Get assignment by ID |
| PATCH | /api/v1/assignments/{assignment_id} | ❌ | ❌ | ✅ | Update assignment |
| POST | /api/v1/assignments/{assignment_id}/terminate | ❌ | ❌ | ✅ | Terminate assignment |

#### Report Endpoints
| Method | Path | Patient | Doctor | Admin | Notes |
|---|---|---|---|---|---|
| GET | /api/v1/patients/me/reports | ✅ | ❌ | ❌ | Own reports only |
| GET | /api/v1/reports/{report_id} | ✅ | ✅ | ✅ | Patient: own; Doctor: assigned; Admin: any |
| GET | /api/v1/doctors/me/reports | ❌ | ✅ | ❌ | Assigned patients' reports |

#### Consent Endpoints
| Method | Path | Patient | Doctor | Admin | Notes |
|---|---|---|---|---|---|
| GET | /api/v1/patients/me/consents | ✅ | ❌ | ❌ | Own consents only |
| GET | /api/v1/reports/{report_id}/consents | ✅ | ✅ | ✅ | Patient: own report; Doctor: assigned; Admin: any |

#### Review Endpoints
| Method | Path | Patient | Doctor | Admin | Notes |
|---|---|---|---|---|---|
| GET | /api/v1/reports/{report_id}/reviews | ✅ | ✅ | ✅ | Patient: own report; Doctor: assigned; Admin: any |
| POST | /api/v1/reports/{report_id}/reviews | ❌ | ✅ | ❌ | Doctor: assigned patient only |

#### Referral Endpoints
| Method | Path | Patient | Doctor | Admin | Notes |
|---|---|---|---|---|---|
| GET | /api/v1/referrals | ✅ | ✅ | ✅ | Patient: own; Doctor: involved; Admin: all |
| POST | /api/v1/referrals | ❌ | ✅ | ✅ | Doctor: assigned patient; Admin: any |
| GET | /api/v1/referrals/{referral_id} | ✅ | ✅ | ✅ | Patient: own; Doctor: involved; Admin: any |
| PATCH | /api/v1/referrals/{referral_id} | ❌ | ✅ | ✅ | Doctor: involved; Admin: any |

#### Appointment Endpoints
| Method | Path | Patient | Doctor | Admin | Notes |
|---|---|---|---|---|---|
| GET | /api/v1/appointments | ✅ | ✅ | ✅ | Patient: own; Doctor: assigned; Admin: all |
| POST | /api/v1/appointments | ❌ | ✅ | ✅ | Doctor: assigned patient; Admin: any |
| GET | /api/v1/appointments/{appointment_id} | ✅ | ✅ | ✅ | Patient: own; Doctor: assigned; Admin: any |
| PATCH | /api/v1/appointments/{appointment_id} | ✅ | ✅ | ✅ | Patient: own; Doctor: assigned; Admin: any |
| POST | /api/v1/appointments/{appointment_id}/cancel | ✅ | ✅ | ✅ | Patient: own; Doctor: assigned; Admin: any |

#### Follow-up Endpoints
| Method | Path | Patient | Doctor | Admin | Notes |
|---|---|---|---|---|---|
| GET | /api/v1/follow-ups | ✅ | ✅ | ✅ | Patient: own; Doctor: assigned; Admin: all |
| POST | /api/v1/follow-ups | ❌ | ✅ | ✅ | Doctor: assigned patient; Admin: any |
| GET | /api/v1/follow-ups/{follow_up_id} | ✅ | ✅ | ✅ | Patient: own; Doctor: assigned; Admin: any |
| PATCH | /api/v1/follow-ups/{follow_up_id} | ✅ | ✅ | ✅ | Patient: own; Doctor: assigned; Admin: any |

#### Notification Endpoints
| Method | Path | Patient | Doctor | Admin | Notes |
|---|---|---|---|---|---|
| GET | /api/v1/notifications | ✅ | ✅ | ✅ | Own notifications only |
| GET | /api/v1/notifications/unread-count | ✅ | ✅ | ✅ | Own count only |
| POST | /api/v1/notifications/{notification_id}/read | ✅ | ✅ | ✅ | Own notification only |

#### Admin Endpoints
| Method | Path | Patient | Doctor | Admin | Notes |
|---|---|---|---|---|---|
| GET | /api/v1/admin/users | ❌ | ❌ | ✅ | Admin only |
| GET | /api/v1/admin/doctors | ❌ | ❌ | ✅ | Admin only |
| GET | /api/v1/admin/assignments | ❌ | ❌ | ✅ | Admin only |
| GET | /api/v1/admin/audit-events | ❌ | ❌ | ✅ | Admin only |

### 3. Doctor-Patient Assignment Enforcement

#### Assignment Required For
- Doctor accessing patient records (via `GET /api/v1/patients/{patient_id}`)
- Doctor viewing patient reports (via `GET /api/v1/reports/{report_id}`)
- Doctor creating reviews (via `POST /api/v1/reports/{report_id}/reviews`)
- Doctor creating referrals (via `POST /api/v1/referrals`)
- Doctor creating appointments (via `POST /api/v1/appointments`)
- Doctor creating follow-ups (via `POST /api/v1/follow-ups`)

#### Assignment Not Required For
- Patient accessing own records
- Admin accessing any records
- Doctor accessing own profile
- Admin creating assignments

### 4. Audit Requirements

#### Audited Actions
| Action | Trigger | Actor |
|---|---|---|
| auth.register | User registration | New user |
| auth.login_success | Successful login | Logged in user |
| auth.login_failed | Failed login | None (attempted email) |
| auth.logout | User logout | Logged out user |
| assignment.created | Assignment creation | Admin |
| assignment.terminated | Assignment termination | Admin |
| review.created | Review creation | Doctor |
| referral.created | Referral creation | Doctor/Admin |
| appointment.created | Appointment creation | Doctor/Admin |
| appointment.cancelled | Appointment cancellation | Patient/Doctor/Admin |
| followup.created | Follow-up creation | Doctor/Admin |

#### Audit Exclusions
- Passwords (never logged)
- Session tokens (never logged)
- CSRF tokens (never logged)
- Patient medical data (minimized)
- API keys (never logged)

### 5. Security Controls

#### Authentication
- Session cookie (HttpOnly, SameSite=Lax)
- CSRF double-submit cookie (readable, session-bound)
- Session expiration (8 hours absolute, 30 minutes idle)
- Session revocation on logout

#### Authorization
- Role-based access control (require_roles)
- Object-level authorization (manual checks)
- Assignment-based doctor access
- Generic error responses (no record existence leak)

#### Rate Limiting
- Login: 5 attempts per 300 seconds per IP
- Production: Redis-backed shared limiter
- Development: In-memory per-process limiter

#### Data Protection
- Passwords hashed with Argon2id
- Session tokens hashed with SHA-256
- CSRF tokens hashed with SHA-256
- File content not stored in database
- Patient data isolated by patient_id

### 6. Cross-Patient Isolation

#### Isolation Rules
- Patient A cannot access Patient B's data
- Doctor A cannot access Patient B's data unless assigned
- Admin can access all data (with audit logging)
- All queries filter by patient_id or user_id

#### Test Coverage
- Cross-patient access returns 403 (not 404)
- Cross-doctor access returns 403 (not 404)
- Record existence not leaked in error responses

### 7. Error Response Format

#### Standard Error
```json
{"detail": "Human-readable error message", "status_code": 4XX}
```

#### Common Error Codes
| Code | Meaning |
|---|---|
| 400 | Invalid input, validation failure |
| 401 | Missing/invalid session |
| 403 | Insufficient permissions |
| 404 | Entity not found |
| 409 | Conflict (duplicate, invalid transition) |
| 422 | Request validation failed |
| 429 | Rate limit exceeded |
| 500 | Internal server error |