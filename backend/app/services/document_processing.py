"""Document text extraction for CareBridge AI (Phase 11).

Pipeline:
1. Text PDFs: extract embedded text page by page with pypdf.
2. Scanned or mixed PDFs: render pages that have no usable text with
   pypdfium2 and run Tesseract OCR through pytesseract.
3. Images: run Tesseract OCR directly.
4. Limits: configurable page, character, pixel and timeout limits protect
   memory and CPU. Failures are visible and never reported as success.
5. The original uploaded file is read only and never changed.
"""

from __future__ import annotations

import io
import logging
import math
import os
import shutil
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy.orm import Session

from app.core import config as cfg
from app.models.document_processing_record import DocumentProcessingRecord
from app.models.medical_report import MedicalReport
from app.models.report_extraction import ReportExtraction
from app.services import storage_service
from app.services.auth_service import record_audit

logger = logging.getLogger(__name__)

MIN_TEXT_CHARS = 20
MIN_PAGE_TEXT_CHARS = 10

EXTRACTION_METHOD_PDF = "pdf_text"
EXTRACTION_METHOD_PDF_OCR = "pdf_ocr"
EXTRACTION_METHOD_PDF_TEXT_OCR = "pdf_text_ocr"
EXTRACTION_METHOD_OCR = "ocr"

OCR_STATUS_PENDING = "pending"
OCR_STATUS_PROCESSING = "processing"
OCR_STATUS_TEXT_EXTRACTED = "text_extracted"
OCR_STATUS_OCR_EXTRACTED = "ocr_extracted"
OCR_STATUS_OCR_FAILED = "ocr_failed"
OCR_STATUS_EXTRACTION_FAILED = "extraction_failed"


class ExtractionError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class ExtractionOutcome:
    success: bool
    method: str | None = None
    text: str | None = None
    page_count: int | None = None
    ocr_status: str = OCR_STATUS_EXTRACTION_FAILED
    error_code: str | None = None
    failure_reason: str | None = None


def _truncate(text: str, max_chars: int) -> str:
    text = text.strip()
    if len(text) > max_chars:
        return text[:max_chars]
    return text


def _resolve_tesseract_cmd() -> str | None:
    """Find the Tesseract binary: env config, PATH, then Windows default."""
    configured = cfg.settings.tesseract_cmd
    if configured:
        return configured
    found = shutil.which("tesseract")
    if found:
        return found
    if os.name == "nt":
        program_files = os.environ.get("ProgramFiles", r"C:\Program Files")
        default = Path(program_files) / "Tesseract-OCR" / "tesseract.exe"
        if default.exists():
            return str(default)
    return None


def _load_pytesseract():
    """Return a configured pytesseract module, or raise ocr_unavailable."""
    try:
        import pytesseract
        from PIL import Image  # noqa: F401
    except ImportError as exc:
        raise ExtractionError(
            "ocr_unavailable", "OCR engine is not available."
        ) from exc
    cmd = _resolve_tesseract_cmd()
    if not cmd:
        raise ExtractionError("ocr_unavailable", "OCR engine is not available.")
    pytesseract.pytesseract.tesseract_cmd = cmd
    return pytesseract


def _check_image_pixels(width: int, height: int) -> None:
    if width <= 0 or height <= 0:
        raise ExtractionError("ocr_failed", "The image could not be read.")
    if width * height > cfg.settings.ocr_max_image_pixels:
        raise ExtractionError(
            "image_too_large",
            "The image is too large to process safely.",
        )


def _ocr_pil_image(pytesseract, image) -> str:
    width, height = image.size
    _check_image_pixels(width, height)
    language = cfg.settings.ocr_language
    timeout = cfg.settings.ocr_timeout_seconds
    try:
        return (
            pytesseract.image_to_string(image, lang=language, timeout=timeout) or ""
        ).strip()
    except Exception as exc:
        message = str(exc).lower()
        if "tesseract" in message and (
            "not found" in message or "not installed" in message
        ):
            raise ExtractionError(
                "ocr_unavailable", "OCR engine is not available."
            ) from exc
        if "timeout" in message or "timed out" in message:
            raise ExtractionError(
                "ocr_timeout", "OCR processing took too long."
            ) from exc
        raise ExtractionError(
            "ocr_failed", "Text could not be read from the image."
        ) from exc


def _extract_pdf_pages(content: bytes) -> list[str]:
    """Extract embedded text for each PDF page with pypdf."""
    from pypdf import PdfReader

    try:
        reader = PdfReader(io.BytesIO(content))
    except Exception as exc:
        raise ExtractionError(
            "pdf_unreadable", "The PDF file could not be read."
        ) from exc
    if getattr(reader, "is_encrypted", False):
        raise ExtractionError("pdf_encrypted", "The PDF file is password protected.")
    try:
        pages = list(reader.pages)
    except Exception as exc:
        raise ExtractionError(
            "pdf_unreadable", "The PDF pages could not be read."
        ) from exc
    if not pages:
        raise ExtractionError("pdf_empty", "The PDF file has no pages.")
    texts: list[str] = []
    for page in pages:
        try:
            page_text = page.extract_text() or ""
        except Exception:  # noqa: BLE001 - one unreadable page must not hide others
            page_text = ""
        texts.append(page_text.strip())
    return texts


