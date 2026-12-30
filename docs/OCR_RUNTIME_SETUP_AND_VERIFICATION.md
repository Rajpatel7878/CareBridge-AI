# OCR Runtime Setup and Verification

Date: 2026-12-27

## 1. Runtime installed on this host

- OS: Windows.
- Backend Python: 3.11.9 (`backend/.venv`).
- Python packages:
  - `pypdf 7.4.2` (embedded PDF text)
  - `pypdfium2 5.16.1` (PDF page rendering; added to `requirements.txt`)
  - `Pillow 13.0.0`
  - `pytesseract 0.3.13`
  - `psycopg 3.3.11` (PostgreSQL verification; added to `requirements.txt`)
- System OCR binary: Tesseract `v5.4.0.20240606` / Leptonica 1.84.1.
- Installed with:

```
winget install --id UB-Mannheim.TesseractOCR --silent --accept-package-agreements --accept-source-agreements
```

Default executable path:
`C:\Program Files\Tesseract-OCR\tesseract.exe`.

## 2. Resolution and configuration

`backend/app/services/document_processing.py` resolves Tesseract in this order:

1. `TESSERACT_CMD` environment variable;
2. `shutil.which("tesseract")` (PATH);
3. Windows default `%ProgramFiles%\Tesseract-OCR\tesseract.exe`.

Environment variables (documented in `.env.example`):

- `OCR_LANGUAGE` default `eng`
- `OCR_MAX_PAGES` default `20`
- `OCR_RENDER_DPI` default `200`
- `OCR_MAX_IMAGE_PIXELS` default `40000000`
- `OCR_TIMEOUT_SECONDS` default `30`
- `EXTRACTION_MAX_PDF_PAGES` default `200`
- `TESSERACT_CMD` optional explicit binary path

Linux deployment example:

```
sudo apt-get install -y tesseract-ocr tesseract-ocr-eng
```

## 3. Pipeline verified

- PDF embedded text via pypdf with `[Page N]` markers.
- Pages with fewer than 10 usable text characters rendered via pypdfium2 at
  configured DPI and OCRed through pytesseract.
- Mixed text/scanned PDFs combine both results (`pdf_text_ocr`).
- Images OCRed directly (`ocr`).
- Limits: total PDF page limit, OCR page limit, pixel limit, timeout, max chars.
- Original uploaded file is never modified; extracted text is stored separately.

## 4. Executed tests and observations

Command:

```
cd backend
.venv/Scripts/python.exe -m pytest tests/test_phase11_document_processing.py -q
```

Result:

```
15 passed, 4 warnings in 6.22s
```

The warnings are existing FastAPI `on_event` deprecation warnings.

Successful OCR observations (synthetic fixtures only):

- scanned single-page PDF: status `ocr_extracted`, method `pdf_ocr`, page marker
  `[Page 1]`, extracted text contained `Hemoglobin: 13.5 g/dL Reference range:
  12.0 - 15.0 g/dL Patient: Synthetic`;
- multi-page scanned PDF: `[Page 1]` and `[Page 2]` both present;
- mixed PDF: method `pdf_text_ocr`, both pages present;
- PNG image: method `ocr`, status `ocr_extracted`.

Failure-path tests that executed and passed:

- Tesseract unavailable (monkeypatched resolver) -> `ocr_unavailable`;
- scanned PDF needing more OCR pages than `OCR_MAX_PAGES` -> `page_limit_exceeded`;
- image above pixel limit -> `image_too_large`;
- blank PDF -> `ocr_empty` visible failure;
- corrupt PDF -> `pdf_unreadable` visible failure.

On this host all scanned/image OCR success tests executed; they were not skipped.

## 5. Deployment notes and limitations

- The Tesseract binary is a system dependency; installing Python packages alone is
  not enough.
- Default language data is English (`eng`). Other languages need Tesseract
  language packs and matching `OCR_LANGUAGE`.
- OCR accuracy is not clinically validated.
- Documents exceeding configured limits fail visibly and are not processed in
  chunks.
