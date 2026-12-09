"""
Ollama Local LLM Provider.
Enables 100% offline, free local execution with Ollama.
Default provider for Astro Platform.
"""
from typing import Any, Dict, List, Optional

import httpx

from app.ai.llm.providers.base import BaseLLMProvider
from app.config import settings


class OllamaProvider(BaseLLMProvider):
    """Local provider using Ollama HTTP API."""

    def __init__(self, base_url: Optional[str] = None):
        self.base_url = (base_url or settings.ollama_base_url).rstrip("/")

    async def generate(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        json_schema: Optional[Dict[str, Any]] = None,
        timeout_seconds: float = 60.0,
    ) -> str:
        target_model = model or settings.llm_model_main
        endpoint = f"{self.base_url}/api/chat"
        payload: Dict[str, Any] = {
            "model": target_model,
            "messages": messages,
            "stream": False,
        }
        if json_schema:
            payload["format"] = "json"

        try:
            async with httpx.AsyncClient(timeout=timeout_seconds) as client:
                response = await client.post(endpoint, json=payload)
                if response.status_code == 429:
                    return '{"error": "rate_limit", "message": "Local concurrency limit reached in Ollama. Please wait a moment."}'
                response.raise_for_status()
                data = response.json()
                return data.get("message", {}).get("content", "")
        except httpx.ConnectError:
            # Fallback stub when Ollama daemon is not running in development
            return (
                '{"interpretation": "[Ollama local service is offline. Start ollama with `ollama run llama3:8b` or switch LLM_PROVIDER=groq for hosted free tier]", '
                '"supporting_rules": [], "sources": []}'
            )
        except httpx.TimeoutException:
            return '{"error": "timeout", "message": "Ollama inference timed out. Consider using a smaller model."}'
