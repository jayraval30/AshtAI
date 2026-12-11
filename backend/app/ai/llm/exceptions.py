"""
Custom exceptions for LLM provider and client execution.
Never embed API keys or authorization headers in exception messages.
"""


class LLMError(Exception):
    """Base exception for LLM provider or client errors."""


class LLMRateLimitError(LLMError):
    """Raised when the upstream provider returns HTTP 429 rate limiting."""

    def __init__(self, message: str = "LLM provider rate limit reached.", retry_after: float | None = None):
        super().__init__(message)
        self.retry_after = retry_after


class LLMPayloadTooLargeError(LLMError):
    """Raised when the upstream provider returns HTTP 413 Payload Too Large."""


class LLMTimeoutError(LLMError):
    """Raised when the upstream provider request times out."""


class LLMServiceError(LLMError):
    """Raised when the upstream provider fails with an API or network error."""
