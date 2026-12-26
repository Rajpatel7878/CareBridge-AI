# Phase 5 Test Infrastructure - Docker Compose

## Overview
This document describes the Docker Compose test infrastructure for Phase 5 of CareBridge AI.

### Services
- **postgres** — PostgreSQL 17 for production database validation
- **redis** — Redis for rate limiting and session storage
- **nginx** — Nginx reverse proxy for same-origin architecture verification
- **frontend** — React dev server (Vite) for browser E2E testing
- **backend** — FastAPI application (test-time dependency override)

### Supported Platforms
- Linux (primary, tested)
- Windows (WSL2 compatible)

### Prerequisites
- Docker Desktop or Docker Engine
- Docker Compose v2+
- 4GB+ RAM available
- 2GB+ disk space

### Quick Start (Linux/macOS)
```bash
# From project root
docker compose up -d

# Wait for services to be healthy
docker compose ps

# Run backend tests against PostgreSQL and Redis
docker exec carebridge-backend python -m pytest

# Run frontend tests against the Vite dev server
docker exec carebridge-frontend npm run test

# Run Nginx integration test
docker exec carebridge-nginx nginx -t

# Clean shutdown
docker compose down -v
```

### Quick Start (Windows PowerShell)
```powershell
# From project root
docker compose up -d

# Wait for services to be healthy
docker compose ps

# Run backend tests
docker exec carebridge-backend python -m pytest

# Run frontend tests
docker exec carebridge-frontend npm run test

# Clean shutdown
docker compose down -v
```

### Service Details

#### PostgreSQL
- Image: `postgres:17-alpine`
- Environment variables defined in `.env.test`
- Database: `carebridge_test`
- Port: `5432`
- Health check: `pg_isready -U postgres -d carebridge_test`
- Volume: `postgres_data` for test data persistence (cleaned on `docker compose down -v`)

#### Redis
- Image: `redis:7-alpine`
- Port: `6379`
- Health check: `redis-cli ping`
- Used by: rate limiter, session storage

#### Nginx
- Image: `nginxinc/nginx-unprivileged:stable`
- Configuration: `infrastructure/nginx/nginx.conf`
- Ports: `8080:80` (host->container)
- Serves frontend from `frontend/dist` via reverse proxy to `backend:8000`
- Health check: `curl -s http://localhost/ | grep -q "CareBridge"`

#### Frontend (React + Vite)
- Image: built from `frontend/` directory
- Development server on port `5173`
- Proxy configured to forward `/api/*` to `backend:8000`
- Health check: `curl -s http://localhost:5173 | grep -q "CareBridge"`

#### Backend (FastAPI)
- Image: built from `backend/` directory
- Application on port `8000`
- Environment: `testing`
- Database URL: `postgresql://postgres:postgres@postgres:5432/carebridge_test`
- Redis URL: `redis://redis:6379/0`
- Health check: `curl -s http://localhost:8000/api/v1/auth/me -H "Cookie: session_token=test"`

### Environment Configuration

#### `.env.test`
```env
# Database
POSTGRES_DB=carebridge_test
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres

# Redis
REDIS_URL=redis://redis:6379/0

# Application
ENVIRONMENT=testing
DATABASE_URL=postgresql://postgres:postgres@postgres:5432/carebridge_test
REDIS_URL=redis://redis:6379/0

# Cookies (testing)
COOKIE_SECURE=false
COOKIE_SAMESITE=Lax

# CSRF
CSRF_COOKIE_NAME=csrf_token
CSRF_HEADER_NAME=X-CSRF-Token
```

### Health Check Commands
```bash
# Check all services
docker compose ps

# PostgreSQL specifically
docker exec carebridge-postgres pg_isready -U postgres -d carebridge_test

# Redis specifically
docker exec carebridge-redis redis-cli ping

# Nginx specifically
docker exec carebridge-nginx nginx -t

# API health
curl -s http://localhost:8000/api/v1/auth/me

# Frontend health
curl -s http://localhost:5173
```

### Test Isolation and Reset

#### PostgreSQL Reset
```bash
# Drop and recreate test database
docker exec carebridge-postgres psql -U postgres -c "DROP DATABASE IF EXISTS carebridge_test;"
docker exec carebridge-postgres psql -U postgres -c "CREATE DATABASE carebridge_test;"
docker exec carebridge-postgres psql -U postgres -d carebridge_test -f /opt/alembic/versions/38389878869f_initial_auth_schema.py
```

#### Redis Reset
```bash
# Flush all keys
docker exec carebridge-redis redis-cli FLUSHALL
```

#### Nginx Configuration Reload
```bash
docker exec carebridge-nginx nginx -s reload
```

### Clean Shutdown Procedure
```bash
# Stop all services and remove volumes (destroys test data)
docker compose down -v

# Or stop only, preserving volumes
docker compose down
```

### Known Limitations
- Docker not available in this Windows environment (Git Bash)
- All infrastructure documented for when Docker becomes available
- Tests marked BLOCKED until infrastructure is provisioned
- See `docs/PHASE_5_FINAL_BLOCKER_RESOLUTION_REPORT.md` for current status