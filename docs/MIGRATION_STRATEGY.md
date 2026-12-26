# Migration Strategy - CareBridge AI

## Overview
This document describes the Alembic migration strategy for CareBridge AI.

### Current Migration History

1. `38389878869f` - Initial auth schema (Phase 5)
   - Creates: users, audit_events, doctor_profiles, patient_profiles, sessions
   - Indexes: email, role, status, token_hash, user_id

2. `c6c40bdf8b4e` - Phase 6 database architecture
   - Creates: doctor_patient_assignments, medical_reports, consent_records, document_processing_records, report_extractions, ai_analysis_records, doctor_reviews, clinical_notes, referrals, appointments, follow_ups, notifications, operational_priority_assessments
   - Indexes: all foreign keys, status fields, date fields
   - Foreign keys: all relationships with appropriate cascade rules

### Fresh Database Setup

```bash
cd backend
rm -f carebridge.db  # Remove existing SQLite DB (dev only)
.venv/Scripts/alembic upgrade head
```

### Existing Database Upgrade

```bash
cd backend
.venv/Scripts/alembic upgrade head
```

### Alembic Revision Workflow

```bash
# Generate migration from model changes
.venv/Scripts/alembic revision --autogenerate -m "description"

# Review generated migration before applying
# Edit alembic/versions/<rev>_description.py if needed

# Apply migration
.venv/Scripts/alembic upgrade head

# Check current revision
.venv/Scripts/alembic current

# View migration history
.venv/Scripts/alembic history
```

### Rollback Strategy

```bash
# Downgrade one revision
.venv/Scripts/alembic downgrade -1

# Downgrade to specific revision
.venv/Scripts/alembic downgrade 38389878869f

# Downgrade to base (empty database)
.venv/Scripts/alembic downgrade base
```

### Backup Requirements

- Always backup production database before migration
- Test migration on staging environment first
- Use transactional DDL where supported (PostgreSQL)
- SQLite does not support transactional DDL

### PostgreSQL-Specific Notes

- PostgreSQL supports transactional DDL
- Use `CREATE INDEX CONCURRENTLY` for large tables
- Test migrations on production-like data volumes
- Foreign key constraints enforced by default
- JSON type maps to native JSONB

### Irreversible Operations

- Data deletion in downgrade operations
- Column type changes that lose precision
- Dropping tables with data

### Data Preservation

- Phase 5 migration creates auth tables
- Phase 6 migration adds new tables without modifying existing ones
- No existing data is lost during upgrade
- Downgrade removes Phase 6 tables but preserves Phase 5 data