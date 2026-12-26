# User Roles and Permissions - CareBridge AI

## 1. Patient Role

### Capabilities

- Manage personal profile.
- View own healthcare information.
- Upload medical reports.
- Provide or withdraw applicable processing consent.
- View document-processing status.
- View extracted report information.
- View clearly labelled AI explanations when available.
- View doctor review status.
- View appointments.
- View referrals.
- View follow-ups.
- Receive notifications.
- View relevant activity history.

### Restrictions

- Patients must not access other patients' records.
- Patients must not modify doctor-only review decisions.
- Patients must not modify administrative assignments.
- Patients must not access internal audit records.

## 2. Doctor Role

### Capabilities

- Access authorized assigned patients.
- View permitted patient profiles.
- Review uploaded reports.
- Review extracted information.
- See AI explanations separately from extracted facts.
- Record professional review decisions.
- Record appropriate coordination notes.
- Manage referrals.
- Coordinate appointments.
- Manage follow-ups.
- Review relevant patient workflow history.

### Restrictions

- Doctors must not access patients outside their authorized scope.
- Doctors must not perform unrestricted administrative actions.
- Doctors must not change system-wide permissions.
- Doctors must not modify audit history.

## 3. Administrator Role

### Capabilities

- Manage users.
- Verify doctors.
- Manage doctor assignments.
- Monitor operational workflows.
- View permitted aggregate analytics.
- Review audit events.
- Monitor system operations.

### Restrictions

- Administrator access must follow least-privilege principles.
- Administrators do not automatically receive access to full medical report contents.
- Administrators must not modify audit history.
- Administrators must not bypass consent requirements.

## 4. Permission Matrix

| Feature | Patient | Doctor | Administrator | Restrictions | Audit Requirement |
|---|---|---|---|---|---|
| Personal profile | Read and update own | Read authorized patients | Manage users | No cross-patient access | Profile changes audited |
| Report upload | Create own | Read authorized | Operational visibility only | No upload for others | Upload event audited |
| Consent | Create and withdraw own | Read status | Read status where permitted | Withdrawal restricts processing | Consent events audited |
| Document processing status | Read own | Read authorized | Monitor aggregates | No result access beyond permission | Processing events audited |
| Extracted facts | Read own | Read authorized | Limited operational view | No diagnosis claims | Access audited |
| AI explanation | Read own, clearly labelled | Read authorized, separate from facts | Limited operational view | Must show uncertainty | Access audited |
| Doctor review decision | Read status | Create and update authorized | Read aggregates | Patient cannot modify | Review events audited |
| Referral | Read own | Create and update authorized | Monitor aggregates | Authorized scope only | Referral events audited |
| Appointment | Read own | Create and update authorized | Monitor aggregates | Authorized scope only | Appointment events audited |
| Follow-up | Read own | Create and update authorized | Monitor aggregates | Authorized scope only | Follow-up events audited |
| Operational priority | Read own status if shown | Read and override with reason | Monitor aggregates | Override reason mandatory | Override events audited |
| User management | No access | No access | Manage within policy | Least privilege | Admin actions audited |
| Doctor verification | No access | No access | Verify doctors | Evidence required | Verification audited |
| Patient assignment | No access | Read assigned scope | Create and update | Validation required | Assignment events audited |
| Audit events | No access | Limited patient history | Review permitted events | No silent edits | Audit access audited |
| Population analytics | No access | Limited operational view | Aggregate view | Minimize PII | Analytics access audited |
| Language preference | Update own | Update own | Manage defaults | No effect on records | Preference changes audited if stored |
