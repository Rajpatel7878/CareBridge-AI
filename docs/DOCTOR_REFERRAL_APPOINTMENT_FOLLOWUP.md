# Doctor Referral, Appointment, and Follow-up - CareBridge AI Phase 9

## Overview
This document describes the referral, appointment, and follow-up workflows for doctors.

## Referrals
- Create: POST /api/v1/referrals (doctor only, requires patient assignment)
- List: GET /api/v1/referrals (doctor sees created + received)
- Detail: GET /api/v1/referrals/{id}
- Update: PATCH /api/v1/referrals/{id}
- Fields: patient_id, referring_doctor_id, referred_doctor_id, status, notes, priority

## Appointments
- Create: POST /api/v1/appointments (doctor only, requires patient assignment)
- List: GET /api/v1/appointments (doctor sees own appointments)
- Detail: GET /api/v1/appointments/{id}
- Update: PATCH /api/v1/appointments/{id}
- Cancel: POST /api/v1/appointments/{id}/cancel
- Fields: patient_id, doctor_id, title, scheduled_at, duration_minutes, appointment_status, notes, location

## Follow-ups
- Create: POST /api/v1/follow-ups (doctor only, requires patient assignment)
- List: GET /api/v1/follow-ups (doctor sees created)
- Detail: GET /api/v1/follow-ups/{id}
- Update: PATCH /api/v1/follow-ups/{id}
- Fields: patient_id, doctor_id, title, description, due_at, status, completed_at

## Authorization
- All creation requires verified doctor + active assignment
- All updates require authorization
- Cancel requires doctor or admin role
- Patient can only view own records
- Cross-doctor isolation enforced

## Validation
- Patient assignment verified before creation
- Timestamps validated (timezone-aware)
- Invalid status transitions rejected
- Duration validated (positive integer)
- Due dates validated (future dates)