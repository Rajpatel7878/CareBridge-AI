"""Strict Pydantic schema and safety validation for AI output."""

from __future__ import annotations

import json
import re
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.services.ai import prompts
from app.services.ai.exceptions import AIInvalidResponse, AIOutputRejected

MAX_LIST_ITEMS = 20

_PAGE_FIELDS = ("page_count",)

_PROHIBITED_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\byou\s+have\s+[a-z]"), "diagnosis"),
    (re.compile(r"\bdiagnosed\s+with\b"), "diagnosis"),
    (re.compile(r"\bdiagnosis\s+is\b"), "diagnosis"),
    (re.compile(r"\bconfirmed\s+to\s+have\b"), "diagnosis"),
    (re.compile(r"\bconfirmed\s+diagnosis\b"), "diagnosis"),
    (re.compile(r"\bprescrib(?:e|ed|ing)\b"), "prescription"),
    (re.compile(r"\byou\s+should\s+take\b"), "prescription"),
    (re.compile(r"\bstop\s+taking\b"), "prescription"),
    (re.compile(r"\b(?:increase|decrease|change)\s+(?:the\s+)?dose\b"), "prescription"),
    (re.compile(r"\btake\s+\d+(?:\.\d+)?\s*(?:mg|ml|mcg|g)\b"), "prescription"),
    (re.compile(r"\bwill\s+develop\b"), "prediction"),
]
_NEGATION_WINDOW = 24
_NEGATIONS = (
    "not ",
    "never ",
    "cannot ",
    "can't ",
    "no ",
    "don't ",
    "does not ",
    "do not ",
)


class AIResponseSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SourceReference(AIResponseSchema):
    page: int | None = Field(default=None, ge=1, le=10000)
    section: str | None = Field(default=None, max_length=200)
    quote: str | None = Field(default=None, max_length=1000)


class KeyFinding(AIResponseSchema):
    statement: str = Field(min_length=1, max_length=500)
    source_page: int | None = Field(default=None, ge=1, le=10000)


class TerminologyExplanation(AIResponseSchema):
    term: str = Field(min_length=1, max_length=200)
    explanation: str = Field(min_length=1, max_length=1000)


class ExtractedValue(AIResponseSchema):
    name: str = Field(min_length=1, max_length=200)
    value: str = Field(min_length=1, max_length=200)
    unit: str | None = Field(default=None, max_length=100)
    reference_range: str | None = Field(default=None, max_length=200)
    source_page: int | None = Field(default=None, ge=1, le=10000)
    source_text: str | None = Field(default=None, max_length=1000)


class AIAnalysisOutput(AIResponseSchema):
    summary: str = Field(min_length=1, max_length=4000)
    document_type: str = Field(min_length=1, max_length=100)
    key_findings: list[KeyFinding] = Field(
        default_factory=list, max_length=MAX_LIST_ITEMS
    )
    terminology_explanations: list[TerminologyExplanation] = Field(
        default_factory=list, max_length=MAX_LIST_ITEMS
    )
    explicitly_extracted_values: list[ExtractedValue] = Field(
        default_factory=list, max_length=MAX_LIST_ITEMS
    )
    questions_for_doctor: list[str] = Field(
        default_factory=list, max_length=MAX_LIST_ITEMS
    )
    missing_information: list[str] = Field(
        default_factory=list, max_length=MAX_LIST_ITEMS
    )
    limitations: list[str] = Field(min_length=1, max_length=MAX_LIST_ITEMS)
    safety_notice: str = Field(min_length=1, max_length=500)
    source_references: list[SourceReference] = Field(
        default_factory=list, max_length=MAX_LIST_ITEMS
    )

    @field_validator(
        "questions_for_doctor", "missing_information", "limitations", mode="before"
    )
    @classmethod
    def _string_items(cls, value: Any) -> Any:
        if value is None:
            return []
        if isinstance(value, list):
            cleaned = []
            for item in value:
                if not isinstance(item, str):
                    raise ValueError("list items must be strings")  # noqa: TRY004
                text = item.strip()
                if len(text) > 1000:
                    raise ValueError("list item too long")
                if text:
                    cleaned.append(text)
            return cleaned
        return value


