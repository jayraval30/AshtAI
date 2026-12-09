"""
OpenRouter Free-Tier LLM Provider.
Routes requests to free open models hosted on OpenRouter.
"""
from typing import Any, Dict, List, Optional

import httpx

from app.ai.llm.providers.base import BaseLLMProvider
from app.config import settings


class OpenRouterProvider(BaseLLMProvider):
    """OpenRouter provider supporting free community models."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.llm_api_key or ""
        self.endpoint = "https://openrouter.ai/api/v1/chat/completions"

    async def generate(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        json_schema: Optional[Dict[str, Any]] = None,
        timeout_seconds: float = 30.0,
    ) -> str:
        # Default to a widely available free tier model on OpenRouter
        target_model = model or "meta-llama/llama-3.2-3b-instruct:free"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "HTTP-Referer": "https://astro-platform.local",
            "X-Title": "Astro Platform",
            "Content-Type": "application/json",
        }
        payload: Dict[str, Any] = {
            "model": target_model,
            "messages": messages,
            "temperature": 0.2,
        }
        if json_schema:
            payload["response_format"] = {"type": "json_object"}

        try:
            async with httpx.AsyncClient(timeout=timeout_seconds) as client:
                response = await client.post(self.endpoint, headers=headers, json=payload)
                if response.status_code == 429:
                    return (
                        '{"error": "rate_limit", '
                        '"message": "Free-tier rate limit reached on OpenRouter. Please wait a moment before trying again."}'
                    )
                response.raise_for_status()
                data = response.json()
                choices = data.get("choices", [])
                if choices:
                    return choices[0].get("message", {}).get("content", "")
                return ""
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                return (
                    '{"error": "rate_limit", '
                    '"message": "Free-tier rate limit reached on OpenRouter. Please wait a moment before trying again."}'
                )
            return f'{{"error": "api_error", "message": "OpenRouter API error: {e.response.status_code}"}}'
        except httpx.TimeoutException:
            return '{"error": "timeout", "message": "OpenRouter request timed out."}'
        except Exception as e:
            return f'{{"error": "network_error", "message": "{str(e)}" }}'
