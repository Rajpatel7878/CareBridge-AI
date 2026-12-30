# Document Processing Architecture (Phase 11)

## 1. Scope

This document describes the implemented text-extraction pipeline for uploaded
medical reports. It does not describe AI analysis; see
`AI_INTEGRATION_ARCHITECTURE.md` for Phase 12.

## 2. Flow

1. Patient calls `POST /api/v1/reports/upload` with a PDF, JPEG, or PNG file.
2. Upload validates:
   - filename present and non-empty content;
   - `MAX_UPLOAD_SIZE_MB` limit (default 10 MB);
   - MIME type in `ALLOWED_MIME_TYPES` (default `application/pdf,image/jpeg,image/png`);
   - magic bytes for PDF (`%PDF`), JPEG (`FF D8`), PNG (`89 50 4E 47 0D 0A 1A 0A`).
3. The original bytes are stored unchanged through `storage_service.save_uploaded_file`
   with a random UUID-hex key and `.bin` suffix.
4. A `MedicalReport` row is created with the original filename, MIME type, size,
   SHA-256 hash, and storage key.
5. `process_report_extraction` runs synchronously after the report is committed.
   A failure here is caught by the upload endpoint so the report record still exists.
6. A `DocumentProcessingRecord` is created or updated with processing state,
   method, timestamps, error code, and failure reason.
7. On success, a `ReportExtraction` row stores the extracted text, method, page
   count, and language hint. The report `upload_status` changes from `uploaded`
   to `processed`.
8. Audit events `report.processing_completed` or `report.processing_failed` are
   written without extracted text.

## 3. Components

| Component | Path | Responsibility |
| --- | --- | --- |
| Extraction service | `backend/app/services/document_processing.py` | PDF text extraction, pypdfium2 page rendering, Tesseract OCR, limits, persistence, audit. |
| Upload/API endpoints | `backend/app/api/v1/endpoints/reports.py` | Upload validation, storage, automatic extraction call after upload. |
| Processing/AI endpoints | `backend/app/api/v1/endpoints/ai.py` | Manual re-extraction, extraction status and text, AI consent and analysis endpoints. |
| Storage service | `backend/app/services/storage_service.py` | Read/write stored files; never called to modify originals by extraction. |
| Models | `document_processing_record.py`, `report_extraction.py`, `medical_report.py` | Processing state, extracted text, report relation. |
| Configuration | `backend/app/core/config.py` | Extraction and OCR limits. |

## 4. Data separation

Three separate data categories are kept:

1. **Original file**: stored bytes and `MedicalReport` metadata. Never modified.
2. **Extracted text**: `ReportExtraction.extracted_text`, accompanied by
   `extraction_method` and `page_count`, and labelled in the API/UI as
   `Machine-extracted text — may contain OCR errors.`
3. **AI analysis output**: `AIAnalysisRecord` rows, separate from extraction.

The extracted text is the only source text sent to the AI provider.

## 5. Supported extraction methods

| Method | Meaning |
| --- | --- |
| `pdf_text` | All pages had sufficient embedded text from pypdf. |
| `pdf_ocr` | No usable embedded text; pages rendered with pypdfium2 and OCRed. |
| `pdf_text_ocr` | Some pages had embedded text; other pages were rendered and OCRed. |
| `ocr` | Image file OCRed directly. |

## 6. Processing statuses

- `pending`: no processing record yet.
- `processing`: extraction running.
- `text_extracted`: success with embedded PDF text only.
- `ocr_extracted`: success with OCR (image, scanned PDF, or mixed PDF).
- `ocr_failed`: OCR failure (unavailable engine, empty OCR, timeout, limit).
- `extraction_failed`: non-OCR failure (corrupt/encrypted/empty PDF, unsupported type, file missing).

## 7. Dependencies

- `pypdf`: embedded PDF text extraction.
- `pypdfium2`: PDF page rendering to images for OCR.
- `Pillow`: image handling.
- `pytesseract`: Python wrapper for Tesseract.
- Tesseract OCR binary (system dependency): `tesseract.exe` on Windows or
  `tesseract` on Linux. See `IMAGE_AND_SCANNED_PDF_OCR.md`.
