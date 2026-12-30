"""Phase 11 document-processing tests with synthetic fixtures only.

Scanned-PDF and image OCR success tests require the Tesseract binary. They run
when Tesseract is installed (for example via winget or apt) and are skipped
with a clear reason when the host has no OCR engine.
"""

from __future__ import annotations

import io
import os

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

import app.core.config as cfg_mod
from app.services import document_processing as dp

LINE_1 = "Hemoglobin: 13.5 g/dL Reference range: 12.0 - 15.0 g/dL"
LINE_2 = "Patient: Synthetic Example Report Two"


def _ocr_available() -> bool:
    return bool(dp._resolve_tesseract_cmd())


requires_ocr = pytest.mark.skipif(
    not _ocr_available(), reason="Tesseract OCR binary is not installed"
)


def _font(size: int):
    candidates = (
        r"C:\Windows\Fonts\arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    )
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


def _text_image(text: str) -> Image.Image:
    image = Image.new("RGB", (1500, 240), "white")
    draw = ImageDraw.Draw(image)
    draw.text((40, 70), text, fill="black", font=_font(36))
    return image


def _png_bytes(text: str = LINE_1) -> bytes:
    buffer = io.BytesIO()
    _text_image(text).save(buffer, format="PNG")
    return buffer.getvalue()


def _image_pdf(pages: list[str] | None = None) -> bytes:
    pages = pages or [LINE_1]
    images = [_text_image(text) for text in pages]
    buffer = io.BytesIO()
    images[0].save(
        buffer,
        format="PDF",
        save_all=True,
        append_images=images[1:],
        resolution=200.0,
    )
    return buffer.getvalue()


def _make_text_pdf(pages: list[str] | None = None) -> bytes:
    pages = pages or [LINE_1]
    writer = PdfWriter()
    for text in pages:
        page = writer.add_blank_page(width=612, height=792)
        font = DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            }
        )
        font_ref = writer._add_object(font)
        page[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font_ref})}
        )
        stream = DecodedStreamObject()
        safe = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        stream.set_data(f"BT /F1 10 Tf 40 740 Td ({safe}) Tj ET".encode())
        page[NameObject("/Contents")] = writer._add_object(stream)
    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def _mixed_pdf() -> bytes:
    text_reader = PdfReader(io.BytesIO(_make_text_pdf([LINE_1])))
    image_reader = PdfReader(io.BytesIO(_image_pdf([LINE_2])))
    writer = PdfWriter()
    writer.add_page(text_reader.pages[0])
    writer.add_page(image_reader.pages[0])
    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def _csrf(client: TestClient) -> dict:
    token = client.cookies.get("csrf_token")
    return {"X-CSRF-Token": token} if token else {}


def _register_and_login(client: TestClient, email: str = "phase11@test.com"):
    r = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "password123",
            "role": "patient",
            "full_name": "Synthetic Patient",
        },
    )
    assert r.status_code in (200, 201), r.text
    client.cookies.clear()
    r = client.post(
        "/api/v1/auth/login", json={"email": email, "password": "password123"}
    )
    assert r.status_code == 200, r.text
    return r


