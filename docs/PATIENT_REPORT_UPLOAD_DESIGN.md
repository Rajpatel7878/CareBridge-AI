# Patient Report Upload Design - CareBridge AI Phase 8

## Overview
This document describes the secure medical report upload workflow.

## Upload Flow
1. Patient selects file via FileUpload component
2. Frontend validates file extension and size
3. Patient confirms submission
4. Frontend sends multipart POST to /api/v1/reports/upload
5. Backend validates:
   - Session authentication
   - CSRF token
   - Patient role
   - File presence
   - File size (max 10MB)
   - MIME type (PDF, JPEG, PNG)
   - File signature (magic bytes)
6. Backend generates UUID storage key
7. Backend saves file to private storage directory
8. Backend creates MedicalReport database record
9. Backend returns report metadata
10. Frontend refreshes report list

## Supported File Formats
- PDF (application/pdf) - magic bytes: %PDF
- JPEG (image/jpeg) - magic bytes: FF D8
- PNG (image/png) - magic bytes: 89 50 4E 47

## File Size Limit
- Default: 10MB (configurable via MAX_UPLOAD_SIZE_MB)
- Enforced on backend (client-side check is advisory)

## Validation Layers
1. Frontend: extension check, size check
2. Backend: session, CSRF, role, file presence, size, MIME type, magic bytes
3. Storage: UUID key, no user-provided paths

## Error Handling
- 400: Missing file, empty file, unsupported type, invalid signature
- 401: Not authenticated
- 403: Not patient role, CSRF failure
- 413: File too large
- 500: Storage failure

## Database Record
MedicalReport stores:
- patient_id (FK to patient_profiles)
- uploaded_by (FK to users)
- original_filename (metadata only)
- storage_key (UUID-based, private)
- mime_type
- file_size
- file_hash (SHA-256)
- document_type
- description
- upload_status (default: uploaded)
- review_status (default: pending)
- uploaded_at (timestamp)