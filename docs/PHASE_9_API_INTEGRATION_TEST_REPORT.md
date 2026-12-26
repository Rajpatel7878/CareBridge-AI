# Phase 9 API Integration Test Report

## Command
`cd backend && .venv/Scripts/python -m pytest tests/test_doctor_integration.py -q`

## Result
44 passed, 5 warnings.

## Coverage
- Doctor profile: retrieve, update permitted fields, prevent self-verification, prevent admin field modification.
- Assigned patients: access, unassigned rejection, inactive rejection, cross-doctor isolation, cross-patient isolation.
- Report access: authorized retrieval/download, unauthorized download rejection, assignment verification.
- Report reviews: create, history, invalid rejection, unauthorized rejection, append-only history, audit event.
- Clinical notes: create, retrieve own, patient visibility, unauthorized rejection, cross-doctor isolation, history, audit event.
- Referrals: create, list, update, unauthorized update rejection, status transition.
- Appointments: create, retrieve, reschedule, cancel, timestamp validation, unauthorized modification rejection.
- Follow-ups: create, retrieve, update, complete, unauthorized modification rejection.
- Notifications: retrieve own, mark read persistence, reject other user.

## Defects fixed
- Appointment update now parses ISO timestamp strings.
- Follow-up update now parses ISO timestamp strings.
- Rate limiter state restored per test via autouse fixture.