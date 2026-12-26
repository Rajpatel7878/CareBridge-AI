# Session Management Design - CareBridge AI

## Strategy

Server-side sessions stored in database with opaque session identifier in HttpOnly cookie. No tokens stored in browser storage.

## Session Identifier

- Generated using `secrets.token_urlsafe(32)` on server (cryptographically secure, 256 bits entropy)
- Set as `session_token` cookie (HttpOnly, Secure in production, SameSite=Lax, Path=/)
- Server-side record stores: hashed token, user_id, creation timestamps, expiration, revocation status
- Raw identifier never stored in database; only `sha256` hash of token

## Session Lifecycle

| Phase | Duration | Behavior |
|---|---|---|
| Absolute | 8 hours (configurable) | Session expires at `created_at + 8h` regardless of activity |
| Idle | 30 minutes (configurable) | Session revoked if no activity for 30 minutes |
| Login | — | New session created; previous session invalidated (session rotation) |
| Logout | — | Server-side revocation; cookies cleared |

## Session Record Fields

| Field | Type | Description |
|---|---|---|
| id | int | Auto-increment primary key |
| user_id | string (36) | FK to users.id, CASCADE delete |
| token_hash | string (64) | SHA-256 of raw session token; unique index |
| csrf_token_hash | string (64) | SHA-256 of CSRF cookie value; bound to session |
| created_at | datetime (tz) | UTC creation time |
| last_activity_at | datetime (tz) | Updated on each authenticated request |
| expires_at | datetime (tz) | `created_at + session_absolute_timeout_hours` |
| revoked_at | datetime (tz) | NULL if active; set on logout/invalidation |
| ip_address | string (45) | Optional; last seen IP |
| user_agent | string (500) | Optional; last seen user agent |

## Session Validation Flow

1. Browser sends `session_token` cookie (HttpOnly, not exposed to JS)
2. Backend extracts cookie, computes `sha256`, looks up session record
3. Checks: record exists, not revoked, not expired, idle timeout not exceeded
4. On success: update `last_activity_at` (sliding renewal), return user identity
5. On failure: 401 Unauthorized; clear cookies

## Session Rotation

- On login and on role/privilege changes: new session record created
- Previous session's `revoked_at` set to timestamp
- Ensures force logout on password change or role change

## Concurrent Session Policy

- One active session per user (simplest for Phase 5)
- On new login, previous session revoked
- Future: allow N concurrent sessions with per-session revocation

## Account Deactivation Behavior

- Inactive accounts (`status = "inactive"`) cannot login
- Existing sessions remain valid until expiration or logout
- On next login attempt: rejected

## Revocation Behavior

- Logout: sets `revoked_at`, clears both session and CSRF cookies
- Password change: rotates session (new session, old revoked)
- Role change: rotates session
- Admin can revoke user sessions (future)

## Secure Cookie Settings

| Setting | Development | Production |
|---|---|---|
| HttpOnly | true | true |
| Secure | false (HTTP) | true (HTTPS) |
| SameSite | Lax | Lax |
| Path | / | / |
| Domain | not set | not set (host-only) |
| Expiration | session (browser close) | `max-age=8h` via server-set-cookie |

## Session Refresh (Sliding Expiration)

- On each authenticated request: `last_activity_at` updated to now
- Absolute expiration (`expires_at`) unchanged — user can be forced logout by shortening window
- Idle timeout reset on activity

## PostgreSQL Compatibility

- Session table uses UUID-compatible `String(36)` PK for cross-dialect portability
- `created_at`, `expires_at`, `last_activity_at`, `revoked_at` stored as `TIMESTAMPTZ`
- SQLite uses `DATETIME`; both are UTC-aware in application code