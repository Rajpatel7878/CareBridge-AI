# Patient API Integration - CareBridge AI Phase 8

## Overview
This document documents the frontend-to-backend API integration.

## Authentication
- Session cookie: session_token (HttpOnly, set by backend)
- CSRF: X-CSRF-Token header + csrf_token cookie
- Credentials: include on all requests
- Pattern: `api.get(path, { credentials: 'include' })`
- Pattern: `api.post(path, body, { credentials: 'include' })`

## API Base URL
- VITE_API_BASE_URL environment variable
- Default: http://localhost:8000
- Must match backend CORS/origins

## Endpoint Reference

### Authentication
| Method | Path | Description |
|---|---|---|
| POST | /api/v1/auth/login | Login |
| POST | /api/v1/auth/register | Register |
| POST | /api/v1/auth/logout | Logout |
| GET | /api/v1/auth/me | Current user |

### Patient Profile
| Method | Path | Description |
|---|---|---|
| GET | /api/v1/patients/me | Get profile |
| PATCH | /api/v1/patients/me | Update profile |
| GET | /api/v1/patients/me/summary | Summary stats |

### Reports
| Method | Path | Description |
|---|---|---|
| GET | /api/v1/patients/me/reports | List reports |
| POST | /api/v1/reports/upload | Upload report |
| GET | /api/v1/reports/{id} | Report detail |
| GET | /api/v1/reports/{id}/download | Download report |
| GET | /api/v1/reports/{id}/consents | Report consents |

### Consents
| Method | Path | Description |
|---|---|---|
| POST | /api/v1/consents | Create consent |
| POST | /api/v1/consents/{id}/withdraw | Withdraw consent |
| GET | /api/v1/patients/me/consents | Patient consents |
| GET | /api/v1/reports/{id}/consents | Report consents |

### Appointments
| Method | Path | Description |
|---|---|---|
| GET | /api/v1/appointments | List appointments |
| GET | /api/v1/appointments/{id} | Appointment detail |

### Referrals
| Method | Path | Description |
|---|---|---|
| GET | /api/v1/referrals | List referrals |
| GET | /api/v1/referrals/{id} | Referral detail |

### Follow-ups
| Method | Path | Description |
|---|---|---|
| GET | /api/v1/follow-ups | List follow-ups |
| GET | /api/v1/follow-ups/{id} | Follow-up detail |

### Notifications
| Method | Path | Description |
|---|---|---|
| GET | /api/v1/notifications | List notifications |
| POST | /api/v1/notifications/{id}/read | Mark read |

## Error Handling
- 401: Unauthenticated (redirect to login)
- 403: Forbidden (show error, don't leak data)
- 404: Not found (show error)
- 413: File too large
- 422: Validation error
- 429: Rate limited

## Loading States
- All API calls show loading indicator
- Network errors handled gracefully
- Retry actions available
- Empty states when no data

## Type Synchronization
- Frontend TypeScript types in /src/types/index.ts
- Response shapes match backend schemas
- New endpoint types added as needed
- No hardcoded patient data