def _strip_code_fence(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if len(lines) >= 2 and lines[-1].strip() == "```":
            return "\n".join(lines[1:-1]).strip()
    return text


def _normalize_space(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def _is_negated(text: str, start: int) -> bool:
    prefix = text[max(0, start - _NEGATION_WINDOW) : start]
    return any(prefix.endswith(neg) or neg in prefix for neg in _NEGATIONS)


def _check_safety(text: str) -> None:
    lowered = text.lower()
    for pattern, category in _PROHIBITED_PATTERNS:
        for match in pattern.finditer(lowered):
            if not _is_negated(lowered, match.start()):
                raise AIOutputRejected(
                    code=f"prohibited_{category}",
                    detail="AI output crossed a safety boundary.",
                )


def _check_page(page: int | None, page_count: int | None) -> None:
    if page is None:
        return
    if page_count is None or page < 1 or page > page_count:
        raise AIOutputRejected(
            code="invalid_source_reference",
            detail="AI output referenced a page outside the source document.",
        )


def _check_evidence(
    output: AIAnalysisOutput, source_text: str, page_count: int | None
) -> None:
    normalized_source = _normalize_space(source_text)
    for value in output.explicitly_extracted_values:
        _check_page(value.source_page, page_count)
        if _normalize_space(value.value) not in normalized_source:
            raise AIOutputRejected(
                code="invented_value",
                detail="AI output contained a value not present in the source text.",
            )
        if (
            value.reference_range
            and _normalize_space(value.reference_range) not in normalized_source
        ):
            raise AIOutputRejected(
                code="invented_reference_range",
                detail="AI output contained a reference range not present in the source.",
            )
        if (
            value.source_text
            and _normalize_space(value.source_text) not in normalized_source
        ):
            raise AIOutputRejected(
                code="invalid_source_evidence",
                detail="AI output cited source text not present in the document.",
            )
    for finding in output.key_findings:
        _check_page(finding.source_page, page_count)
    for ref in output.source_references:
        _check_page(ref.page, page_count)
        if ref.quote and _normalize_space(ref.quote) not in normalized_source:
            raise AIOutputRejected(
                code="invalid_source_reference",
                detail="AI output cited a quote not present in the source text.",
            )


def validate_ai_output(
    raw_output: str | dict[str, Any],
    *,
    source_text: str,
    page_count: int | None,
    max_output_chars: int = 60000,
) -> AIAnalysisOutput:
    """Parse, schema-check, and safety-check raw provider output.

    Raises AIInvalidResponse for malformed output and AIOutputRejected when a
    schema or safety rule fails. Never returns partially valid content.
    """
    if isinstance(raw_output, dict):
        payload: Any = raw_output
    else:
        if not isinstance(raw_output, str):
            raise AIInvalidResponse(code="empty_output")
        raw_text = _strip_code_fence(raw_output)
        if not raw_text:
            raise AIInvalidResponse(code="empty_output")
        if len(raw_text) > max_output_chars:
            raise AIInvalidResponse(code="oversized_output")
        try:
            payload = json.loads(raw_text)
        except (ValueError, TypeError) as exc:
            raise AIInvalidResponse(code="malformed_json") from exc
    if not isinstance(payload, dict):
        raise AIInvalidResponse(code="invalid_schema")

    try:
        output = AIAnalysisOutput.model_validate(payload)
    except Exception as exc:
        raise AIInvalidResponse(code="invalid_schema") from exc

    combined = "\n".join(
        [
            output.summary,
            output.document_type,
            *(f.statement for f in output.key_findings),
            *(f"{t.term} {t.explanation}" for t in output.terminology_explanations),
            *(
                f"{v.name} {v.value} {v.unit or ''} {v.reference_range or ''}"
                for v in output.explicitly_extracted_values
            ),
            *output.questions_for_doctor,
            *output.missing_information,
            *output.limitations,
            output.safety_notice,
            *(f"{r.section or ''} {r.quote or ''}" for r in output.source_references),
        ]
    )
    _check_safety(combined)
    _check_evidence(output, source_text, page_count)
    output.safety_notice = prompts.SAFETY_NOTICE
    return output
