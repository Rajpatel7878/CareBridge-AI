# Document Storage and OCR Architecture - CareBridge AI

## 1. Purpose

This document defines how medical documents are stored and processed, including upload, validation, private storage, OCR, and failure handling.

## 2. Supported Document Types

- PDF (readable).
- Scanned PDF.
- JPG, JPEG, PNG images.

## 3. Workflow

```
Patient Upload
  |
  v
Authentication and Permission Check
  |
  v
Consent Verification (where required)
  |
  v
File Validation
  |
  v
Private Document Storage
  |
  v
Document Processing Queue
  |
  v
PDF Extraction / OCR
  |
  v
Extraction Validation
  |
  v
Processing Status and Audit Event
```

## 4. Maximum File Size

- Proposed default: 10 MB per file.
- Configurable via environment variable `MAX_UPLOAD_SIZE_MB`.
- Final value subject to stakeholder decision.
- Reject with clear message if exceeded.

## 5. Allowed MIME Types

- `application/pdf`
- `image/jpeg`
- `image/png`

## 6. File Signature Validation

- Validate magic bytes, not just extension.
- Use python-magic where available; fall back to extension + content-type check.
- Reject mismatched extension/MIME.

## 7. Malware-Scanning Integration Point

- A scanning step is defined after upload and before processing.
- Integration point: ClamAV (self-hosted) or a cloud scanning service.
- In development with synthetic files, scanning may be disabled via config.
- Failed scan quarantines the file and blocks processing.

## 8. Private Storage Approach

- Store files outside the web root on a persistent volume.
- Access only through backend authorization.
- No public URLs or direct links.
- Use a storage abstraction to allow future migration to object storage (S3-compatible).

## 9. File Naming

- Generate a UUID-based storage key; never use original filename as path.
- Preserve original filename in metadata only.
- Include patient/report reference in metadata, not in path.

## 10. Access Control

- Download endpoint requires authentication and authorization.
- Patient: own reports only.
- Doctor: assigned patients' reports only.
- Admin: operational visibility only; not automatic full content access.
- Log access events where required.

## 11. Retention and Deletion

- Retention period TBD by stakeholders and legal review.
- Prefer soft delete; keep file until retention expires.
- Deletion requests must be auditable.
- Consent withdrawal blocks new processing but does not delete existing records.

## 12. Processing Failures

- OCR failure sets status to `ocr_failed` and records failure reason.
- Empty extraction is recorded as a distinct state, not success.
- AI failure sets status to `ai_unavailable`.
- All failures are visible to authorized users.

## 13. Retry Behavior

- Transient failures (service timeouts) retried with exponential backoff.
- Permanent failures (corrupt file, unsupported format) are not retried.
- Retry count and backoff configurable.
- Manual retry allowed by authorized users.

## 14. OCR Quality and Limitations

- Tesseract accuracy depends on scan quality, resolution, and language.
- Hindi OCR requires language data packs.
- Handwritten text is not supported.
- Low-quality scans may produce poor results; manual review required.
- OCR output must be labelled as extracted, not verified.

## 15. Implementation Boundary

Phase 3 defines architecture only. Upload and OCR implementation occurs in Phases 6 and 8.
