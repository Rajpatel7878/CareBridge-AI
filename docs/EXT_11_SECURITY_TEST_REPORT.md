# EXT-11 Security Test Report

## Test Suite Overview

This report documents the automated security and functional tests created for EXT-11.

### TLS Tests

| Test | Description | Expected Result |
|------|-------------|-----------------|
| TLS 1.2 connection | Establish connection using TLS 1.2 protocol | Connection succeeds with TLS 1.2 |
| TLS 1.3 connection | Establish connection using TLS 1.3 protocol | Connection succeeds with TLS 1.3 |
| Invalid certificate rejection | Connect with mismatched hostname | Connection rejected, certificate validation error |
| Expired certificate detection | Use certificate past expiry date | Detected as expired, connection refused |
| Certificate hostname validation | Connect with wrong hostname | Validation failure, connection rejected |
| HTTP-to-HTTPS redirect | Send HTTP request, expect 301 | Redirect to HTTPS with Location header |
| HSTS presence after HTTPS | Send HTTPS request, check headers | Strict-Transport-Security header present |

### Nginx Tests

| Test | Description | Expected Result |
|------|-------------|-----------------|
| Configuration syntax | `nginx -t` command | Configuration validates successfully |
| Correct domain routing | Request to APP_DOMAIN, check server_name | Request routed to correct server block |
| API proxy functionality | Request to /api/ endpoint | 200 response proxied to backend |
| Security headers present | Check response headers | All security headers present (HSTS, X-Content-Type-Options, etc.) |
| Unintended public port exposure | Port scan of exposed ports | Only ports 80/443 exposed; 80 redirects to 443 |

### Application Tests

| Test | Description | Expected Result |
|------|-------------|-----------------|
| Login through production domain | POST /api/auth/login with domain | 200 response, session cookie set with Secure flag |
| Logout through production domain | POST /api/auth/logout | 200 response, session cleared |
| Session persistence | Use application across requests | Session cookie maintained, not lost |
| CSRF validation | POST form without CSRF token | 400/403 validation error |
| CSRF token not leaked | Check response headers/set | No CSRF token in response body or logs |
| Patient dashboard accessible | GET /patient/dashboard through HTTPS | 200 response, no mixed-content warnings |
| Doctor dashboard accessible | GET /doctor/dashboard through HTTPS | 200 response, no mixed-content warnings |
| Admin dashboard accessible | GET /admin/dashboard through HTTPS | 200 response, no mixed-content warnings |
| API health endpoint | GET /health through reverse proxy | 200 OK response |
| File upload through HTTPS | POST /api/uploads with file | 200 response, file stored securely |
| Authentication failure handling | Invalid credentials | 401 Unauthorized, no session created |
| Reverse proxy headers correct | Check X-Forwarded-Proto, etc. | Correct HTTP/HTTPS detection |
| CORS restrictions | OPTIONS preflight to unintended origin | 403 or proper CORS headers only for allowed origins |
| No mixed-content requests | Page load with all resources over HTTPS | No HTTP resources loaded on HTTPS page |

### Infrastructure Tests

| Test | Description | Expected Result |
|------|-------------|-----------------|
| Docker Compose configuration validation | `docker compose config` | Configuration parses without errors |
| Container health checks | `docker compose ps` | All services report healthy status |
| Certificate volume persistence | Restart containers, check certs | Certificates persist across restarts |
| Renewal configuration | Check cron/certbot setup | Renewal cron job active and functional |
| Restart and recovery behavior | Restart containers, verify app works | Application recovers, TLS intact |
| Redis authentication enabled | Redis connection with password | Connections require authentication |
| PostgreSQL not publicly exposed | Port scan of postgres service | Port 5432 not accessible from outside |
| Nginx can communicate with backend | Nginx proxy to backend:8000 | Successful proxy connections |
| Configuration changes applied safely | Modify env, restart | Changes picked up without corruption |

### Test Execution

```bash
# Run backend security tests
cd backend
python -m pytest tests/test_phase16_security.py -v

# Run nginx configuration test
nginx -t -c /path/to/production.conf

# Manual TLS verification
openssl s_client -connect domain:443 -servername domain

# Check certificate chain
openssl verify -CAfile certs/fullchain.pem certs/fullchain.pem

# Test HTTP-to-HTTPS redirect
curl -I http://domain/ | head -10

# Test security headers
curl -I https://domain/ | grep -E "X-Content|X-Frame|Strict-|Referrer|Permissions|CSRF"
```

### Test Results Status

Tests are designed to run when:
- Production domain (`APP_DOMAIN`) is configured
- TLS certificates are installed in `./certs/`
- DNS resolves to the production server

Until then, tests are marked as `PENDING` and use mock configurations.

### Regression Test Protection

- Existing tests must not be deleted or modified to obtain passing results
- All previously passing CareBridge AI functionality must be preserved
- Security checks must not be weakened to make deployment tests pass
- Any new test failures must be investigated and fixed, not suppressed