def _ocr_pdf_pages(content: bytes, page_indexes: list[int]) -> list[str]:
    """Render selected PDF pages (0-based) to images and OCR each page."""
    pytesseract = _load_pytesseract()
    try:
        import pypdfium2 as pdfium
    except ImportError as exc:
        raise ExtractionError(
            "ocr_unavailable", "PDF rendering for OCR is not available."
        ) from exc

    try:
        document = pdfium.PdfDocument(content)
    except Exception as exc:
        raise ExtractionError(
            "pdf_unreadable", "The PDF file could not be rendered for OCR."
        ) from exc

    scale = cfg.settings.ocr_render_dpi / 72.0
    results: list[str] = []
    try:
        for index in page_indexes:
            try:
                page = document[index]
                width_pt, height_pt = page.get_size()
            except Exception as exc:
                raise ExtractionError(
                    "pdf_unreadable", "A PDF page could not be rendered for OCR."
                ) from exc
            width_px = math.ceil(width_pt * scale)
            height_px = math.ceil(height_pt * scale)
            try:
                _check_image_pixels(width_px, height_px)
            except ExtractionError as exc:
                if exc.code == "image_too_large":
                    raise ExtractionError(
                        "page_too_large",
                        "A PDF page is too large to process safely.",
                    ) from exc
                raise
            try:
                bitmap = page.render(scale=scale)
                image = bitmap.to_pil()
            except Exception as exc:
                raise ExtractionError(
                    "ocr_failed", "A PDF page could not be rendered for OCR."
                ) from exc
            results.append(_ocr_pil_image(pytesseract, image))
    finally:
        try:
            document.close()
        except Exception:
            logger.debug("Could not close PDF document after OCR", exc_info=True)
    return results


def _assemble_pages(page_texts: list[str]) -> str:
    parts: list[str] = []
    for index, page_text in enumerate(page_texts, start=1):
        cleaned = page_text.strip()
        if cleaned:
            parts.append(f"[Page {index}]\n{cleaned}")
    return "\n\n".join(parts)


def _extract_pdf(content: bytes) -> ExtractionOutcome:
    settings = cfg.settings
    pages = _extract_pdf_pages(content)
    page_count = len(pages)
    if page_count > settings.extraction_max_pdf_pages:
        raise ExtractionError(
            "page_limit_exceeded",
            "The PDF has more pages than the configured extraction limit.",
        )

    needs_ocr = [
        index for index, text in enumerate(pages) if len(text) < MIN_PAGE_TEXT_CHARS
    ]
    if not needs_ocr:
        assembled = _assemble_pages(pages)
        if len(assembled) >= MIN_TEXT_CHARS:
            return ExtractionOutcome(
                success=True,
                method=EXTRACTION_METHOD_PDF,
                text=_truncate(assembled, settings.extraction_max_chars),
                page_count=page_count,
                ocr_status=OCR_STATUS_TEXT_EXTRACTED,
            )
        raise ExtractionError("pdf_empty", "The PDF has no readable text.")

    if len(needs_ocr) > settings.ocr_max_pages:
        raise ExtractionError(
            "page_limit_exceeded",
            "The PDF needs OCR on more pages than the configured limit.",
        )

    ocr_texts = _ocr_pdf_pages(content, needs_ocr)
    combined = list(pages)
    used_ocr = False
    for index, ocr_text in zip(needs_ocr, ocr_texts, strict=True):
        cleaned = ocr_text.strip()
        if cleaned:
            combined[index] = cleaned
            used_ocr = True

    assembled = _assemble_pages(combined)
    if len(assembled) < MIN_TEXT_CHARS:
        raise ExtractionError(
            "ocr_empty", "No readable text was found in the PDF document."
        )

    if used_ocr:
        has_text_layer = any(
            index not in needs_ocr and pages[index] for index in range(page_count)
        )
        method = (
            EXTRACTION_METHOD_PDF_TEXT_OCR
            if has_text_layer
            else EXTRACTION_METHOD_PDF_OCR
        )
        status = OCR_STATUS_OCR_EXTRACTED
    else:
        method = EXTRACTION_METHOD_PDF
        status = OCR_STATUS_TEXT_EXTRACTED

    return ExtractionOutcome(
        success=True,
        method=method,
        text=_truncate(assembled, settings.extraction_max_chars),
        page_count=page_count,
        ocr_status=status,
    )


