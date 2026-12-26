# Secure Document Storage - CareBridge AI Phase 8

## Overview
This document describes the secure file storage architecture.

## Storage Design
- Files stored outside public web directory
- Generated UUID-based storage keys
- No user-provided filenames as paths
- Content-Type verified on upload
- File signatures validated (magic bytes)

## Storage Path Configuration
- Environment variable: STORAGE_PATH (default: ./storage)
- Configured in app/core/config.py
- Must exist on server with restricted permissions
- Example: /var/lib/carebridge/storage

## File Access Workflow
1. Patient uploads file → backend generates storage_key, saves to disk
2. Database records: storage_key, original_filename, mime_type, file_size
3. Patient downloads → GET /api/v1/reports/{id}/download
4. Backend checks authorization (patient ownership or doctor assignment)
5. Backend reads file from private storage
6. Backend returns file with Content-Disposition header
7. Browser downloads with safe filename

## Security Controls
### Path Traversal Prevention
- storage_key is UUID v4 hex only (32 alphanumeric chars)
- No directory components allowed
- File path constructed as: {storage_dir}/{storage_key}
- No symlink following

### Filesystem Permissions
- Storage directory not served by web server
- Read/write permissions limited to backend service user
- No execute permissions on uploaded files
- Regular permission audits

### Content-Type Enforcement
- MIME type validated against allowed list
- Magic bytes validated (PDF, JPEG, PNG)
- No arbitrary file execution

### Ownership Enforcement
- Every file has patient_id in database
- Download endpoint checks patient_id matches
- Doctors can access via assignment + consent rules
- Audit logging for all file access

## Production Configuration
1. Set STORAGE_PATH to non-web-accessible directory
2. Set MAX_UPLOAD_SIZE_MB appropriate for use case
3. Set ALLOWED_MIME_TYPES as needed
4. Set up separate storage service if needed (S3, etc.)
5. Configure web server to deny access to storage directory
6. Set up backup for storage directory
7. Monitor storage directory size
8. Set up lifecycle policies for old files

## Development Configuration
1. STORAGE_PATH=./storage (local directory)
2. Ensure ./storage is gitignored
3. Ensure ./storage is in .dockerignore if using Docker
4. Set up cleanup script for test artifacts

## Audit Logging
- File upload recorded in MedicalReport
- File download recorded in audit events
- No raw content logged
- Only metadata (key, size, MIME type, patient_id)