# Doctor API Documentation - CareBridge AI Phase 9

## Overview
This document documents the doctor-facing API endpoints.

## Authentication
- Session cookie: session_token (HttpOnly)
- CSRF: X-CSRF-Token header + csrf_token cookie
- Credentials: include on all requests

## Doctor Profile
| Method | Path | Description |
|---|---|---|
| GET | /api/v1/doctors/me | Get doctor profile |
| PATCH | /api/v1/doctors/me | Update profile |
| GET | /api/v1/doctors/me/assigned-patients | List assigned patients |
| GET | /api/v1/doctors/me/reports | List reports for assigned patients |
| GET | /api/v1/doctors/me/activity | Doctor activity timeline |

## Clinical Notes
| Method | Path | Description |
|---|---|---|
| POST | /api/v1/clinical-notes | Create clinical note |
| GET | /api/v1/clinical-notes | List clinical notes |
| GET | /api/v1/clinical-notes/{id} | Get clinical note |

## Reviews
| Method | Path | Description |
|---|---|---|
| GET | /api/v1/reports/{id}/reviews | List reviews |
| POST | /api/v1/reports/{id}/reviews | Create review |

## Referrals
| Method | Path | Description |
|---|---|---|
| GET | /api/v1/referrals | List referrals |
| POST | /api/v1/referrals | Create referral |
| GET | /api/v1/referrals/{id} | Get referral |
| PATCH | /api/v1/referrals/{id} | Update referral |

## Appointments
| Method | Path | Description |
|---|---|---|
| GET | /api/v1/appointments | List appointments |
| POST | /api/v1/appointments | Create appointment |
| GET | /api/v1/appointments/{id} | Get appointment |
| PATCH | /api/v1/appointments/{id} | Update appointment |
| POST | /api/v1/appointments/{id}/cancel | Cancel appointment |

## Follow-ups
| Method | Path | Description |
|---|---|---|
| GET | /api/v1/follow-ups | List follow-ups |
| POST | /api/v1/follow-ups | Create follow-up |
| GET | /api/v1/follow-ups/{id} | Get follow-up |
| PATCH | /api/v1/follow-ups/{id} | Update follow-up |

## Notifications
| Method | Path | Description |
|---|---|---|
| GET | /api/v1/notifications | List notifications |
| POST | /api/v1/notifications/{id}/read | Mark read |

## Error Responses
- 401: Not authenticated
- 403: Not authorized (generic)
- 404: Not found
- 422: Validation error