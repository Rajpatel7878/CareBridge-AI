# Doctor Module Architecture - CareBridge AI Phase 9

## Overview
This document describes the architecture of the CareBridge AI doctor module.

## Frontend Architecture

### Pages
- DoctorOverviewPage: Dashboard with real stats and activity
- DoctorProfilePage: View and edit doctor profile
- DoctorPatientsPage: List assigned patients with search
- DoctorReportsPage: List reports and create reviews
- DoctorAppointmentsPage: View appointments
- DoctorReferralsPage: View referrals
- DoctorFollowUpsPage: View follow-ups
- DoctorNotificationsPage: View notifications

### Data Flow
1. Doctor authenticates via existing auth system
2. Frontend uses apiClient with credentials: include and CSRF handling
3. All data fetched from /api/v1/ endpoints
4. Loading, empty, and error states handled per page

### Component Reuse
- PageContainer, PageHeader for consistent layout
- StatCard for dashboard metrics
- DataTable for tabular data
- StatusBadge, Badge for status display
- ActivityList for activity timelines
- Textarea for clinical notes
- TextInput for form inputs
- Button for actions
- FilterBar, SearchField for filtering

## Backend Architecture

### New Endpoints (Phase 9)
- POST /api/v1/clinical-notes - Create clinical note (doctor only, verified, assigned)
- GET /api/v1/clinical-notes - List clinical notes (doctor/patient/admin)
- GET /api/v1/clinical-notes/{id} - Get clinical note
- GET /api/v1/doctors/me/activity - Doctor activity timeline

### Existing Endpoints (Phase 7, reused)
- GET /api/v1/doctors/me - Get doctor profile
- PATCH /api/v1/doctors/me - Update doctor profile
- GET /api/v1/doctors/me/assigned-patients - List assigned patients
- GET /api/v1/doctors/me/reports - List reports for assigned patients
- GET /api/v1/reports/{id} - Report detail (with authorization)
- GET /api/v1/reports/{id}/download - Download report (with authorization)
- GET /api/v1/reports/{id}/reviews - List reviews
- POST /api/v1/reports/{id}/reviews - Create review (doctor only)
- GET /api/v1/referrals - List referrals
- POST /api/v1/referrals - Create referral
- GET /api/v1/appointments - List appointments
- POST /api/v1/appointments - Create appointment
- GET /api/v1/follow-ups - List follow-ups
- POST /api/v1/follow-ups - Create follow-up
- GET /api/v1/notifications - List notifications
- POST /api/v1/notifications/{id}/read - Mark read

## Security Architecture
- All endpoints require session authentication
- CSRF protection on state-changing requests
- Object-level authorization (doctor must be verified + assigned)
- Cross-doctor isolation (doctor can only access assigned patients)
- Clinical notes restricted to creating doctor
- Patient can view notes for their own records
- No password hashes, session tokens, or storage paths exposed