# ADR-0008: OCR Approach

## Decision Title
Use pypdf for readable PDFs and pytesseract for scanned PDFs/images.

## Context
OCR must handle both text-based and scanned reports.

## Options Considered
- pypdf + pytesseract (chosen).
- Cloud OCR (Google Vision, AWS Textract) deferred for cost and data residency.
- offloaded to CI pipeline.

## Decision
Use pypdf for text extraction and pytesseract (Tesseract) for OCR. Dependencies installed later; fallback logic in processing pipeline.

## Reasoning
Pure Python for pypdf; open-source Tesseract; no external API costs.

## Consequences
- Tesseract binary required.
- Accuracy varies with scan quality.

## Risks
- OCR results not verified; must be labelled as extracted.

## Future Review Conditions
- If cloud OCR becomes necessary for accuracy or scale, evaluate with data residency.
