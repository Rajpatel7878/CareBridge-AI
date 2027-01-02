# EXT-11 Certificate Renewal Report

## Renewal Automation

This report documents the automated certificate renewal implementation for EXT-11.

### Cron-Based Renewal

- **Cron Schedule**: `0 2 * * *` — runs daily at 2:00 AM UTC
- **Command**: `certbot renew --quiet && nginx -s reload`
- **Quiet Flag**: Suppresses interactive output, only reports changes
- **Post-Reload**: Nginx gracefully reloads to pick up new certificates

### Cron Job Setup

The renewal cron job is installed by `scripts/setup_certbot.sh`:

```bash
(crontab -l 2>/dev/null; echo "0 2 * * * certbot renew --quiet && nginx -s reload") | crontab -
```

### Renewal Workflow

1. **Certificate Check**: Certbot checks all certificates near expiry (default: 30 days)
2. **Automatic Renewal**: If certificate expires within 30 days, renews it
3. **Reload Nginx**: After successful renewal, sends `nginx -s reload`
4. **Reload Verification**: Nginx validates new configuration before applying
5. **Logging**: Renewal output goes to `/var/log/letsencrypt/letsencrypt.log`

### Post-Renewal Nginx Reload

The `nginx -s reload` signal:
- **Gracefully reloads** configuration
- **Preserves existing connections** until new workers are ready
- **Picks up new certificate files** from `/etc/nginx/certs/`
- **Fails closed** if new configuration is invalid (does not apply bad config)

### Certificate Survival Across Restarts

- **Volume Mount**: `./certs:/etc/nginx/certs:ro` in docker-compose.prod.yml
- **Persistent Storage**: Certificates survive container restart/recreation
- **Read-Only**: Cert directory is read-only after initial setup
- **Backup**: Certificates should be backed up separately from Docker volumes

### Renewal Failure Detection

```bash
# Manual renewal test (dry run)
certbot renew --dry-run

# Check renewal status
certbot status

# View renewal logs
tail -20 /var/log/letsencrypt/letsencrypt.log

# Verify certificate is valid
openssl x509 -in /etc/nginx/certs/fullchain.pem -text -noout | grep "Not After"
```

### Failure Scenarios and Recovery

| Failure Scenario | Detection | Recovery |
|-----------------|-----------|----------|
| DNS-01 propagation failure | Certbot error message | Wait for propagation, re-run renewal |
| Rate limit exceeded | Certbot error (too many requests) | Wait for rate limit window, use existing cert |
| Invalid ACME account key | Certbot error | Re-register account, issue new certificate |
| Port 80 not accessible | Certbot challenge timeout | Ensure port 80 is open, use DNS-01 instead |
| Nginx config invalid after reload | `nginx -t` fails | Fix nginx config, manually reload |
| Certificate file permission issues | Nginx error on startup | Fix permissions: `chmod 600 privkey.pem` |

### Recovery Instructions

If renewal fails and certificates become expired:

1. **Check certificate expiration**:
   ```bash
   openssl x509 -in /etc/nginx/certs/fullchain.pem -text -noout | grep "Not After"
   ```

2. **Renew manually**:
   ```bash
   certbot renew --force-renewal
   ```

3. **Reload nginx**:
   ```bash
   nginx -s reload
   ```

4. **If nginx won't start due to bad SSL config**:
   ```bash
   # Restore previous good certificates
   cp /etc/nginx/certs/fullchain.pem.bak /etc/nginx/certs/fullchain.pem
   cp /etc/nginx/certs/privkey.pem.bak /etc/nginx/certs/privkey.pem
   chmod 600 /etc/nginx/certs/privkey.pem
   nginx -t  # validate configuration
   nginx -s reload
   ```

5. **As last resort, use self-signed for development**:
   ```bash
   TLS_MODE=development docker compose up -d
   ```

### Renewal Logs Without Secrets

- Certbot logs are written to `/var/log/letsencrypt/letsencrypt.log`
- Logs contain renewal status but **no private key material**
- Logs may contain domain names and email addresses (not secrets)
- Logs are rotated by system log rotation (check `/etc/logrotate.d/certbot`)
- **Never** expose certbot logs in public-facing error responses

### Certificate Expiration Monitoring

- **Crontab**: Daily renewal check prevents last-minute expirations
- **Alerting**: Consider adding alerting on renewal failure (email, Slack, etc.)
- **Monitoring Command**: `certbot certificates` lists all certificates and expiry dates
- **Health Check**: Application health endpoint should reflect TLS status

### Fail-Closed Behavior

- **Missing Certificates**: If no valid certificate found and `TLS_MODE=production`, nginx will fail to start with SSL errors
- **Development Mode**: `TLS_MODE=development` auto-generates self-signed cert
- **No Silent Insecure Start**: Application does not start with expired/invalid certs in production
- **Explicit Error**: Clear error messages during `docker compose up` if TLS setup fails