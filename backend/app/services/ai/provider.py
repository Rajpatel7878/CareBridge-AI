"""Isolated AI provider layer.

GeminiProvider uses the official Google GenAI Python SDK. The API key is read
from backend configuration only and is never logged, returned, or sent to the
frontend. SimulatedProvider is an explicit development mode.
"""

from __future__ import annotations

import json
import logging
import time
from abc import ABC, abstractmethod

from app.core import config as cfg
from app.services.ai import prompts
from app.services.ai.exceptions import (
    AIInvalidResponse,
    AINotConfigured,
    AIProviderInvalidKey,
    AIProviderRateLimited,
    AIProviderTimeout,
    AIProviderUnavailable,
    AISimulatedModeForbidden,
)

logger = logging.getLogger(__name__)


class AIProvider(ABC):
    provider_name: str
    model_name: str
    mode: str  # "real" or "simulated"

    @abstractmethod
    def analyze(self, *, extracted_text: str, page_count: int | None) -> str:
        """Return raw JSON text for the report explanation."""


class GeminiProvider(AIProvider):
    provider_name = "gemini"

    def __init__(
        self,
        *,
        api_key: str,
        model_name: str,
        timeout_seconds: float = 30.0,
        max_retries: int = 1,
        max_output_chars: int = 60000,
    ):
        if not api_key:
            raise AINotConfigured()
        self._api_key = api_key
        self.model_name = model_name
        self.mode = "real"
        self.timeout_seconds = timeout_seconds
        self.max_retries = max(0, min(2, max_retries))
        self.max_output_chars = max_output_chars

    def _call_once(self, system_prompt: str, user_prompt: str) -> str:
        try:
            from google import genai
            from google.genai import types
        except ImportError as exc:
            raise AIProviderUnavailable(
                "AI SDK is not installed.", code="provider_unavailable"
            ) from exc

        try:
            client = genai.Client(
                api_key=self._api_key,
                http_options=types.HttpOptions(
                    timeout=int(self.timeout_seconds * 1000)
                ),
            )
            response = client.models.generate_content(
                model=self.model_name,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    response_mime_type="application/json",
                    temperature=0.1,
                    max_output_tokens=4096,
                ),
            )
        except Exception as exc:
            raise self._classify_error(exc) from exc

        text = getattr(response, "text", None)
        if not isinstance(text, str) or not text.strip():
            raise AIInvalidResponse(code="empty_output")
        if len(text) > self.max_output_chars:
            raise AIInvalidResponse(code="oversized_output")
        return text

    @staticmethod
    def _classify_error(exc: Exception) -> Exception:
        message = str(exc).lower()
        code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
        if "timeout" in message or "deadline" in message or "timed out" in message:
            return AIProviderTimeout("AI provider timed out.", code="provider_timeout")
        if (
            code in (401, 403)
            or "api key" in message
            or "api_key" in message
            or "unauthenticated" in message
            or "permission denied" in message
            or "401" in message
            or "403" in message
        ):
            return AIProviderInvalidKey(
                "AI provider rejected its credentials.", code="provider_invalid_key"
            )
        if (
            code == 429
            or "429" in message
            or "rate limit" in message
            or "quota" in message
            or "resource_exhausted" in message
        ):
            return AIProviderRateLimited(
                "AI provider rate limit reached.", code="provider_rate_limited"
            )
        return AIProviderUnavailable(
            "AI provider is unavailable.", code="provider_unavailable"
        )

    def analyze(self, *, extracted_text: str, page_count: int | None) -> str:
        user_prompt = prompts.build_user_prompt(extracted_text, page_count)
        transient = (AIProviderTimeout, AIProviderUnavailable)
        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                return self._call_once(prompts.SYSTEM_PROMPT, user_prompt)
            except transient as exc:
                last_error = exc
                if attempt < self.max_retries:
                    time.sleep(0.1 * (attempt + 1))
                    continue
                raise
            except Exception:
                raise
        raise last_error or AIProviderUnavailable()


class SimulatedProvider(AIProvider):
    """Explicit synthetic provider. Never calls Gemini and never invents facts."""

    provider_name = "simulated"
    model_name = "simulated-synthetic-v1"
    mode = "simulated"

    def analyze(self, *, extracted_text: str, page_count: int | None) -> str:
        payload = {
            "summary": (
                f"{prompts.SIMULATED_LABEL} This synthetic example shows where an AI "
                "explanation would appear. No real document was interpreted and no "
                "clinical findings were generated."
            ),
            "document_type": "simulated-synthetic-example",
            "key_findings": [],
            "terminology_explanations": [],
            "explicitly_extracted_values": [],
            "questions_for_doctor": [
                "Ask your doctor to explain anything in your report that is unclear."
            ],
            "missing_information": [
                "Simulated mode does not read or interpret real patient documents."
            ],
            "limitations": [
                (
                    f"{prompts.SIMULATED_LABEL} Simulated output is for development "
                    "and interface testing only."
                ),
                "Simulated output must not be used with real patient data.",
            ],
            "safety_notice": prompts.SAFETY_NOTICE,
            "source_references": [],
        }
        return json.dumps(payload)


def get_provider() -> AIProvider:
    """Build the configured provider. Production rejects simulated mode."""
    settings = cfg.settings
    if settings.environment == "production" and settings.ai_simulated_mode:
        logger.error("AI simulated mode rejected in production")
        raise AISimulatedModeForbidden()
    if settings.ai_simulated_mode:
        logger.info("AI provider: simulated mode (explicit development mode)")
        return SimulatedProvider()
    if not settings.gemini_api_key:
        logger.warning("AI provider unavailable: GEMINI_API_KEY is not configured")
        raise AINotConfigured()
    return GeminiProvider(
        api_key=settings.gemini_api_key,
        model_name=settings.gemini_model,
        timeout_seconds=settings.ai_timeout_seconds,
        max_retries=settings.ai_max_retries,
        max_output_chars=settings.ai_max_output_chars,
    )