def _upload(
    client: TestClient,
    content: bytes,
    filename: str = "synthetic.pdf",
    mime: str = "application/pdf",
):
    r = client.post(
        "/api/v1/reports/upload",
        files={"file": (filename, content, mime)},
        headers=_csrf(client),
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


# ---------------------------------------------------------------------------
# Direct extraction tests
# ---------------------------------------------------------------------------


def test_text_pdf_extraction_succeeds():
    outcome = dp.extract_document(_make_text_pdf([LINE_1]), "application/pdf")
    assert outcome.success is True
    assert outcome.method == "pdf_text"
    assert outcome.ocr_status == "text_extracted"
    assert outcome.page_count == 1
    assert "Hemoglobin" in (outcome.text or "")


def test_multipage_text_pdf_preserves_page_numbers():
    outcome = dp.extract_document(_make_text_pdf([LINE_1, LINE_2]), "application/pdf")
    assert outcome.success is True
    assert outcome.method == "pdf_text"
    assert outcome.page_count == 2
    assert "[Page 1]" in outcome.text
    assert "[Page 2]" in outcome.text
    assert "Hemoglobin" in outcome.text
    assert "Synthetic Example Report Two" in outcome.text


@requires_ocr
def test_scanned_pdf_ocr_succeeds():
    outcome = dp.extract_document(_image_pdf([LINE_1]), "application/pdf")
    assert outcome.success is True, outcome.failure_reason
    assert outcome.method == "pdf_ocr"
    assert outcome.ocr_status == "ocr_extracted"
    assert outcome.page_count == 1
    assert "[Page 1]" in outcome.text
    assert "Hemoglobin" in outcome.text
    assert "13.5" in outcome.text


@requires_ocr
def test_multipage_scanned_pdf_ocr_preserves_all_pages():
    outcome = dp.extract_document(_image_pdf([LINE_1, LINE_2]), "application/pdf")
    assert outcome.success is True, outcome.failure_reason
    assert outcome.method == "pdf_ocr"
    assert outcome.page_count == 2
    assert "[Page 1]" in outcome.text
    assert "[Page 2]" in outcome.text
    assert "Hemoglobin" in outcome.text
    assert "Synthetic" in outcome.text.split("[Page 2]")[1]


@requires_ocr
def test_mixed_text_and_scanned_pdf_uses_both_methods():
    outcome = dp.extract_document(_mixed_pdf(), "application/pdf")
    assert outcome.success is True, outcome.failure_reason
    assert outcome.method == "pdf_text_ocr"
    assert outcome.ocr_status == "ocr_extracted"
    assert outcome.page_count == 2
    assert "[Page 1]" in outcome.text and "[Page 2]" in outcome.text
    assert "Hemoglobin" in outcome.text.split("[Page 2]")[0]
    assert "Synthetic" in outcome.text.split("[Page 2]")[1]


def test_empty_pdf_rejected():
    writer = PdfWriter()
    buffer = io.BytesIO()
    writer.write(buffer)
    outcome = dp.extract_document(buffer.getvalue(), "application/pdf")
    assert outcome.success is False
    assert outcome.error_code == "pdf_empty"
    assert outcome.ocr_status == "extraction_failed"


def test_corrupt_pdf_rejected_safely():
    outcome = dp.extract_document(b"%PDF-1.4 this is not a real pdf", "application/pdf")
    assert outcome.success is False
    assert outcome.error_code == "pdf_unreadable"
    assert outcome.ocr_status == "extraction_failed"


def test_unsupported_file_rejected():
    outcome = dp.extract_document(b"plain text content", "text/plain")
    assert outcome.success is False
    assert outcome.error_code == "unsupported_type"
    assert outcome.ocr_status == "extraction_failed"


def test_ocr_dependency_unavailable_is_visible(monkeypatch):
    monkeypatch.setattr(dp, "_resolve_tesseract_cmd", lambda: None)
    pdf_outcome = dp.extract_document(_image_pdf([LINE_1]), "application/pdf")
    assert pdf_outcome.success is False
    assert pdf_outcome.error_code == "ocr_unavailable"
    assert pdf_outcome.ocr_status == "ocr_failed"
    img_outcome = dp.extract_document(_png_bytes(), "image/png")
    assert img_outcome.success is False
    assert img_outcome.error_code == "ocr_unavailable"
    assert img_outcome.ocr_status == "ocr_failed"


@requires_ocr
def test_scanned_pdf_page_limit_exceeded(monkeypatch):
    cfg_mod.settings = cfg_mod.Settings(
        **{**cfg_mod.settings.__dict__, "ocr_max_pages": 1}
    )
    outcome = dp.extract_document(_image_pdf([LINE_1, LINE_2]), "application/pdf")
    assert outcome.success is False
    assert outcome.error_code == "page_limit_exceeded"
    assert outcome.ocr_status == "ocr_failed"


def test_total_pdf_page_limit_exceeded(monkeypatch):
    cfg_mod.settings = cfg_mod.Settings(
        **{**cfg_mod.settings.__dict__, "extraction_max_pdf_pages": 1}
    )
    outcome = dp.extract_document(_make_text_pdf([LINE_1, LINE_2]), "application/pdf")
    assert outcome.success is False
    assert outcome.error_code == "page_limit_exceeded"


@requires_ocr
def test_image_ocr_success():
    outcome = dp.extract_document(_png_bytes(LINE_1), "image/png")
    assert outcome.success is True, outcome.failure_reason
    assert outcome.method == "ocr"
    assert outcome.ocr_status == "ocr_extracted"
    assert "Hemoglobin" in outcome.text
    assert outcome.page_count == 1


def test_image_too_large_rejected(monkeypatch):
    cfg_mod.settings = cfg_mod.Settings(
        **{**cfg_mod.settings.__dict__, "ocr_max_image_pixels": 1_000_000}
    )
    big = Image.new("RGB", (2000, 900), "white")
    buffer = io.BytesIO()
    big.save(buffer, format="PNG")
    outcome = dp.extract_document(buffer.getvalue(), "image/png")
    assert outcome.success is False
    assert outcome.error_code == "image_too_large"
    assert outcome.ocr_status == "ocr_failed"


# ---------------------------------------------------------------------------
# API persistence, original-file safety, failure visibility
# ---------------------------------------------------------------------------


@requires_ocr
def test_upload_scan_persists_ocr_status_and_keeps_original(client, db_session):
    _register_and_login(client)
    original = _image_pdf([LINE_1])
    report_id = _upload(client, original)
    r = client.get(f"/api/v1/reports/{report_id}/processing")
    assert r.status_code == 200
    data = r.json()
    assert data["ocr_status"] == "ocr_extracted"
    assert data["extraction_method"] == "pdf_ocr"
    assert data["page_count"] == 1
    assert data["has_extraction"] is True
    assert "Hemoglobin" in data["extracted_text"]
    assert data["extracted_text_label"].startswith("Machine-extracted text")

    download = client.get(f"/api/v1/reports/{report_id}/download")
    assert download.status_code == 200
    assert download.content == original


def test_upload_corrupt_pdf_persists_visible_failure(client, db_session):
    _register_and_login(client, "corrupt@test.com")
    report_id = _upload(client, b"%PDF-1.4 broken content")
    r = client.get(f"/api/v1/reports/{report_id}/processing")
    assert r.status_code == 200
    data = r.json()
    assert data["has_extraction"] is False
    assert data["ocr_status"] == "extraction_failed"
    assert data["error_code"] == "pdf_unreadable"
    assert data["failure_reason"]
