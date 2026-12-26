# Patient-Doctor Assignment Workflow

- Admin creates assignment: validates patient and doctor exist, doctor verified, accounts active.
- Duplicate active assignments blocked (409).
- Admin deactivates assignment; status becomes inactive; audit event created.
- Inactive assignments deny doctor access immediately.
- History preserved (old records retained).