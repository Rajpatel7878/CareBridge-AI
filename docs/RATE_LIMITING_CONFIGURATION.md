# Rate Limiting Configuration - CareBridge AI

## Overview

This document describes the rate limiting configuration for the CareBridge AI authentication system. The current implementation uses an in-memory per-process rate limiter. Production deployment requires a Redis-backed implementation.

## Current Implementation

### Location
- `backend/app/api/auth.py` — `_login_attempts` dict and `_rate_limit_check` function

### Configuration (Environment Variables)

| Variable | Default | Description |
|---|---|---|
| `AUTH_RATE_LIMIT_ATTEMPTS` | 5 | Maximum login attempts before rate limiting |
| `AUTH_RATE_LIMIT_WINDOW_SECONDS` | 300 | Time window for rate limit counting (seconds) |

### Behavior

- Rate limiting is applied to `POST /api/v1/auth/login` only
- Rate limit is per IP address
- When limit exceeded, returns HTTP 429 Too Many Requests
- Rate limit counter resets after the time window expires
- Rate limit does not weaken authentication — passwords are still verified independently

### Production Requirements

The in-memory rate limiter is **not suitable for multi-instance production** because:

1. Rate limit state is not shared across backend workers/processes
2. Rate limit state is lost on process restart
3. No distributed coordination

### Redis-Backed Implementation (Recommended)

For production multi-instance deployment, implement:

1. **Redis-backed rate limiter** with shared state across workers
2. **Configurable limits** via environment variables
3. **Dependency injection** for clean testability without Redis
4. **Safe handling of Redis unavailability** — production must not silently fall back to in-memory limiter

### Environment Variables (Production)

| Variable | Description |
|---|---|
| `REDIS_URL` | Redis connection URL (e.g., `redis://localhost:6379/0`) |
| `AUTH_RATE_LIMIT_ATTEMPTS` | Maximum login attempts (default: 5) |
| `AUTH_RATE_LIMIT_WINDOW_SECONDS` | Time window in seconds (default: 300) |

### Failure Behavior

- **Local development/testing**: In-memory limiter used (single process)
- **Production with Redis available**: Redis-backed limiter used
- **Production with Redis unavailable**: Must fail safely (no unlimited-login fallback)

### Local Testing Strategy

- Tests use the in-memory rate limiter (single process, single worker)
- Rate limiting tests verify: allowed requests, blocked requests (429), reset/expiry behavior
- Redis integration tests would require a running Redis instance (not available in this environment)

### Security Notes

- Rate limiting is supplementary to authentication — passwords are always verified
- Error messages are generic ("Too many attempts") to avoid account enumeration
- Rate limit state does not contain sensitive data (only IP + timestamp counts)