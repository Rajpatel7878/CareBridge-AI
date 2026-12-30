# Phase 16 — Medical Document and File Security Review

## File validation

### Extension validation

- **Status**: File extension is not the primary validation mechanism. The system uses MIME type from `file.content_type` and magic-byte signature checks. Original filename is stored but the storage key is a UUID with `.bin` extension, so the original extension is not used for storage or serving.
- **Location**: `backend/app/api/v1/endpoints/reports.py` (`upload_report`); `backend/app/services/storage_service.py` (`generate_storage_key`).
- **Risk**: Low; extension is not relied upon for security decisions.

### MIME validation

- **Config**: `allowed_mime_types` env var, default `application/pdf,image/jpeg,image/png`.
- **Check**: `mime_type = file.content_type or guess_mime_type(file.filename)`; if not in `settings.allowed_mime_types`, returns 400 with "Unsupported file type".
- **Location**: `upload_report` in `reports.py`.
- **Risk**: MIME type is client-supplied and can be spoofed; mitigated by magic-byte check below.

### Magic-byte (file signature) validation

- **Function**: `_validate_file_signature(content, mime_type)` in `reports.py`.
- **Checks**:
  - PDF: `content[:4] == b"%PDF"`.
  - JPEG: `content[:2] == b"\xff\xd8"`.
  - PNG: `content[:8] == b"\x89PNG\r\n\x1a\n"`.
- **Behavior**: Returns False → 400 "Invalid file content".
- **Risk**: Low; prevents MIME spoofing by verifying actual content. Does not check full file integrity or embedded content.

### File size restrictions

- **Config**: `max_upload_size_mb` (default 10 MB).
- **Check**: `content = file.file.read()`; if `len(content) > max_size`, returns 413 "File too large".
- **Empty file**: returns 400 "Empty file".
- **Risk**: Low; prevents oversized uploads. Note: entire file is read into memory before size check; a very large file could exhaust memory before the check. Mitigated by proxy (`client_max_body_size 12m` in nginx config added in Phase 16).

## Filename sanitization

- **Storage key**: `generate_storage_key()` returns `uuid.uuid4().hex + ".bin"`; no user input in the key.
- **Original filename**: stored in `MedicalReport.original_filename` (max 255 chars per model). Not used for storage or serving; used only in metadata and `Content-Disposition` header (URL-encoded).
- **Risk**: Low. Filename is not used to construct filesystem paths.

## UUID-based storage

- **Storage key**: UUID v4 hex (32 hex digits) + `.bin`. 128-bit randomness; guessing is infeasible.
- **Location**: `storage_service.generate_storage_key()`.
- **Risk**: Low.

## Storage outside public frontend directory

- **Config**: `STORAGE_PATH` env var (default `./storage`).
- **Default location**: `backend/storage` or `./storage` relative to working directory.
- **Not served**: Files are not in `frontend/` or any public web root. Access requires `GET /api/v1/reports/{id}/download` with authentication.
- **Risk**: Low.

## Path traversal prevention

- **Storage key**: server-generated; no user input.
- **Phase 16 fix**: `get_file_path` now rejects keys containing `..`, `/`, `\\`, and verifies the resolved path stays inside the storage directory.
- **Location**: `backend/app/services/storage_service.py`.
- **Risk**: Low (defense-in-depth).

## Authenticated download authorization

- **Route**: `GET /api/v1/reports/{report_id}/download`.
- **Checks**:
  - Patient: `report.patient_id == profile.id`.
  - Doctor: verified + active `DoctorPatientAssignment`.
  - Admin: unrestricted.
- **Response**: `X-Content-Type-Options: nosniff` header; `Content-Disposition: attachment; filename="{safe_filename}"` (URL-encoded).
- **Risk**: Low.

## Cross-patient file isolation

- Reports are scoped by `patient_id` FK; download and read routes enforce ownership/assignment.
- No observed cross-patient access in code inspection.
- **Risk**: Low.

## PDF parser and OCR failure handling

