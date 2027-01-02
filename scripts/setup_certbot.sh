#!/bin/bash
# EXT-11: Certbot ACME certificate setup and renewal for CareBridge AI
# This script initializes Let's Encrypt certificates and sets up automatic renewal.

set -e

# Configuration
APP_DOMAIN="${APP_DOMAIN:-}"
ACME_EMAIL="${ACME_EMAIL:-}"
NGINX_CONF="./infrastructure/nginx/production.conf"
CERTS_DIR="./certs"
CERTBOT_WEBROOT="./certbot-webroot"

echo "=== EXT-11 Certbot Setup ==="
echo "APP_DOMAIN: $APP_DOMAIN"
echo "ACME_EMAIL: $ACME_EMAIL"

# Validate domain if provided
if [ -n "$APP_DOMAIN" ]; then
    if ! echo "$APP_DOMAIN" | grep -qE '^[a-zA-Z0-9]([a-zA-Z0-9-]*[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9-]*[a-zA-Z0-9])?)+$'; then
        echo "ERROR: Invalid domain format: $APP_DOMAIN"
        exit 1
    fi
    echo "Domain format validated: $APP_DOMAIN"
fi

# Development mode check
if [ "${TLS_MODE:-development}" = "development" ]; then
    echo "TLS_MODE is development - skipping certificate issuance"
    echo "Using self-signed certificate for development only"
    mkdir -p "$CERTS_DIR"
    if [ ! -f "$CERTS_DIR/fullchain.pem" ] || [ ! -f "$CERTS_DIR/privkey.pem" ]; then
        echo "Generating self-signed certificate for development..."
        openssl req -x509 -newkey rsa:2048 -keyout "$CERTS_DIR/privkey.pem" \
            -out "$CERTS_DIR/fullchain.pem" -days 365 -nodes \
            -subj "/CN=localhost"
        chmod 600 "$CERTS_DIR/privkey.pem"
        echo "Self-signed certificate generated for development mode"
    else
        echo "Development certificates already exist"
    fi
    exit 0
fi

# Production mode - require domain and email
if [ -z "$APP_DOMAIN" ]; then
    echo "ERROR: APP_DOMAIN is required for production TLS mode"
    echo "Set APP_DOMAIN and ACME_EMAIL environment variables"
    exit 1
fi

if [ -z "$ACME_EMAIL" ]; then
    echo "ERROR: ACME_EMAIL is required for Let's Encrypt registration"
    exit 1
fi

echo "Setting up production TLS with Let's Encrypt for $APP_DOMAIN"

# Create webroot directory for ACME-01 challenge
mkdir -p "$CERTBOT_WEBROOT"
chmod 755 "$CERTBOT_WEBROOT"

# Install Certbot if not already installed
if ! command -v certbot &> /dev/null; then
    echo "Installing Certbot..."
    if command -v apt-get &> /dev/null; then
        apt-get update && apt-get install -y certbot python3-certbot-nginx
    elif command -v dnf &> /dev/null; then
        dnf install -y certbot python3-certbot-nginx
    elif command -v apk &> /dev/null; then
        apk add certbot python3-certbot-nginx
    else
        echo "ERROR: Could not determine package manager to install Certbot"
        exit 1
    fi
fi

# Run Certbot to obtain certificate (standalone mode for initial issuance)
# This will prompt for the user's email and agree to terms
echo "Running Certbot initial certificate issuance..."
certbot certonly --webroot \
    --webroot-path="$CERTBOT_WEBROOT" \
    -d "$APP_DOMAIN" \
    --email "$ACME_EMAIL" \
    --agree-tos \
    --non-interactive \
    || {
        echo "ERROR: Certbot initial issuance failed"
        exit 1
    }

# Copy certificates to the nginx certs directory
echo "Copying certificates to nginx directory..."
mkdir -p "$CERTS_DIR"
cp "/etc/letsencrypt/live/$APP_DOMAIN/fullchain.pem" "$CERTS_DIR/fullchain.pem"
cp "/etc/letsencrypt/live/$APP_DOMAIN/privkey.pem" "$CERTS_DIR/privkey.pem"
chmod 600 "$CERTS_DIR/privkey.pem"

echo "Certificates installed successfully"
echo "Certificate paths:"
echo "  Full chain: $CERTS_DIR/fullchain.pem"
echo "  Private key: $CERTS_DIR/privkey.pem"

# Set up automatic renewal cron job
echo "Setting up Certbot renewal cron job..."
(crontab -l 2>/dev/null; echo "0 2 * * * certbot renew --quiet && nginx -s reload") | crontab -

echo "=== EXT-11 Certbot Setup Complete ==="
echo "Production TLS is now configured for $APP_DOMAIN"
echo "Renewal will run automatically daily at 2:00 AM"
echo "Certificate files are at: $CERTS_DIR/"
echo "Webroot for ACME-01 challenges: $CERTBOT_WEBROOT"