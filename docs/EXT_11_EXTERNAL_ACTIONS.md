# EXT-11 External Actions

This document identifies all items requiring human or external-provider action for EXT-11 completion.

## Production Domain Registration

| Action | Responsible Party | Verification Command | Expected Result | Status |
|--------|------------------|---------------------|----------------|--------|
| Register production domain (e.g., carebridge.ai) | Domain owner / admin | `whois carebridge.ai` | Domain registered, ownership verified | PENDING |
| Confirm domain availability | Domain owner | `dig +short carebridge.ai` | A record resolves to production server IP | PENDING |

## DNS A/AAAA Records

| Action | Responsible Party | Verification Command | Expected Result | Status |
|--------|------------------|---------------------|----------------|--------|
| Create A record for production domain | DNS provider admin | `dig +short carebridge.ai` | A record returns production server public IPv4 address | PENDING |
| Create AAAA record (optional) | DNS provider admin | `dig +short carebridge.ai AAAA` | AAAA record returns IPv6 if supported | PENDING |

## DNS Propagation

| Action | Responsible Party | Verification Command | Expected Result | Status |
|--------|------------------|---------------------|----------------|--------|
| Verify DNS propagation | DNS provider / admin | `dig +short carebridge.ai` | Returns the correct IPv4/IPv6 address within 5-30 minutes | PENDING |
| Confirm propagation timeout | DNS provider / admin | `dig +trail carebridge.ai` | Full DNS resolution chain working | PENDING |

## Authorized DNS Provider Access

| Action | Responsible Party | Verification Command | Expected Result | Status |
|--------|------------------|---------------------|----------------|--------|
| Obtain DNS API credentials | DNS provider admin | `aws route53 list-hosted-zones` (or equivalent) | API credentials with dns:record permissions obtained | PENDING |
| Configure DNS-01 challenge (if using) | DNS provider admin | `certbot certonly --dns-route route53` | DNS-01 challenge completes successfully | PENDING |

## ACME Certificate Issuance

| Action | Responsible Party | Verification Command | Expected Result | Status |
|--------|------------------|---------------------|----------------|--------|
| Run Certbot HTTP-01 challenge | System admin | `certbot certonly --webroot -w /var/www/certbot -d carebridge.ai` | Certificate issued for carebridge.ai | PENDING |
| Verify certificate chain | System admin | `openssl s_client -connect carebridge.ai:443 -servername carebridge.ai` | Chain validates, no errors | PENDING |
| Confirm certificate expiry date | System admin | `openssl x509 -in /etc/nginx/certs/fullchain.pem -text -noout | grep "Not After"` | Certificate valid for 90 days from issuance | PENDING |

## Production Server Public IP

| Action | Responsible Party | Verification Command | Expected Result | Status |
|--------|------------------|---------------------|----------------|--------|
| Document production server IP | Sysadmin / ops | `curl ifconfig.me` or `ip addr show` | IP address documented and static | PENDING |
| Ensure IP is fixed or have DNS TTL plan | Sysadmin / ops | — | IP is static or DNS TTL allows reconfiguration | PENDING |

## Firewall and Inbound Port Configuration

| Action | Responsible Party | Verification Command | Expected Result | Status |
|--------|------------------|---------------------|----------------|--------|
| Open port 80 (HTTP) for ACME-01 challenge | Network admin | `nmap -p 80 <public_ip>` | Port 80 open and reachable from internet | PENDING |
| Open port 443 (HTTPS) for production traffic | Network admin | `nmap -p 443 <public_ip>` | Port 443 open and reachable from internet | PENDING |
| Ensure port 8080 (internal nginx) not publicly exposed | Network admin | `nmap -p 8080 <public_ip>` | Port 8080 not open on public interface | VERIFIED (internal only) |
| Confirm no other unnecessary ports open | Network admin | `nmap -sV <public_ip>` | Only ports 80/443 open; all other ports closed | PENDING |

## Authorized Production Deployment Access

| Action | Responsible Party | Verification Command | Expected Result | Status |
|--------|------------------|---------------------|----------------|--------|
| Grant deployment access to production server | DevOps / admin | `ssh user@production_ip` | SSH access with proper keys, audit logged | PENDING |
| Set up deployment pipeline | DevOps / admin | `git status` on production repo | Pipeline can deploy without exposing secrets | PENDING |
| Document emergency contact for TLS issues | Admin / on-call | — | Contact information available for certificate emergencies | PENDING |

## Summary of External Actions

| Status | Count |
|--------|-------|
| VERIFIED | 1 (nginx internal port configuration) |
| PENDING | 18 (all external dependencies) |
| BLOCKED | 0 |

### Critical Path Items

The following external actions must be completed before EXT-11 can be marked VERIFIED:

1. **Production domain registration** — Must own a domain name
2. **DNS A record pointing to production IP** — Must resolve correctly
3. **Port 80 open for ACME-01** — Must be reachable from internet
4. **Certbot certificate issuance** — Must obtain trusted cert
5. **DNS propagation verified** — Must confirm before test runs
6. **Firewall configured for ports 80/443** — Must allow inbound traffic

### Cannot Proceed Without

- Domain name ownership
- Public IP address for production server
- DNS provider access (if using DNS-01) or port 80 access (for HTTP-01)
- Firewall rules allowing inbound 80/443

All locally implementable work (nginx config, docker compose, code changes, documentation) is complete. External actions remain pending.