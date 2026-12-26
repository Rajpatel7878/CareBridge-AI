# Doctor Patient Access Policy - CareBridge AI Phase 9

## Overview
This document defines the access policy for doctors accessing patient data.

## Access Requirements

### Doctor Must Satisfy All Conditions
1. Valid authenticated session
2. Correct doctor role (role == "doctor")
3. Verification status = "verified"
4. Active DoctorPatientAssignment record (status == "active")
5. Patient ownership relationship exists

### Access Flow
1. Authenticate user (session cookie)
2. Verify role == "doctor"
3. Fetch DoctorProfile, verify verification_status == "verified"
4. Fetch DoctorPatientAssignment, verify status == "active"
5. Grant access only if all conditions met

### What Doctors Can Access
- Assigned patient basic profile (name, ID)
- Medical reports for assigned patients
- Report download for assigned patients
- Create reviews for assigned patients' reports
- Create clinical notes for assigned patients
- Create referrals for assigned patients
- Create appointments for assigned patients
- Create follow-ups for assigned patients
- View notifications (own only)

### What Doctors Cannot Access
- Unassigned patients
- Other doctors' patients
- Patient passwords or session info
- Internal administrator data
- Unrelated patient records
- Unverified doctors cannot access patient data

### Cross-Doctor Isolation
- Doctor A cannot access Doctor B's patients
- Must verify active DoctorPatientAssignment record
- Assignment status must be "active"
- Generic errors (403) without leaking record existence

### Consent Enforcement
- Doctor report access requires active assignment
- Future: AI processing requires explicit consent
- Consent checks enforced at API layer
- Patient can withdraw consent at any time

### Error Handling
- 401: Not authenticated
- 403: Not authorized (generic message)
- 404: Not found (only after authorization)
- No data leakage in error messages