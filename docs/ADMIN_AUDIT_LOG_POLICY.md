# Admin Audit Log Policy

- Audit records are read-only through admin interface.
- Admin cannot modify or delete audit events.
- Sensitive operations (user status, doctor verification, assignment create/deactivate) create audit events.
- Audit records do not contain passwords, session tokens, or API secrets.
- Audit records include actor_id, actor_role, action, target_type, target_id, outcome, timestamp.