# Document Processing API (Phase 11)

Base prefix: `/api/v1`. Same-origin session cookie authentication is required.
All mutating calls require the CSRF cookie and `X-CSRF-Token` header.

## 1. Upload with automatic extraction

`POST /api/v1/reports/upload`

- Auth: patient only.
- CSRF: required.
- Form data: `file` (PDF, JPEG, PNG), optional `document_type`, `description`.
- Validation: non-empty, max size, allowed MIME, magic-byte signature.
- Response: `201` with report metadata. Extraction runs after report creation;
  extraction failure does not delete the report.

Example response fields:

```json
{
  "id": "...",
  "patient_id": "...",
  "original_filename": "synthetic-report.pdf",
  "mime_type": "application/pdf",
  "file_size": 1234,
  "upload_status": "processed",
  "review_status": "pending"
}
```

`upload_status` is `processed` when extraction succeeds and remains `uploaded`
when extraction fails.

## 2. Request extraction again

`POST /api/v1/reports/{report_id}/processing/extract`

- Auth: owning patient only.
- CSRF: required.
- Re-runs extraction on the stored original file and updates the processing record.
- Response fields:

```json
{
  "report_id": "...",
  "processing_status": "text_extracted",
  "ocr_status": "text_extracted",
  "ai_status": "pending",
  "extraction_method": "pdf_text",
  "error_code": null,
  "failure_reason": null,
  "processing_started_at": "...",
  "processing_completed_at": "...",
  "has_extraction": true,
  "page_count": 1,
  "extracted_text": "[Page 1]\n...",
  "extracted_text_label": "Machine-extracted text — may contain OCR errors."
}
```

## 3. Get processing status and extracted text

`GET /api/v1/reports/{report_id}/processing`

- Auth: owning patient or verified doctor with an active assignment to the patient.
- Admin has no access to extraction/AI content by least-privilege policy.
- Returns the same fields as above, including `extracted_text` when present.

## 4. Authorization behavior

| Caller | Upload | Re-extract | Read processing |
| --- | --- | --- | --- |
| Unauthenticated | 401 | 401 | 401 |
| Owning patient | allowed | allowed | allowed |
| Other patient | -- | 403 | 403 |
| Verified assigned doctor | 403 | 403 | allowed |
| Verified unassigned doctor | 403 | 403 | 403 |
| Unverified doctor | -- | -- | 403 |
| Admin | 403 | 403 | 403 |

## 5. Failure responses

Extraction failures return `200` with the persisted failure state in
`ocr_status`, `error_code`, `failure_reason`, and `has_extraction: false` for the
status endpoints. Upload failures for invalid files return `400`/`413`.

Failure codes are listed in `IMAGE_AND_SCANNED_PDF_OCR.md` and
`DOCUMENT_PROCESSING_FAILURE_HANDLING.md`.
