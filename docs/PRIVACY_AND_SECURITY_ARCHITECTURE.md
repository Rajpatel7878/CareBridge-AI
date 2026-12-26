# Privacy and Security Architecture - CareBridge AI

## 1. Purpose

This document defines the privacy and security architecture for CareBridge AI using a threat-oriented approach.

## 2. Threat Model

### Threats
- Authentication bypass.
- Authorization bypass and cross-patient data exposure.
- CSRF attacks.
- XSS attacks.
- SQL injection.
- File upload attacks (malicious files, oversized, wrong type).
- Unauthorized document access.
- Secret leakage.
- Sensitive logging.
- Session theft.
- Dependency vulnerabilities.
- Backup exposure.
- Audit tampering.
- Consent bypass.

## 3. Security Boundaries

- Public internet -> Nginx (TLS termination).
- Nginx -> FastAPI (internal network).
- FastAPI -> PostgreSQL, file storage (internal).
- FastAPI -> Gemini (external HTTPS, minimized data).

## 4. Trust Boundaries

- Browser is untrusted.
- Frontend code is untrusted for security decisions.
- All authorization enforced server-side.
- Database and storage accessible only to backend.

## 5. Sensitive Data Categories

- Authentication credentials.
- Patient profile data (name, DOB, contact, address).
- Medical report content and extracted facts.
- AI explanations (health data).
- Clinical notes and reviews.
- Consent records.
- Audit logs (may reference sensitive targets).

## 6. Encryption Requirements

- TLS in transit for all external traffic (HTTPS).
- Database encryption at rest in production (PostgreSQL TDE or volume encryption).
- File storage encryption at rest.
- Secrets in environment variables or secret manager; never in code.
- Passwords hashed with Argon2id/bcrypt.

## 7. Access-Control Principles

- Least privilege.
- Role-based plus object-level.
- Patient data isolation by default.
- Admins do not automatically get full medical content.
- Deny by default.

## 8. CSRF Protection

See `AUTHENTICATION_AND_SECURITY_ARCHITECTURE.md`.

## 9. XSS Mitigation

- React escapes by default; avoid `dangerouslySetInnerHTML`.
- Content Security Policy headers.
- Sanitize any user-provided content rendered as HTML.

## 10. SQL Injection Mitigation

- Use ORM parameterized queries.
- No string concatenation in queries.
- Validate and allowlist sort/filter fields.

## 11. File Upload Security

- Validate type, size, and signature.
- Store outside web root with generated names.
- Scan for malware where configured.
- Serve via backend with authorization.
- Limit upload rate.

## 12. Unauthorized Document Access

- All file access through authorized endpoints.
- No public URLs.
- Audit access where required.

## 13. Cross-Patient Data Exposure

- Patient-scoped queries.
- Doctor scoped to assignments.
- Tests verify isolation.

## 14. Secret Leakage Prevention

- `.gitignore` excludes `.env`.
- No secrets in code or logs.
- Secret scanning in CI (later).
- Rotate compromised keys; never reuse old Gemini key.

## 15. Sensitive Logging

- No patient identifiers, report content, or secrets in logs.
- Log correlation IDs and status only.

## 16. Session Theft Mitigation

- HttpOnly session cookie.
- Secure and SameSite attributes.
- Short session lifetime.
- Invalidate on password/role change.

## 17. Dependency Vulnerabilities

- Pin dependency versions.
- Run dependency audits in CI.
- Update on security advisories.

## 18. Backup Security

- Encrypted backups.
- Access restricted.
- Tested restore procedures.
- Backups stored separately.

## 19. Audit Integrity

- Append-only audit events.
- No updates or deletes at application level.
- Tamper detection via checksums (future).
- Audit access itself audited.

## 20. Consent Withdrawal

- Withdrawal recorded with timestamp.
- New processing blocked.
- Existing records preserved.
- No implication that withdrawal erases completed processing.

## 21. Data Minimization

- Collect only necessary fields.
- Do not store unnecessary medical information.
- Minimize data sent to AI.

## 22. Retention and Deletion

- Retention periods defined before production (open question).
- Soft delete preferred.
- Deletion auditable.

## 23. Incident-Response Integration Points

- Logging and correlation IDs support investigation.
- Audit events provide accountability.
- Backup/restore for recovery.
- Secret rotation procedures.
- Legal/compliance review before real data use.

## 24. Regulatory Considerations

Applicable Indian data-protection and healthcare requirements are treated as design constraints. This document does not claim legal compliance. Qualified legal and compliance review is required before real patient data is used.

## 25. Implementation Boundary

Phase 3 defines architecture only. Security hardening occurs in Phase 19.