- **PDF text extraction**: `pypdf.PdfReader`; encrypted PDFs raise `pdf_encrypted`; empty pages raise `pdf_empty`; unreadable files raise `pdf_unreadable`.
- **OCR**: `pytesseract` + `pypdfium2` (for scanned PDFs); `PIL` (for images). Tesseract must be installed; `_resolve_tesseract_cmd` checks env, PATH, Windows default.
- **Limits**: `extraction_max_pdf_pages` (default 200), `extraction_max_chars` (200000), `ocr_max_pages` (20), `ocr_render_dpi` (200), `ocr_max_image_pixels` (40,000,000), `ocr_timeout_seconds` (30).
- **Error handling**: All exceptions caught; `ExtractionOutcome.success=False` with `error_code` and `failure_reason`. No crash; status recorded as `ocr_failed` or `extraction_failed`.
- **Risk**: Low.

## Image decoding limits

- `_check_image_pixels` rejects images with width*height > `ocr_max_image_pixels` (40M default).
- PIL `Image.open` with `image.load()`; malformed images raise and are caught.
- **Risk**: Low.

## Temporary-file cleanup

- **Storage service**: Files are written to storage path and read directly; no temporary files created in the pipeline (OCR renders pages in memory via pypdfium2 bitmap).
- **No explicit temp cleanup**: No `tempfile` usage observed in document processing; all data flows through memory or storage path.
- **Risk**: Low.

## Malicious document handling

- Malformed PDFs, oversized images, encrypted files, and timeout scenarios are caught and recorded as failures.
- No observed code execution risk from parser inputs (libraries are I/O-bound).
- **Risk**: Low.

## Resource-exhaustion risks

- **Mitigations**: File size limit (10 MB), page limits, character limits, pixel limits, OCR timeout, AI input/output char limits, rate limiting on AI analyze endpoint.
- **Residual risk**: A 10 MB PDF with 200 pages could still consume significant memory during OCR; config limits reduce but do not eliminate this. Docker resource limits not configured in compose.
- **Risk**: Low/Medium.

## Extracted text storage and access controls

- **Storage**: `ReportExtraction.extracted_text` (Text column) in `report_extractions` table.
- **Access**: Same authorization as original report (patient owns, doctor assigned, admin unrestricted).
- **Endpoints**: `GET /api/v1/reports/{id}/processing` returns extracted text with `include_text=True` (patient/doctor/admin per `_get_report_for_read`).
- **AI analysis**: Uses extracted text as input; validated before storage/display.
- **Risk**: Medium (PHI in DB; access controlled). Retention policy not defined.

## Summary of document security findings

| Control | Status | Evidence |
|---------|--------|----------|
| File extension validation | N/A (not relied upon) | Storage uses UUID key |
| MIME validation | Implemented | `allowed_mime_types` check |
| Magic-byte check | Implemented | `_validate_file_signature` |
| File size limit | Implemented | 10 MB default |
| Filename sanitization | Implemented | UUID storage key |
| UUID-based storage | Implemented | `generate_storage_key` |
| Storage outside public web root | Implemented | `STORAGE_PATH` config |
| Path traversal prevention | Implemented (Phase 16) | `get_file_path` containment check |
| Authenticated download authorization | Implemented | Role + ownership checks |
| Cross-patient isolation | Implemented | FK + route checks |
| PDF/OCR failure handling | Implemented | Visible error statuses |
| Image decoding limits | Implemented | Pixel count check |
| Temp-file cleanup | N/A (in-memory) | No temp files created |
| Malicious document handling | Implemented | Caught and recorded |
| Resource-exhaustion mitigation | Partial | Config limits; no Docker limits |
| Extracted text protection | Implemented | Same auth as report |

## Recommendations

1. **Immediate**: Keep file validation and size limits; do not weaken. ✅
2. **Short-term**: Add Docker resource limits (`mem_limit`, `cpus`) to compose; add `client_max_body_size` to nginx (done).
3. **Medium-term**: Implement retention/deletion for extracted text and reports; add file integrity checks (checksum verification on read).
4. **Long-term**: Consider virus/malware scanning for uploaded files; evaluate sandboxed OCR processing.