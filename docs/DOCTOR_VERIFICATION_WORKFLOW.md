# Doctor Verification Workflow

- Admin views pending doctors (verification_status=pending).
- Admin opens doctor profile; reviews evidence if available.
- Admin approves verification; status becomes verified, timestamps recorded.
- Admin rejects; status becomes rejected, reason required.
- Doctor self-verification always blocked via backend check.
- All decisions create AuditEvent with actor and metadata.