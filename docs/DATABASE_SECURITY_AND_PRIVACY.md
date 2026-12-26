# Database Security and Privacy - CareBridge AI

## Overview
This document describes database security and privacy principles for CareBridge AI.

### Sensitive Data Handling

#### Passwords
- Stored as Argon2id hashes only
- Never stored in plaintext
- Never returned in API responses
- Hashing parameters: time_cost=2, memory_cost=65536, parallelism=2

#### Session Tokens
- Raw tokens never stored (only SHA-256 hash)
- HttpOnly cookie prevents JavaScript access
- Tokens invalidated on logout

#### CSRF Tokens
- Stored as SHA-256 hash in session record
- Raw token in readable cookie (by design for double-submit)

#### Medical Data
- File content stored in private backend storage, not database
- Database stores only file metadata and extracted text
- Patient data isolated by patient_id in all queries
- No cross-patient data access without authorization

#### Audit Events
- Append-only (no updates or deletes at application level)
- No passwords, session tokens, or API keys logged
- Metadata contains references, not raw medical data
- Retained per legal/audit policy

### Deletion and Retention

| Entity | Deletion Policy | Retention |
|---|---|---|
| User | Soft delete preferred | Account lifecycle |
| PatientProfile | Cascade from user | Per health data policy |
| DoctorProfile | Cascade from user | Professional record retention |
| SessionRecord | Expired sessions purged | 7 days after expiration |
| MedicalReport | Soft delete preferred | Per document retention policy |
| ConsentRecord | Never deleted | Legal retention |
| AuditEvent | Never deleted | Legal/audit retention |
| DoctorPatientAssignment | History preserved | Indefinite |
| Notification | Deleted after read + 30 days | Per notification policy |

### Security Controls

1. **Parameterized queries**: SQLAlchemy ORM uses parameterized queries by default
2. **Foreign key enforcement**: Enabled at database level
3. **Input validation**: Pydantic schemas validate all input
4. **Role-based access**: require_roles dependency enforces RBAC
5. **Object-level authorization**: Service layer checks ownership
6. **Audit logging**: All security-relevant actions logged
7. **No sensitive data in logs**: Passwords, tokens, API keys excluded

### Privacy Principles

1. **Data minimization**: Only store necessary data
2. **Purpose limitation**: Data used only for stated purposes
3. **Access control**: Least privilege for all roles
4. **Patient isolation**: No cross-patient data access
5. **Consent tracking**: Explicit consent for AI processing
6. **Audit trail**: All access and changes logged

### Limitations

- No encryption at rest (relies on infrastructure)
- No row-level security (application-level enforcement)
- No data anonymization tools (future enhancement)
- Legal compliance not claimed (requires legal review)