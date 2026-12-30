# Document Processing Security (Phase 11)

## 1. Original file preservation

- Uploaded bytes are saved once with `storage_service.save_uploaded_file`.
- Extraction reads stored bytes with `storage_service.read_file`.
- No extraction or OCR function writes to, moves, renames, or deletes the
  original file.
- Test evidence: upload of a scanned PDF, OCR extraction, then download returned
  bytes identical to the uploaded fixture (`test_upload_scan_persists_ocr_status_and_keeps_original`).

## 2. Storage safety

- Storage keys are generated as UUID4 hex plus `.bin`; user filenames are not used
  as storage paths.
- File paths are built under the configured `STORAGE_PATH`.
- The original filename is stored as metadata and quoted for download disposition.

## 3. Upload validation

- Empty files are rejected with 400.
- Files above `MAX_UPLOAD_SIZE_MB` are rejected with 413.
- MIME type must be in `ALLOWED_MIME_TYPES`.
- Magic bytes are checked for PDF, JPEG, and PNG.
- Invalid file content is never stored before these checks.

## 4. Access control

Read access to processing status and extracted text (`GET /reports/{id}/processing`):

- Patient: only the owner (`report.patient_id == own patient profile id`).
- Doctor: only if verified and actively assigned to the report's patient.
- Admin: denied for extraction/AI content by least-privilege policy.
- Other roles / unauthenticated: denied.

Re-extraction (`POST /reports/{id}/processing/extract`): owning patient only,
with CSRF verification.

Download access remains in the existing reports endpoint: owner patient, verified
assigned doctor, or admin. Extracted text is only returned by the processing
endpoints above.

## 5. Extracted text handling

- Extracted text is stored in `report_extractions.extracted_text`.
- AI processing uses only `ReportExtraction.extracted_text` as source text.
- Audit events for processing store method, page count, status, and error code;
  they do not store extracted text or file bytes.
- API responses include the label `Machine-extracted text — may contain OCR errors.`
- The frontend displays extracted text in a separate section labelled as source
  facts; it is never merged with AI explanation.

## 6. Resource protection

- Total PDF pages are capped by `EXTRACTION_MAX_PDF_PAGES`.
- OCR page count is capped by `OCR_MAX_PAGES`.
- Rendered page and image pixel counts are capped by `OCR_MAX_IMAGE_PIXELS`.
- Extracted text length is capped by `EXTRACTION_MAX_CHARS`.
- OCR calls have a per-image timeout (`OCR_TIMEOUT_SECONDS`).
- Unexpected large or failed inputs return visible failure states, not crashes
  or partial fake success.

## 7. Tests executed

All synthetic-data tests in `backend/tests/test_phase11_document_processing.py`
and the processing/AI access-control tests in `test_phase12_ai.py` passed on
SQLite and PostgreSQL, including:

- cross-patient processing read rejected (403);
- unassigned doctor rejected (403);
- patient owner/assigned verified doctor allowed;
- admin denied;
- original bytes unchanged after OCR;
- corrupt/empty/unsupported files rejected safely;
- dependency-unavailable and limit failures reported visibly.
