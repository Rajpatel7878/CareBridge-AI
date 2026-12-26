# Email Verification Design - CareBridge AI

## Overview

This document describes the email verification design for CareBridge AI. Email verification was evaluated against approved Phase 2 and Phase 3 product requirements.

## Decision

**Email verification is DEFERRED** per approved product requirements. The `email_verified` field exists in the User model for future use, but no verification workflow is implemented in Phase 5.

### Rationale

1. `docs/PRODUCT_REQUIREMENTS.md` does not explicitly require email verification in Phase 5
2. The authentication architecture document (`docs/AUTHENTICATION_AND_SECURITY_ARCHITECTURE.md`) specifies "Send a welcome notification after creation" but does not mandate email verification
3. Email verification would introduce additional complexity (email provider, token management, delivery) beyond Phase 5 scope
4. Doctor verification (via admin approval) is the primary trust mechanism for doctor accounts

## Current State

- `User.email_verified` field exists (Boolean, default `False`)
- `UserResponse` schema includes `email_verified` field
- `doctor_profile.verification_status` field exists with values: `"pending"`, `"verified"`, `"rejected"`
- No verification token generation, storage, expiration, or validation workflow

## Future Implementation (If Required)

If email verification becomes required by product policy, implement:

1. **Verification token generation**: Use `secrets.token_urlsafe(32)` (cryptographically secure)
2. **Secure token storage**: Hash token with SHA-256 before storing in database
3. **Expiration**: Set expiration (e.g., 24 hours) on verification token
4. **Single-use validation**: Mark token as used after successful verification
5. **Resend behavior**: Rate-limited resend (e.g., max 3 per hour)
6. **Email delivery abstraction**: Interface for sending verification emails
7. **Development email adapter**: Log verification links to console in development mode (not production logs)
8. **Audit events**: Record `auth.email_verified`, `auth.verification_resent` events

### Security Requirements (Future)

- Never expose verification tokens in production logs
- Use cryptographically secure randomness for token generation
- Hash tokens before database storage
- Enforce single-use (token invalidated after use)
- Rate limit resend attempts
- Generic error responses (don't reveal if email exists)

## Related Fields

| Field | Model | Purpose |
|---|---|---|
| `email_verified` | User | Boolean indicating email has been verified |
| `verification_status` | DoctorProfile | Doctor verification status (pending/verified/rejected) |
| `verified_by` | DoctorProfile | Admin user ID who verified the doctor |
| `verified_at` | DoctorProfile | Timestamp of doctor verification |