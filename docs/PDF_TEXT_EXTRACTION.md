# PDF Text Extraction (Phase 11)

## 1. Implementation

PDF text extraction is implemented in `_extract_pdf_pages` in
`backend/app/services/document_processing.py` using `pypdf` (`PdfReader`).

- The stored bytes are read from storage and passed as an in-memory `BytesIO`.
- Encrypted PDFs fail with `pdf_encrypted`.
- A PDF with zero pages fails with `pdf_empty`.
- Corrupt or unreadable PDFs fail with `pdf_unreadable`.
- Each page is read individually. An unreadable text layer on one page yields an
  empty string for that page and does not hide text from other pages.
- Non-empty page text is stored with an explicit page marker:

```
[Page 1]
<page text>

[Page 2]
<page text>
```

## 2. Page-count and size limits

- `EXTRACTION_MAX_PDF_PAGES` (default 200, clamped 1-1000): PDFs with more pages
  than this fail with `page_limit_exceeded`.
- `EXTRACTION_MAX_CHARS` (default 200000): stored and returned text is truncated
  to this length after assembly. No fake continuation text is added.

## 3. Text detection threshold

- `MIN_PAGE_TEXT_CHARS = 10`: a page with fewer than 10 non-whitespace characters
  after stripping is treated as lacking usable text and is sent to OCR.
- `MIN_TEXT_CHARS = 20`: a document with fewer than 20 characters after assembly
  is treated as having no readable text (failure code `pdf_empty` or `ocr_empty`).

A normal text PDF where every page has usable embedded text is processed only
with pypdf; OCR is not called. This is reported as method `pdf_text` and status
`text_extracted`.

## 4. Tests executed

Using synthetic PDF fixtures in `backend/tests/test_phase11_document_processing.py`:

- normal single-page text PDF: passed;
- multi-page text PDF with page markers: passed;
- corrupt PDF: rejected with `pdf_unreadable`;
- empty PDF (zero pages): rejected with `pdf_empty`;
- total page limit exceeded: rejected with `page_limit_exceeded`;
- upload of a text PDF stores `[Page 1]` text and `pdf_text` method: passed.

All tests use synthetic text only.
