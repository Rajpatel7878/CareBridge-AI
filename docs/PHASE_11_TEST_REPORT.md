# Phase 11 Test Report (Document Processing)

Date: 2026-12-27

## 1. Environment

- OS: Windows (Git Bash shell, PowerShell for native setup).
- Python: 3.11.9 in `backend/.venv`.
- Packages: `pypdf 7.4.2`, `pypdfium2 5.16.1`, `Pillow 13.0.0`,
  `pytesseract 0.3.13`, `psycopg 3.3.11`.
- OCR engine: Tesseract `v5.4.0.20240606` (Leptonica 1.84.1), installed via
  winget package `UB-Mannheim.TesseractOCR` at
  `C:\Program Files\Tesseract-OCR\tesseract.exe`.
- Data: synthetic PDF/PNG fixtures only. No real patient data was used.

## 2. Phase 11 test file

`backend/tests/test_phase11_document_processing.py` contains 15 tests.

| Case | Result |
| --- | --- |
| Normal single-page text PDF (`pdf_text`) | PASS |
| Multi-page text PDF with `[Page 1]` / `[Page 2]` | PASS |
| Scanned single-page PDF OCR (`pdf_ocr`) | PASS |
| Multi-page scanned PDF OCR with page markers | PASS |
| Mixed text + scanned PDF (`pdf_text_ocr`) | PASS |
| Empty PDF (zero pages) -> `pdf_empty` | PASS |
| Corrupt PDF -> `pdf_unreadable` | PASS |
| Unsupported file type -> `unsupported_type` | PASS |
| OCR dependency unavailable -> `ocr_unavailable` | PASS |
| Scanned-PDF page limit exceeded -> `page_limit_exceeded` | PASS |
| Total PDF page limit exceeded -> `page_limit_exceeded` | PASS |
| PNG image OCR success (`ocr`) | PASS |
| Image pixel limit exceeded -> `image_too_large` | PASS |
| Upload scanned PDF persists `ocr_extracted`/`pdf_ocr` and keeps original bytes identical | PASS |
| Upload corrupt PDF persists visible `pdf_unreadable` failure | PASS |

Command executed:

```
cd backend
.venv/Scripts/python.exe -m pytest tests/test_phase11_document_processing.py -q
```

Observed result:

```
15 passed, 4 warnings in 6.22s
```

The warnings are existing FastAPI `on_event` deprecation warnings.

## 3. Related processing/AI access tests

In `backend/tests/test_phase12_ai.py`:

- failed extraction blocks AI (`extraction_unavailable`) - PASS;
- processing read access control (other patient denied) - PASS;
- assigned verified doctor can read extraction/analysis; unassigned and
  unverified doctors denied; admin denied - PASS;
- no API key leakage and simulated mode labelling - PASS.

Full backend run (SQLite):

```
cd backend
.venv/Scripts/python.exe -m pytest -q
184 passed, 4 skipped, 4 warnings in 92.82s
```

The 4 skipped tests are PostgreSQL-only tests when running on SQLite.

PostgreSQL run:

```
TEST_DATABASE_URL=postgresql+psycopg://postgres@127.0.0.1:55432/carebridge_tests \
DATABASE_URL=postgresql+psycopg://postgres@127.0.0.1:55432/carebridge_tests \
ENVIRONMENT=testing .venv/Scripts/python.exe -m pytest \
  tests/test_phase11_document_processing.py tests/test_phase12_ai.py tests/test_phase12_postgresql.py -q
```

Observed result:

```
71 passed, 4 warnings in 58.79s
```

## 4. Lint and format

```
.venv/Scripts/python.exe -m ruff check app/ tests/test_phase11_document_processing.py tests/test_phase12_ai.py tests/test_phase12_postgresql.py tests/conftest.py
All checks passed!

.venv/Scripts/python.exe -m ruff format --check app/services/document_processing.py app/core/config.py tests/test_phase11_document_processing.py tests/test_phase12_postgresql.py tests/conftest.py
5 files already formatted
```

## 5. Known limitations

- OCR accuracy depends on Tesseract and image quality; no clinical accuracy
  validation was done.
- Only the language set by `OCR_LANGUAGE` is installed by default (`eng` on this
  host).
- Scanned PDFs that exceed `OCR_MAX_PAGES` or total page limit fail visibly rather
  than being processed in chunks.
- OCR success requires Tesseract on the deployment host; Linux installation steps
  are documented but were not executed on this Windows host.
