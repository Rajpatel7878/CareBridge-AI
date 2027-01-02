# EXT-11 TLS Implementation Report

## Implementation Summary

This report documents the TLS implementation for EXT-11 (Trusted TLS and Production Domain) in the CareBridge AI repository.

### TLS Configuration

- **TLS Mode**: Environment-driven via `TLS_MODE` environment variable
  - `development`: Self-signed certificate for local development
  - `production`: Let's Encrypt trusted certificate via Certbot

- **TLS Protocols**: TLS 1.2 and TLS 1.3 only
  - `ssl_protocols TLSv1.2 TLSv1.3;` — enforced in production.conf

- **Cipher Suites**: ECDHE/ECDSA and ECDHE/RSA with GCM/CHACHA20
  ```
  ECDHE-ECDSA-AES128-GCM-SHA256:
  ECDHE-RSA-AES128-GCM-SHA256:
  ECDHE-ECDSA-AES256-GCM-SHA384:
  ECDHE-RSA-AES256-GCM-SHA384:
  ECDHE-ECDSA-CHACHA20-POLY1305:
  ECDHE-RSA-CHACHA20-POLY1305:
  ```
  - `ssl_prefer_server_ciphers on;` — server chooses cipher order

- **Session Management**:
  - `ssl_session_cache shared:SSL:10m;` — shared cache across workers
  - `ssl_session_timeout 1d;` — long timeout for performance
  - `ssl_session_tickets off;` — prevents session ticket key exposure

- **Certificate Paths**: Environment-driven via `TLS_CERT_PATH` and `TLS_KEY_PATH`
  - Mounted read-only at `/etc/nginx/certs/`
  - `fullchain.pem` — certificate chain (public)
  - `privkey.pem` — private key (mode 0600, never committed)

### HTTP-to-HTTPS Redirection

- **Port 8080** — HTTP listener with redirect to HTTPS
- **ACME Challenge**: `/.well-known/acme-challenge/` path exempted from redirect
- **Redirect Logic**:
  ```
  if $http_x_forwarded_proto = http {
      return 301 https://$host$request_uri;
  }
  return 301 https://$host$request_uri;
  ```
- **X-Forwarded-Proto**: Checked to correctly detect behind proxy

### HSTS Configuration

- **Header**: `Strict-Transport-Security "max-age=31536000; includeSubDomains; preload"`
- **Deployed**: Always sent on all HTTPS responses
- **Condition**: Only enabled after HTTPS verification is confirmed
- **Preload**: Included for browser HSTS preload list inclusion

### Security Headers (sent on all responses including errors)

| Header | Value | Purpose |
|--------|-------|---------|
| X-Content-Type-Options | "nosniff" | Prevent MIME-type sniffing |
| X-Frame-Options | "DENY" | Prevent clickjacking |
| Referrer-Policy | "strict-origin-when-cross-origin" | Control referrer leakage |
| Permissions-Policy | "camera=(), microphone=(), geolocation=()" | Disable APIs |
| X-XSS-Protection | "0" | Disable legacy XSS auditor |
| Content-Security-Policy | "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'" | Restrict resource loading |

### Private Key Protection

- **File Permissions**: `privkey.pem` mode 0600 (owner read/write only)
- **Docker Volume**: Mounted read-only: `./certs:/etc/nginx/certs:ro`
- **Never Committed**: `.gitignore` excludes `certs/` directory
- **No Log Exposure**: `server_tokens off;` prevents version leakage
- **Key Not in Source**: Private key paths are environment-driven, never hardcoded in Dockerfile

### Certificate Lifecycle

1. **Initial issuance**: `certbot certonly --webroot` with APP_DOMAIN and ACME_EMAIL
2. **Certificate renewal**: Automatic via cron (`0 2 * * * certbot renew --quiet`)
3. **Post-renewal reload**: `nginx -s reload` after successful certbot renew
4. **Certificate survival**: Certificates persist across container restarts via volume mount
5. **Failure detection**: Certbot exit codes monitored; nginx reload only on success

### Development Mode

- `TLS_MODE=development` uses self-signed certificate
- Certificates generated via `openssl req -x509`
- Expires in 365 days, regenerates on container restart
- Clearly documented as development-only, not for production use

### Fail-Closed Behavior

- **Production**: When `TLS_MODE=production` and required cert configuration is missing, nginx will fail to start with SSL errors
- **Development**: Self-signed certificate auto-generated if missing
- **No Mixed TLS**: Application does not start in inconsistent TLS state