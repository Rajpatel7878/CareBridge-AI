# End-to-End Workflow Architecture

## 1. Overview

CareBridge AI is a three-role web application (patient, doctor, administrator) with a FastAPI backend, PostgreSQL/SQLite persistence, and a React/Vite frontend served through Nginx in Docker. All user-facing actions route through the backend API; the frontend never accesses the database or file storage directly.

## 2. High-level flow

1. User authenticates via /api/v1/auth (session cookie, CSRF token).
2. Frontend stores session state in AuthContext; sidebar and routes are role-gated.
3. Patient uploads a medical document; backend validates MIME type and size, stores the file outside the frontend, creates a MedicalReport row.
4. Patient grants consent (internal/simulated or external AI) via /api/v1/consents.
5. Document processing extracts text (PDF text layer or OCR for images/scanned PDFs).
6. AI analysis runs only when consent allows; simulated provider is clearly labeled.
7. Doctor (assigned to patient) reviews report, creates clinical notes, referrals, appointments, follow-ups.
8. Admin manages users, doctor verification, assignments, operational priorities, population health.
9. Operational priority assessments are persisted and audited; admin override preserves history.
10. Population health aggregates read persisted data only; no patient-level identifiers returned.

## 3. Module dependencies

- Auth/session -> all modules (RBAC).
- Patient profile -> assignment -> doctor access.
- Report upload -> consent -> extraction -> AI analysis -> doctor review.
- Doctor review -> report status -> operational priority.
- Referral/appointment/follow-up -> metrics and operational priority.
- Admin assignment changes -> doctor access and workload.
- Admin override -> current priority + audit history.
- Population health -> aggregates from all persisted tables.

## 4. Data persistence

- Alembic migrations; head a7b8c9d0e1f2.
- SQLite for dev/test, PostgreSQL supported and verified.
- Uploaded files stored under backend storage, served only via authorized routes.

## 5. Security

- Session cookies, CSRF protection, RBAC on every endpoint, object-level authorization, rate limiting, safe error responses, audit logging.

## 6. Localization

- English and Hindi via react-i18next; language stored in localStorage under cb_language.