def _ocr_image_bytes(content: bytes) -> ExtractionOutcome:
    pytesseract = _load_pytesseract()
    from PIL import Image

    try:
        with Image.open(io.BytesIO(content)) as image:
            image.load()
            text = _ocr_pil_image(pytesseract, image)
    except ExtractionError:
        raise
    except Exception as exc:
        raise ExtractionError(
            "ocr_failed", "Text could not be read from the image."
        ) from exc

    if len(text) < MIN_TEXT_CHARS:
        return ExtractionOutcome(
            success=False,
            method=EXTRACTION_METHOD_OCR,
            page_count=1,
            ocr_status=OCR_STATUS_OCR_FAILED,
            error_code="ocr_empty",
            failure_reason="No readable text was found in the image.",
        )
    return ExtractionOutcome(
        success=True,
        method=EXTRACTION_METHOD_OCR,
        text=_truncate(text, cfg.settings.extraction_max_chars),
        page_count=1,
        ocr_status=OCR_STATUS_OCR_EXTRACTED,
    )


def extract_document(content: bytes, mime_type: str) -> ExtractionOutcome:
    """Extract text from a stored document. Never raises ExtractionError."""
    try:
        if mime_type == "application/pdf":
            return _extract_pdf(content)
        if mime_type in ("image/jpeg", "image/jpg", "image/png"):
            return _ocr_image_bytes(content)
        return ExtractionOutcome(
            success=False,
            ocr_status=OCR_STATUS_EXTRACTION_FAILED,
            error_code="unsupported_type",
            failure_reason="This file type is not supported for text extraction.",
        )
    except ExtractionError as exc:
        is_ocr = exc.code.startswith("ocr") or exc.code in (
            "page_limit_exceeded",
            "page_too_large",
            "image_too_large",
        )
        return ExtractionOutcome(
            success=False,
            ocr_status=(
                OCR_STATUS_OCR_FAILED if is_ocr else OCR_STATUS_EXTRACTION_FAILED
            ),
            error_code=exc.code,
            failure_reason=exc.message,
        )
    except Exception:  # noqa: BLE001
        return ExtractionOutcome(
            success=False,
            ocr_status=OCR_STATUS_EXTRACTION_FAILED,
            error_code="extraction_failed",
            failure_reason="Text extraction failed safely.",
        )


def _get_or_create_processing_record(
    db: Session, report_id: str
) -> DocumentProcessingRecord:
    record = (
        db.query(DocumentProcessingRecord)
        .filter(DocumentProcessingRecord.report_id == report_id)
        .first()
    )
    if record is None:
        record = DocumentProcessingRecord(report_id=report_id)
        db.add(record)
        db.flush()
    return record


def process_report_extraction(
    db: Session, report: MedicalReport, actor=None
) -> DocumentProcessingRecord:
    """Run text extraction for a report and persist a visible status."""
    record = _get_or_create_processing_record(db, report.id)
    record.processing_started_at = datetime.now(UTC)
    record.processing_completed_at = None
    record.ocr_status = OCR_STATUS_PROCESSING
    record.failure_reason = None
    record.error_code = None
    db.commit()

    content = storage_service.read_file(report.storage_key)
    if content is None:
        record.ocr_status = OCR_STATUS_EXTRACTION_FAILED
        record.error_code = "file_missing"
        record.failure_reason = "The stored report file could not be found."
        record.processing_completed_at = datetime.now(UTC)
        db.commit()
        db.refresh(record)
        record_audit(
            db,
            action="report.processing_failed",
            actor=actor,
            target_type="report",
            target_id=report.id,
            outcome="failure",
            metadata={"error_code": record.error_code},
        )
        return record

    outcome = extract_document(content, report.mime_type)
    record = _get_or_create_processing_record(db, report.id)
    record.processing_completed_at = datetime.now(UTC)
    if not outcome.success or not outcome.text:
        record.ocr_status = outcome.ocr_status
        record.error_code = outcome.error_code or "extraction_failed"
        record.failure_reason = outcome.failure_reason
        record.extraction_method = outcome.method
        db.commit()
        db.refresh(record)
        record_audit(
            db,
            action="report.processing_failed",
            actor=actor,
            target_type="report",
            target_id=report.id,
            outcome="failure",
            metadata={"error_code": record.error_code},
        )
        return record

    extraction = (
        db.query(ReportExtraction)
        .filter(ReportExtraction.report_id == report.id)
        .first()
    )
    if extraction is None:
        extraction = ReportExtraction(report_id=report.id)
        db.add(extraction)
    extraction.extraction_method = outcome.method or EXTRACTION_METHOD_PDF
    extraction.extracted_text = outcome.text
    extraction.page_count = outcome.page_count
    extraction.language_hint = cfg.settings.ocr_language
    extraction.updated_at = datetime.now(UTC)

    record.extraction_method = outcome.method
    record.ocr_status = outcome.ocr_status
    record.error_code = None
    record.failure_reason = None
    if report.upload_status == "uploaded":
        report.upload_status = "processed"
    db.commit()
    db.refresh(record)
    record_audit(
        db,
        action="report.processing_completed",
        actor=actor,
        target_type="report",
        target_id=report.id,
        metadata={
            "extraction_method": outcome.method,
            "page_count": outcome.page_count,
            "ocr_status": outcome.ocr_status,
        },
    )
    return record
