"""
Provider-Agnostic LLM Client for Free-Tier Execution.
Dispatches requests to local (Ollama) or free hosted providers (Groq, Gemini, OpenRouter).
Includes retry logic, timeout enforcement, rate-limit fallback, and response caching.
"""
import asyncio
import hashlib
from typing import Any, Dict, List, Optional

from cachetools import LRUCache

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

    def __init__(self, provider_name: Optional[str] = None):
        self.provider_name = (provider_name or settings.llm_provider).lower()
        self.provider = self._resolve_provider(self.provider_name)

    def _resolve_provider(self, name: str) -> BaseLLMProvider:
        """Instantiates provider according to configured selection."""
        if name == "groq":
            return GroqProvider()
        elif name == "gemini":
            return GeminiProvider()
        elif name == "openrouter":
            return OpenRouterProvider()
        else:
            # Default to offline Ollama provider
            return OllamaProvider()

    @staticmethod
    def make_cache_key(
        question: str,
        chart_snapshot_id: str,
        language: str,
        rule_versions: str
    ) -> str:
        """Builds deterministic MD5 hash key for prediction response caching."""
        raw = f"{question.strip().lower()}:{chart_snapshot_id}:{language}:{rule_versions}"
        return hashlib.md5(raw.encode("utf-8")).hexdigest()

    async def generate(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        json_schema: Optional[Dict[str, Any]] = None,
        cache_key: Optional[str] = None,
        max_retries: int = 2,
    ) -> str:
        """
        Executes completion with automatic retry, timeout, rate limit handling, and caching.
        """
        # 1. Check response cache
        if cache_key and cache_key in _response_cache:
            return _response_cache[cache_key]

        last_error = None
        for attempt in range(max_retries + 1):
            try:
                result = await self.provider.generate(
                    messages=messages,
                    model=model,
                    json_schema=json_schema
                )

                # Check if rate limit indicator was returned in payload
                if '"error": "rate_limit"' in result:
                    return (
                        '{"interpretation": "The free-tier rate limit has been temporarily reached. '
                        'Please wait a minute before submitting another query.", '
                        '"supporting_rules": [], "sources": [], "limitations": ["Free tier rate limit reached"]}'
                    )

                # Store successful output in cache
                if cache_key and result:
                    _response_cache[cache_key] = result

                return result

            except Exception as exc:
                last_error = exc
                if attempt < max_retries:
                    await asyncio.sleep(1.0 * (attempt + 1))
                else:
                    break

        return (
            f'{{"interpretation": "Temporary service unavailability: {str(last_error)}", '
            f'"supporting_rules": [], "sources": [], "limitations": ["Inference failure"]}}'
        )

# Backward compatibility alias
LlmClient = LLMClient
