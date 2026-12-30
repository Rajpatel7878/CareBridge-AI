# Document Processing Failure Handling (Phase 11)

## 1. Principle

Extraction never reports failure as success. A failed extraction stores a visible
status, an error code, and a safe failure reason. AI analysis is blocked until
extraction succeeds.

## 2. Persisted state

On failure, `DocumentProcessingRecord` stores:

- `ocr_status`: `ocr_failed` or `extraction_failed`
- `error_code`: machine-readable code
- `failure_reason`: safe user-facing explanation
- `processing_completed_at`
- `extraction_method` when known

`ReportExtraction` is not created or updated with fake text. `has_extraction`
in the API response is `false`. An audit event `report.processing_failed` is
written with the error code only.

On success:

- `ocr_status`: `text_extracted` or `ocr_extracted`
- `error_code` / `failure_reason`: cleared
- `ReportExtraction` stores text, method, page count, language hint
- audit event `report.processing_completed` is written.

## 3. Error codes

| Code | Status bucket | Cause |
| --- | --- | --- |
| `file_missing` | `extraction_failed` | Stored file not found. |
| `pdf_unreadable` | `extraction_failed` | Corrupt/unreadable PDF or page render failure. |
| `pdf_encrypted` | `extraction_failed` | Password-protected PDF. |
| `pdf_empty` | `extraction_failed` | Zero-page PDF or no readable text layer. |
| `unsupported_type` | `extraction_failed` | MIME type not supported for extraction. |
| `extraction_failed` | `extraction_failed` | Unexpected safe fallback. |
| `ocr_unavailable` | `ocr_failed` | Tesseract binary or Python OCR/rendering dependency missing. |
| `ocr_empty` | `ocr_failed` | OCR found no readable text. |
| `ocr_failed` | `ocr_failed` | Image/page processing failed safely. |
| `ocr_timeout` | `ocr_failed` | OCR timeout exceeded. |
| `page_limit_exceeded` | `ocr_failed` | Total PDF page limit or OCR page limit exceeded. |
| `page_too_large` | `ocr_failed` | Rendered PDF page exceeds pixel limit. |
| `image_too_large` | `ocr_failed` | Input image exceeds pixel limit. |

## 4. Upload behavior on failure

The upload endpoint still returns `201` for a valid stored report; extraction
failure is persisted on the processing record. The report remains available for
download/review and can be re-extracted later. The patient sees the failure
reason and status in the UI; the "Request AI explanation" control stays disabled.

## 5. AI gating

`run_ai_analysis` checks:

- processing record exists;
- extraction exists;
- `ocr_status` is `text_extracted` or `ocr_extracted`;
- extracted text is non-empty.

If any check fails, AI analysis returns `409` with code `extraction_unavailable`
before any provider call or analysis record creation.

## 6. Tests executed

- blank PDF (no text or readable image text) -> `ocr_failed` / `ocr_empty`;
- corrupt PDF -> `extraction_failed` / `pdf_unreadable`;
- unsupported type -> `unsupported_type`;
- OCR dependency unavailable -> `ocr_unavailable`;
- scanned PDF page limit -> `page_limit_exceeded`;
- image pixel limit -> `image_too_large`;
- failed extraction blocks AI -> `409 extraction_unavailable`;
- upload failure persists visible state through API.

All passed in the executed backend test runs.
