"""Safe, typed errors for the AI layer. Messages never include secrets."""

from __future__ import annotations


class AIError(Exception):
    """Base AI error with a safe machine-readable category."""

    code = "ai_error"
    http_status = 503
    user_message = "AI analysis is currently unavailable."

    def __init__(self, detail: str | None = None, *, code: str | None = None):
        super().__init__(detail or self.user_message)
        if code:
            self.code = code
        self.detail = detail or self.user_message


class AIPermissionError(AIError):
    code = "forbidden"
    http_status = 403
    user_message = "You are not allowed to perform this AI action."


class AIConsentRequired(AIError):
    code = "consent_required"
    http_status = 409
    user_message = "Explicit AI-processing consent is required before analysis."


class AIConsentWithdrawn(AIError):
    code = "consent_withdrawn"
    http_status = 409
    user_message = "AI-processing consent was withdrawn. New analysis is blocked."


class AIExtractionUnavailable(AIError):
    code = "extraction_unavailable"
    http_status = 409
    user_message = "Text extraction is not available for this report."


class AINotConfigured(AIError):
    code = "ai_not_configured"
    http_status = 503
    user_message = "AI analysis is not configured on this server."


class AISimulatedModeForbidden(AIError):
    code = "simulated_mode_forbidden"
    http_status = 503
    user_message = "AI configuration was rejected for this environment."


class AIProviderTimeout(AIError):
    code = "provider_timeout"
    http_status = 504


class AIProviderUnavailable(AIError):
    code = "provider_unavailable"
    http_status = 503


class AIProviderInvalidKey(AIError):
    code = "provider_invalid_key"
    http_status = 503
    user_message = "The AI provider is not configured correctly."


class AIProviderRateLimited(AIError):
    code = "provider_rate_limited"
    http_status = 429


class AIInvalidResponse(AIError):
    code = "invalid_response"
    http_status = 502
    user_message = "The AI provider returned an invalid response."


class AIOutputRejected(AIError):
    code = "output_rejected"
    http_status = 422
    user_message = "The AI response did not meet safety or schema requirements."
