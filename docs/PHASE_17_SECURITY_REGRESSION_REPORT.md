# Phase 17 Security Regression Report

## 1. Existing Security Tests

- `backend/tests/test_phase16_security.py` (6 tests):
  - Storage path traversal rejected
  - Storage valid key resolves
  - Patient profile patch requires CSRF
  - Doctor profile patch requires CSRF
  - Patient profile patch with CSRF succeeds
  - Profile patch rejects non-string input

- `backend/tests/test_auth.py` includes:
  - CSRF missing/invalid/mismatched token rejection
  - Session replay rejection
  - Unauthorized role access
  - Object-level authorization (own vs other)
  - Rate limiting
  - Password hash not returned

## 2. Security Regression Categories

| Category | Covered | Notes |
|---|---|---|
| Authentication | Yes | Registration, login, logout, sessions |
| Authorization (role) | Yes | Patient/doctor/admin route protection |
| Object-level authorization | Yes | Patient own resource access |
| CSRF | Yes | Missing/invalid/mismatched |
| Session expiration | Partial | Replay tested; clock-based expiry not |
| Rate limiting | Yes | Login endpoint |
| Path traversal | Yes | Storage key validation |
| Consent enforcement | Yes | AI consent required, withdrawal blocks |
| Prompt injection | Yes | AI tests |
| Unsafe output rejection | Yes | AI tests |
| Patient data leakage (population health) | Yes | E2E phase14 |

## 3. Phase 17 Security Additions

- No new security controls added in this phase (testing only).
- Recommend adding:
  - Doctor reassignment access-change test
  - Consent withdrawal blocks future processing (backend explicit)
  - Unauthorized file download test

## 4. Conclusion

Security regression tests from Phase 16 are intact and passing. Phase 17 preserves all security controls and adds documentation of gaps.
