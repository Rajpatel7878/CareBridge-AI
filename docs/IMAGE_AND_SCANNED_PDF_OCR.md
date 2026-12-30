# Image and Scanned-PDF OCR (Phase 11)

## 1. Pipeline

Implemented in `backend/app/services/document_processing.py`:

1. PDF pages are read with `pypdf`.
2. Pages with fewer than 10 usable text characters are marked for OCR.
3. If no page needs OCR, OCR is skipped (`pdf_text`).
4. If OCR is needed:
   - check `OCR_MAX_PAGES` for the number of pages needing OCR; if exceeded,
     fail with `page_limit_exceeded`;
   - render each needed page with `pypdfium2` at `OCR_RENDER_DPI` (default 200);
   - reject a rendered page whose pixel area exceeds `OCR_MAX_IMAGE_PIXELS`
     (default 40,000,000) with `page_too_large`;
   - pass each rendered page image to Tesseract through `pytesseract` with
     `OCR_LANGUAGE` (default `eng`) and `OCR_TIMEOUT_SECONDS` (default 30);
   - preserve page numbers with `[Page N]` markers.
5. Method/status selection:
   - text-only PDF: `pdf_text` / `text_extracted`;
   - scanned PDF only: `pdf_ocr` / `ocr_extracted`;
   - mixed text + scanned PDF: `pdf_text_ocr` / `ocr_extracted`.
6. Image uploads (JPEG/PNG) are decoded with Pillow, checked against the pixel
   limit, and sent to Tesseract. Method `ocr`; status `ocr_extracted` on success.

Rendering is not applied to the original file; only in-memory page images are
OCR processed.

## 2. Dependency resolution

Tesseract binary lookup order in `_resolve_tesseract_cmd`:

1. `TESSERACT_CMD` environment variable, if set.
2. `shutil.which("tesseract")` (PATH).
3. On Windows only: `%ProgramFiles%\Tesseract-OCR\tesseract.exe`.

If no Tesseract binary or Python OCR/rendering module is available, extraction
fails visibly with `ocr_unavailable` and status `ocr_failed`. It is never
reported as success.

## 3. Configuration

| Variable | Default | Meaning |
| --- | --- | --- |
| `OCR_LANGUAGE` | `eng` | Tesseract language code. |
| `OCR_MAX_PAGES` | `20` | Maximum number of PDF pages that may need OCR in one document. |
| `OCR_RENDER_DPI` | `200` | Render resolution for scanned PDF pages. |
| `OCR_MAX_IMAGE_PIXELS` | `40000000` | Maximum width x height pixels for an image or rendered page. |
| `OCR_TIMEOUT_SECONDS` | `30` | Tesseract timeout per page/image. |
| `EXTRACTION_MAX_PDF_PAGES` | `200` | Hard limit on total PDF pages. |
| `TESSERACT_CMD` | unset | Explicit Tesseract executable path. |

Invalid or out-of-range numeric values are clamped to safe bounds in
`backend/app/core/config.py`.

## 4. Installation

### Windows

Installed during remediation with:

```
winget install --id UB-Mannheim.TesseractOCR --silent --accept-package-agreements --accept-source-agreements
```

Installed version: Tesseract `v5.4.0.20240606` (Leptonica 1.84.1), default path
`C:\Program Files\Tesseract-OCR\tesseract.exe`. Python packages are installed
from `backend/requirements.txt` in the backend `.venv`:

```
python -m pip install pypdf pypdfium2 pillow pytesseract
```

### Linux (deployment host)

```
sudo apt-get install -y tesseract-ocr tesseract-ocr-eng
```

Set `TESSERACT_CMD=/usr/bin/tesseract` only if it is not on PATH. Install the
Python packages from `backend/requirements.txt`.

## 5. Failure codes

| Code | Status | Meaning |
| --- | --- | --- |
| `ocr_unavailable` | `ocr_failed` | Tesseract binary or pypdfium2/pytesseract/Pillow missing. |
| `ocr_empty` | `ocr_failed` | OCR returned no readable text. |
| `ocr_failed` | `ocr_failed` | Tesseract/image/page processing failed safely. |
| `ocr_timeout` | `ocr_failed` | OCR exceeded `OCR_TIMEOUT_SECONDS`. |
| `page_limit_exceeded` | `ocr_failed` | Too many total PDF pages or OCR pages. |
| `page_too_large` | `ocr_failed` | Rendered PDF page exceeds pixel limit. |
| `image_too_large` | `ocr_failed` | Image exceeds pixel limit. |

## 6. Verified tests

Executed on this host with Tesseract 5.4.0 and pypdfium2 5.16.1:

- scanned single-page PDF OCR success (`pdf_ocr`, `[Page 1]`, `Hemoglobin`, `13.5`) - passed;
- multi-page scanned PDF OCR with both page markers - passed;
- mixed text + scanned page PDF (`pdf_text_ocr`, both pages) - passed;
- PNG image OCR success (`ocr`) - passed;
- OCR unavailable failure path - passed;
- scanned-PDF page limit exceeded - passed;
- image pixel limit exceeded - passed.

Tests are skipped only when `_resolve_tesseract_cmd()` returns no binary; on
this host they executed and passed. Synthetic fixtures only.
