# Admin Module Architecture

## Backend
- FastAPI with `/api/v1/admin/` router.
- RBAC: only admin role accesses these endpoints.
- CSRF protection on POST/PATCH.
- SQLAlchemy sessions; uses existing User, DoctorProfile, PatientProfile, DoctorPatientAssignment, AuditEvent models.

## Frontend
- React + Vite + TypeScript + Tailwind.
- react-i18next for en/hi localization.
- 10 new pages under `src/pages/admin/`.

## Shared
- API client with bearer/cookie auth.
- Shared design tokens (StatCard, DataTable, Badge, etc.).