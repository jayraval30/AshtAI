"""
Provider-Agnostic LLM Client for Free-Tier Execution.
Dispatches requests to local (Ollama) or free hosted providers (Groq, Gemini, OpenRouter).
Includes exponential backoff retry logic, timeout enforcement, rate-limit handling, and caching.
"""
import asyncio
import hashlib
import json
from typing import Any, Dict, List, Optional

from cachetools import LRUCache

from app.ai.llm.exceptions import (
    LLMError,
    LLMPayloadTooLargeError,
    LLMRateLimitError,
    LLMServiceError,
    LLMTimeoutError,
)
from app.ai.llm.providers.base import BaseLLMProvider
from app.ai.llm.providers.gemini import GeminiProvider
from app.ai.llm.providers.groq import GroqProvider
from app.ai.llm.providers.ollama import OllamaProvider
from app.ai.llm.providers.openrouter import OpenRouterProvider
from app.config import settings

# In-memory LRU response cache: max 1000 items
_response_cache: LRUCache = LRUCache(maxsize=1000)


class LLMClient:
    """Unified LLM Client adhering to free-tier and local principles."""

    def __init__(
        self,
        provider_name: Optional[str] = None,
        provider: Optional[BaseLLMProvider] = None,
    ):
        self.provider_name = (provider_name or settings.llm_provider).lower()
        self.provider = provider or self._resolve_provider(self.provider_name)

    def _resolve_provider(self, name: str) -> BaseLLMProvider:
        """Instantiates provider according to configured selection."""
        if name == "groq":
            return GroqProvider()
        elif name == "gemini":
            return GeminiProvider()
        elif name == "openrouter":
            return OpenRouterProvider()
        else:
            return OllamaProvider()

    @staticmethod
    def make_cache_key(
        question: str,
        chart_snapshot_id: str,
        language: str,
        rule_versions: str,
    ) -> str:
        """Builds deterministic MD5 hash key for prediction response caching."""
        raw = f"{question.strip().lower()}:{chart_snapshot_id}:{language}:{rule_versions}"
        return hashlib.md5(raw.encode("utf-8")).hexdigest()

    @staticmethod
    def _raise_if_error_payload(raw: str) -> None:
        """Converts legacy JSON error payloads from fallback providers into typed exceptions."""
        stripped = (raw or "").strip()
        if not stripped.startswith("{") or '"error"' not in stripped:
            return
        try:
            payload = json.loads(stripped)
        except ValueError:
            return
        if not isinstance(payload, dict):
            return
        err_type = payload.get("error")
        msg = str(payload.get("message") or "LLM provider error.")
        if err_type == "rate_limit":
            raise LLMRateLimitError(msg)
        if err_type == "timeout":
            raise LLMTimeoutError(msg)
        if err_type in ("api_error", "network_error"):
            raise LLMServiceError(msg)

    async def generate_strict(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        json_schema: Optional[Dict[str, Any]] = None,
        cache_key: Optional[str] = None,
        max_retries: int = 2,
        timeout_seconds: Optional[float] = None,
        backoff_base: float = 1.0,
    ) -> str:
        """
        Executes completion with exponential backoff retries on 429/timeouts/errors.
        Raises LLMRateLimitError, LLMTimeoutError, or LLMServiceError if retries exhaust.
        """
        if cache_key and cache_key in _response_cache:
            return _response_cache[cache_key]

        effective_model = model or settings.llm_model_main
        effective_timeout = (
            timeout_seconds
            if timeout_seconds is not None
            else settings.reading_llm_timeout_seconds
        )
        last_error: Optional[Exception] = None

        for attempt in range(max_retries + 1):
            try:
                result = await self.provider.generate(
                    messages=messages,
                    model=effective_model,
                    json_schema=json_schema,
                    timeout_seconds=effective_timeout,
                )
                self._raise_if_error_payload(result)

                if cache_key and result:
                    _response_cache[cache_key] = result
                return result

            except LLMPayloadTooLargeError:
                # Re-raise immediately so caller can shrink the prompt instead of retrying identical payload
                raise
            except LLMRateLimitError as exc:
                last_error = exc
                if attempt < max_retries:
                    delay = exc.retry_after if exc.retry_after is not None else backoff_base * (2**attempt)
                    if delay > 0:
                        await asyncio.sleep(delay)
                else:
                    raise
            except (LLMTimeoutError, LLMServiceError, Exception) as exc:
                last_error = exc
                if attempt < max_retries:
                    delay = backoff_base * (2**attempt)
                    if delay > 0:
                        await asyncio.sleep(delay)
                else:
                    if isinstance(exc, LLMError):
                        raise
                    raise LLMServiceError(
                        f"LLM generation failed: {type(exc).__name__}"
                    ) from exc

        raise LLMServiceError(f"LLM generation failed: {last_error}")

    async def generate(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        json_schema: Optional[Dict[str, Any]] = None,
        cache_key: Optional[str] = None,
        max_retries: int = 2,
        timeout_seconds: Optional[float] = None,
        backoff_base: float = 1.0,
        raise_on_error: bool = False,
    ) -> str:
        """
        Executes completion with automatic retry, timeout, rate limit handling, and caching.
        """
        try:
            return await self.generate_strict(
                messages=messages,
                model=model,
                json_schema=json_schema,
                cache_key=cache_key,
                max_retries=max_retries,
                timeout_seconds=timeout_seconds,
                backoff_base=backoff_base,
            )
        except LLMRateLimitError as exc:
            if raise_on_error:
                raise
            return (
                '{"interpretation": "The free-tier rate limit has been temporarily reached. '
                'Please wait a minute before submitting another query.", '
                '"supporting_rules": [], "sources": [], "limitations": ["Free tier rate limit reached"], '
                f'"error": "{exc}"}}'
            )
        except LLMError as exc:
            if raise_on_error:
                raise
            return (
                f'{{"interpretation": "Temporary service unavailability: {str(exc)}", '
                f'"supporting_rules": [], "sources": [], "limitations": ["Inference failure"]}}'
            )


# Backward compatibility alias
LlmClient = LLMClient
