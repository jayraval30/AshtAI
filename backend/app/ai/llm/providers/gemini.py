"""
Gemini Free-Tier LLM Provider.
Interacts with Google Gemini free API tier.
"""
from typing import Any, Dict, List, Optional

import httpx

from app.ai.llm.providers.base import BaseLLMProvider
from app.config import settings


class GeminiProvider(BaseLLMProvider):
    """Google Gemini provider via REST API."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.llm_api_key or ""
        self.base_url = "https://generativelanguage.googleapis.com/v1beta/models"

    async def generate(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        json_schema: Optional[Dict[str, Any]] = None,
        timeout_seconds: float = 30.0,
    ) -> str:
        target_model = model or "gemini-1.5-flash"
        endpoint = f"{self.base_url}/{target_model}:generateContent?key={self.api_key}"

        # Convert chat messages to Gemini contents structure
        contents = []
        for msg in messages:
            role = "user" if msg["role"] in ["user", "system"] else "model"
            contents.append({
                "role": role,
                "parts": [{"text": msg["content"]}]
            })

        payload: Dict[str, Any] = {
            "contents": contents,
            "generationConfig": {
                "temperature": 0.2,
            }
        }
        if json_schema:
            payload["generationConfig"]["responseMimeType"] = "application/json"

        try:
            async with httpx.AsyncClient(timeout=timeout_seconds) as client:
                response = await client.post(endpoint, json=payload)
                if response.status_code == 429:
                    return (
                        '{"error": "rate_limit", '
                        '"message": "Free-tier rate limit reached on Gemini. Please wait a moment before trying again."}'
                    )
                response.raise_for_status()
                data = response.json()
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts:
                        return parts[0].get("text", "")
                return ""
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                return (
                    '{"error": "rate_limit", '
                    '"message": "Free-tier rate limit reached on Gemini. Please wait a moment before trying again."}'
                )
            return f'{{"error": "api_error", "message": "Gemini API error: {e.response.status_code}"}}'
        except httpx.TimeoutException:
            return '{"error": "timeout", "message": "Gemini request timed out."}'
        except Exception as e:
            return f'{{"error": "network_error", "message": "{str(e)}" }}'
