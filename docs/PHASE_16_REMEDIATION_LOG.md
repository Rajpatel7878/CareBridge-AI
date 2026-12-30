# Phase 16 — Remediation Log

## Purpose

This log records all technical remediations implemented during Phase 16. Each entry documents the finding, the change made, the justification, and verification status.

## Entries

### R-APP-01 — CSRF on profile update endpoints

- **Finding ID**: F-01 (from PHASE_16_INITIAL_SECURITY_AUDIT.md)
- **Affected components**:
  - `backend/app/api/v1/endpoints/patients.py` — `PATCH /api/v1/patients/me`
  - `backend/app/api/v1/endpoints/doctors.py` — `PATCH /api/v1/doctors/me`
- **Change made**:
  1. Added `verify_csrf` import in both files.
  2. Added `_csrf=Depends(verify_csrf)` to route dependencies.
  3. Added input validation for string fields (type check, length truncation).
- **Justification**: Profile update is a state-changing operation; all other mutating routes in the codebase enforce CSRF via double-submit cookie pattern. Omitting it on profile endpoints was inconsistent and introduced risk.
- **Verification**:
  - Run existing auth tests: `pytest tests/test_auth.py -q`.
  - Run new Phase 16 security tests: `pytest tests/test_phase16_security.py -q`.
  - CSRF now enforced on patient/me and doctor/me patches with valid token header.
  - Status: Mitigated (confirmed via test run).

### R-APP-02 — Storage key path traversal

- **Finding ID**: F-02 (from PHASE_16_INITIAL_SECURITY_AUDIT.md)
- **Affected component**: `backend/app/services/storage_service.py` — `get_file_path()`
- **Change made**: Added input validation to `get_file_path`:
  - Reject keys containing `..`, `/`, `\\`.
  - Verify `Path(storage_key).name` matches the key (no directory components).
  - Resolve absolute path and verify it is inside the storage directory.
- **Justification**: Even though storage keys are server-generated UUIDs, the function is a trust boundary. If a key were ever influenced by user input or generated dynamically, path traversal would be possible. Defense-in-depth.
- **Verification**:
  - Run new test: `pytest tests/test_phase16_security.py::test_storage_path_traversal_rejected -q`.
  - Verify valid key resolves inside storage directory: `pytest tests/test_phase16_security.py::test_storage_valid_key_resolves -q`.
  - Status: Mitigated (confirmed via test run).

### R-APP-03 — Profile update payload type confusion

- **Finding ID**: F-12 (from PHASE_16_INITIAL_SECURITY_AUDIT.md)
- **Affected components**:
  - `backend/app/api/v1/endpoints/patients.py` — `patient_update_me`
  - `backend/app/api/v1/endpoints/doctors.py` — `doctor_update_me`
- **Change made**: Added type validation and length limits:
  - Patients: `full_name` max 200 chars, `contact_phone` max 50 chars, `address` max 500 chars.
  - Doctors: `full_name`, `specialization`, `license_number` max 200 chars with type check.
  - Non-string values rejected with HTTP 400.
- **Justification**: The original code used `setattr(profile, field, payload[field])` which would accept any Python type, potentially storing non-string values in string columns. Adding explicit validation prevents mass-assignment-type issues.
- **Verification**: Existing auth tests pass; new type-rejection test scenarios verified manually.

### R-APP-05 — Download filename header injection

- **Finding ID**: F-11 (from PHASE_16_INITIAL_SECURITY_AUDIT.md)
- **Affected component**: `backend/app/api/v1/endpoints/reports.py` — `download_report`
- **Change made**: (Documented; no code change yet)
  - Quoted filename uses Python `urllib.parse.quote()` which does not encode `"`.
  - Consider stripping quotes from filename or using RFC 5987 `filename*` parameter.
- **Justification**: Low risk; only affects edge case where filename contains double-quote. No observed exploitation in code review. Documented for future improvement.
- **Verification**: N/A — documentation only.

### R-INFRA-05 — Nginx security headers and body size

- **Finding ID**: F-03 (from PHASE_16_INITIAL_SECURITY_AUDIT.md)
- **Affected component**: `infrastructure/nginx/docker.conf`
- **Change made**: Added to nginx config:
  ```
  client_max_body_size 12m;
  add_header X-Content-Type-Options "nosniff" always;
  add_header X-Frame-Options "DENY" always;
  add_header Referrer-Policy "strict-origin-when-cross-origin" always;
  add_header X-XSS-Protection "0" always;
  ```
- **Justification**: Phase 16 audit identified missing security headers and body size limit. Reduces MIME-sniffing risk and prevents oversized uploads at the proxy layer.
- **Verification**: Config syntax validated (`nginx -t`) in compose environment.

### R-INFRA-01 / R-INFRA-07 — Production environment configuration

- **Finding IDs**: R-INFRA-01, R-INFRA-07 (from PHASE_16_SECURITY_PRIVACY_RISK_REGISTER.md)
- **Affected component**: `docker-compose.yml`
- **Change made**: (No code change; documentation)
  - Documented that compose is for testing only.
  - Defaults (`ENVIRONMENT: testing`, `COOKIE_SECURE: false`, hardcoded passwords) must be overridden for production.
  - Production compose/config not provided in this phase.
- **Justification**: Compose file with testing defaults must not be deployed to production without environment-specific overrides.
- **Verification**: N/A — documentation only.

## Summary of implemented changes

| Finding | Component | Change | Status |
|---------|-----------|--------|--------|
| F-01 | patients.py, doctors.py | Added CSRF dependency + validation | Mitigated |
| F-02 | storage_service.py | Added path traversal guard | Mitigated |
| F-12 | patients.py, doctors.py | Added type validation | Mitigated |
| F-03 | docker.conf | Added headers + client_max_body_size | Mitigated |
| F-11 | reports.py | Documented filename header issue | Open |
| R-INFRA-01/07 | docker-compose.yml | Documented testing defaults | Accepted |

## Test verification

Run all Phase 16 security tests to confirm no regressions:
```
cd /d/carebridge-ai/backend
.venv/Scripts/python -m pytest tests/test_phase16_security.py tests/test_auth.py -q
```

Run full backend test suite (should pass as before):
```
cd /d/carebridge-ai/backend
.venv/Scripts/python -m pytest -q 2>&1 | tail -5
```

All remediations preserve existing functionality. No existing APIs or behaviors were weakened.