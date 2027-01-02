# EXT-11 DNS Configuration Guide

## Production Domain Setup

This guide documents the DNS configuration required for EXT-11 production deployment.

### Required DNS Records

| Record Type | Hostname | Value | Purpose |
|-------------|----------|-------|---------|
| A | `carebridge.ai` (or your domain) | `<public_ip>` | Primary A record |
| AAAA | `carebridge.ai` | `<ipv6_address>` | IPv6 support (optional) |
| CNAME | `www.carebridge.ai` | `carebridge.ai` | WWW alias (optional) |
| TXT | `_acme-challenge.carebridge.ai` | `<certbot_verification_token>` | Let's Encrypt DNS-01 challenge (if using DNS-01) |
| MX | `carebridge.ai` | `mail.carebridge.ai` | Mail server (if email hosting) |

### ACME-01 vs DNS-01 Challenge

#### HTTP-01 (Default, Simpler)
- Requires port 80 accessible from the internet
- Certbot places verification files at `/.well-known/acme-challenge/`
- DNS not required for certificate issuance
- **Prerequisite**: Your server's public IP must be reachable on port 80

#### DNS-01 (Alternative, More Secure)
- No port 80 requirement
- Uses DNS TXT record for domain verification
- Better for domains behind CG-NAT or without port 80 access
- **Prerequisite**: Authorized access to DNS provider API

### Recommended Approach: HTTP-01

For CareBridge AI, HTTP-01 is recommended because:
1. Nginx already has ACME challenge path configured in production.conf
2. Simpler setup and troubleshooting
3. No DNS provider credentials needed in application
4. Certbot webroot mode works with existing nginx configuration

### DNS Propagation

- **Typical propagation time**: 1-30 minutes (can be up to 48 hours for some TLDs)
- **Verification command**: `dig +short carebridge.ai`
- **Propagation check**: Verify A record resolves to your server's public IP

### Authorized DNS Provider Access (if using DNS-01)

If you choose DNS-01 instead:

1. Obtain API credentials from your DNS provider (e.g., Route53, Cloudflare, Google Domains)
2. Ensure the service account has `dns:record` create/delete permissions
3. Store credentials securely — never in source code or committed .env files
4. Use environment variables or secret manager for DNS API keys

### Verification Commands

```bash
# Check A record resolution
dig +short carebridge.ai

# Verify SSL certificate chain
openssl s_client -connect carebridge.ai:443 -servername carebridge.ai

# Check certificate expiration
openssl x509 -in /etc/nginx/certs/fullchain.pem -text -noout | grep "Not After"

# Test HTTP-to-HTTPS redirect
curl -I http://carebridge.ai/ | head -5

# Verify HSTS header
curl -I https://carebridge.ai/ | grep -i "strict-transport"

# Validate certificate hostname
openssl verify -CAfile /etc/nginx/certs/fullchain.pem /etc/nginx/certs/fullchain.pem
```

### Domain Verification Checklist

- [ ] A record points to production server public IP
- [ ] Port 80 is open and reachable from the internet (for HTTP-01)
- [ ] Port 443 is open and reachable from the internet (for HTTPS)
- [ ] DNS propagation confirmed via `dig`
- [ ] Firewall allows inbound on ports 80 and 443
- [ ] No conflicting SSL certificates from previous installations
- [ ] ACME email address is valid and monitored (Let's Encount sends expiry notices)
- [ ] Server hostname matches certificate SAN (Subject Alternative Names)

### CareBridge AI Specific Configuration

In `docker-compose.prod.yml`, the nginx service mounts:
- `./certs:/etc/nginx/certs:ro` — production certificates (read-only)
- `./certbot-webroot:/var/www/certbot:ro` — ACME-01 challenge directory

In `production.conf`, the HTTP server block:
- Listens on port 8080
- Serves ACME challenges from `/var/www/certbot`
- Redirects all other HTTP traffic to HTTPS

### External Actions Required

See `docs/EXT_11_EXTERNAL_ACTIONS.md` for the complete list of external dependencies and responsible parties.

### Placeholder Behavior

If `APP_DOMAIN` is not set:
- Nginx uses `server_name _;` (wildcard, matches any host)
- HTTP-to-HTTPS redirect still applies
- TLS certificates are not issued (development mode default)
- External domain verification marked as `PENDING`
- Application runs without production TLS until domain is configured