# Patient Module Architecture - CareBridge AI Phase 8

## Overview
This document describes the architecture of the CareBridge AI patient module.

## Frontend Architecture

### Pages
- PatientOverviewPage: Dashboard with summary stats and recent activity
- PatientProfilePage: View and edit patient profile
- PatientReportsPage: List, upload, and download medical reports
- PatientAppointmentsPage: View appointments
- PatientReferralsPage: View referrals
- PatientFollowUpsPage: View follow-ups
- PatientNotificationsPage: View notifications
- PatientSettingsPage: User settings

### Data Flow
1. Patient authenticates via existing auth system
2. Frontend uses apiClient with credentials: include and CSRF handling
3. All data fetched from /api/v1/ endpoints
4. Loading, empty, and error states handled per page

### Component Reuse
- PageContainer, PageHeader for consistent layout
- StatCard for dashboard metrics
- DataTable for tabular data
- StatusBadge, Badge for status display
- ActivityList for activity timelines
- FileUpload for document selection
- TextInput for form inputs
- Button for actions

## Backend Architecture

### New Endpoints (Phase 8)
- POST /api/v1/reports/upload - Secure file upload
- GET /api/v1/reports/{id}/download - Secure file download
- POST /api/v1/consents - Create consent record
- POST /api/v1/consents/{id}/withdraw - Withdraw consent
- GET /api/v1/patients/me/activity - Patient activity timeline

### Extended Endpoints
- GET /api/v1/patients/me - Now includes contact_phone, address
- PATCH /api/v1/patients/me - Now accepts contact_phone, address

### Database Changes
- PatientProfile: added contact_phone, address columns (migration 8f33355c0ccf)

### Services
- storage_service.py: Secure file storage with UUID keys
- File validation: extension, MIME type, magic bytes, size

## Security Architecture
- All endpoints require session authentication
- CSRF protection on state-changing requests
- Object-level authorization (patient owns their data)
- File storage outside public directory
- Generated storage keys (no user-provided paths)
- Path traversal prevention
- Content-Disposition with safe filename
- No public storage URLs