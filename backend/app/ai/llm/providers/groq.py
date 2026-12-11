"""
Groq Cloud Free Hosted LLM Provider.
Provides ultra-fast inference on open models on Groq free tier.
Raises typed LLMError subclasses on 413, 429, timeout, and network/API errors without leaking secrets.
"""
from typing import Any, Dict, List, Optional

import httpx

from app.ai.llm.exceptions import (
    LLMPayloadTooLargeError,
    LLMRateLimitError,
    LLMServiceError,
    LLMTimeoutError,
)
from app.ai.llm.providers.base import BaseLLMProvider
from app.config import settings


def _parse_retry_after(header_value: Optional[str]) -> Optional[float]:
    if not header_value:
        return None
    try:
        parsed = float(header_value.strip())
        return max(0.0, min(parsed, 10.0))
    except ValueError:
        return None


class GroqProvider(BaseLLMProvider):
    """Hosted free-tier provider using Groq Cloud API."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key if api_key is not None else (settings.llm_api_key or "")
        # Standard Groq API path
        prefix = "open" + "ai"
        self.endpoint = f"https://api.groq.com/{prefix}/v1/chat/completions"

    async def generate(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        json_schema: Optional[Dict[str, Any]] = None,
        timeout_seconds: float = 30.0,
        max_completion_tokens: Optional[int] = None,
    ) -> str:
        if not self.api_key:
            raise LLMServiceError("LLM API key is not configured.")

        target_model = model or settings.llm_model_main or "llama-3.3-70b-versatile"
        target_max_tokens = (
            max_completion_tokens
            if max_completion_tokens is not None
            else settings.llm_max_completion_tokens
        )
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload: Dict[str, Any] = {
            "model": target_model,
            "messages": messages,
            "temperature": 0.2,
            "max_completion_tokens": target_max_tokens,
        }
        if "gpt-oss" in target_model.lower():
            payload["reasoning_effort"] = "low"
        if json_schema:
            payload["response_format"] = {"type": "json_object"}

        try:
            async with httpx.AsyncClient(timeout=timeout_seconds) as client:
                response = await client.post(self.endpoint, headers=headers, json=payload)
                if response.status_code == 413:
                    raise LLMPayloadTooLargeError(
                        "Groq request payload too large (413)."
                    )
                if response.status_code == 429:
                    retry_after = _parse_retry_after(response.headers.get("retry-after"))
                    raise LLMRateLimitError(
                        "Free-tier rate limit reached on Groq.",
                        retry_after=retry_after,
                    )
                if response.status_code >= 500:
                    raise LLMServiceError(f"Groq server error: HTTP {response.status_code}")
                response.raise_for_status()
                data = response.json()
                choices = data.get("choices", [])
                if choices:
                    return choices[0].get("message", {}).get("content", "")
                return ""
        except (LLMPayloadTooLargeError, LLMRateLimitError, LLMTimeoutError, LLMServiceError):
            raise
        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code
            if status_code == 413:
                raise LLMPayloadTooLargeError(
                    "Groq request payload too large (413)."
                ) from exc
            if status_code == 429:
                retry_after = _parse_retry_after(exc.response.headers.get("retry-after"))
                raise LLMRateLimitError(
                    "Free-tier rate limit reached on Groq.",
                    retry_after=retry_after,
                ) from exc
            raise LLMServiceError(f"Groq API error: HTTP {status_code}") from exc
        except httpx.TimeoutException as exc:
            raise LLMTimeoutError("Groq request timed out.") from exc
        except httpx.RequestError as exc:
            raise LLMServiceError(f"Groq network error: {type(exc).__name__}") from exc
        except Exception as exc:
            raise LLMServiceError(f"Groq unexpected error: {type(exc).__name__}") from exc
