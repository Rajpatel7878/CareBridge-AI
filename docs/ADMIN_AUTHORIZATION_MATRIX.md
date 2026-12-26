# Admin Authorization Matrix

| Endpoint | Method | Role | CSRF |
|---|---|---|---|
| /api/v1/admin/dashboard | GET | admin | no |
| /api/v1/admin/users | GET | admin | no |
| /api/v1/admin/users/{id} | GET | admin | no |
| /api/v1/admin/users/{id}/status | PATCH | admin | yes |
| /api/v1/admin/doctors | GET | admin | no |
| /api/v1/admin/doctors/{id} | GET | admin | no |
| /api/v1/admin/doctors/{id}/verify | POST | admin | yes |
| /api/v1/admin/doctors/{id}/reject | POST | admin | yes |
| /api/v1/admin/assignments | GET/POST | admin | POST yes |
| /api/v1/admin/assignments/{id}/deactivate | POST | admin | yes |
| /api/v1/admin/audit-events | GET | admin | no |
| /api/v1/admin/operations | GET | admin | no |
| /api/v1/admin/settings | GET | admin | no |

Patient and doctor roles receive 403. Unauthenticated requests receive 401.