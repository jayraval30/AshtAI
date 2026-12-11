"""
AI Pipeline Orchestrators.
Provides ChartReadingOrchestrator for grounded, multilingual, safety-checked chart readings
with explicit 413 payload-too-large shrinking, retry, and deterministic fallback.
"""
from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, Optional, Tuple

from pydantic import ValidationError

from app.ai.llm.client import LLMClient
from app.ai.llm.exceptions import (
    LLMError,
    LLMPayloadTooLargeError,
    LLMRateLimitError,
    LLMServiceError,
    LLMTimeoutError,
)
from app.ai.pipeline.compose import (
    COMPACT_RETRY_MAX_FACTORS,
    DEFAULT_MAX_FACTORS,
    PROMPT_VERSION,
    build_deterministic_fallback,
    compose_correction_prompt,
    compose_reading_prompt,
)
from app.ai.pipeline.factors import build_chart_evidence
from app.ai.pipeline.translate import (
    format_factor_label,
    format_output_language,
    get_disclaimer,
    normalize_lang,
)
from app.ai.pipeline.validate import validate_reading_output
from app.ai.safety.policy import evaluate_safety_policy
from app.ai.schemas.reading import (
    ALLOWED_FOCUSES,
    ChartEvidence,
    ChartReadingContent,
    ReadingClaim,
)
from app.config import settings

logger = logging.getLogger(__name__)


class UnsafeRequestError(Exception):
    """Raised when a user focus or prompt violates safety policy."""


class InvalidFocusError(Exception):
    """Raised when the requested reading focus is not one of the supported values."""


class LLMServiceUnavailableError(Exception):
    """Raised when upstream LLM provider is rate-limited, timed out, or unreachable."""


def _strip_markdown_fences(raw: str) -> str:
    text = (raw or "").strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, re.IGNORECASE)
    if fence_match:
        return fence_match.group(1).strip()
    return text


def _parse_reading_json(raw: str, language: str) -> ChartReadingContent:
    cleaned = _strip_markdown_fences(raw)
    data = json.loads(cleaned)
    if not isinstance(data, dict):
        raise ValueError("LLM output must be a JSON object.")
    if not str(data.get("disclaimer", "")).strip():
        data["disclaimer"] = get_disclaimer(language)
    return ChartReadingContent.model_validate(data)


def _enrich_claim(
    claim: ReadingClaim,
    evidence: ChartEvidence,
    language: str,
) -> ReadingClaim:
    labels = [
        format_factor_label(fid, evidence.parashari_factors.get(fid, {}), language)
        for fid in claim.evidence
    ]
    return ReadingClaim(
        text=format_output_language(claim.text, language),
        evidence=list(claim.evidence),
        evidence_labels=labels,
    )


def _enrich_reading(
    reading: ChartReadingContent,
    evidence: ChartEvidence,
    language: str,
) -> ChartReadingContent:
    return ChartReadingContent(
        summary=_enrich_claim(reading.summary, evidence, language),
        personality=_enrich_claim(reading.personality, evidence, language),
        current_period=_enrich_claim(reading.current_period, evidence, language),
        strengths=[_enrich_claim(item, evidence, language) for item in reading.strengths],
        challenges=[_enrich_claim(item, evidence, language) for item in reading.challenges],
        suggestions=[_enrich_claim(item, evidence, language) for item in reading.suggestions],
        disclaimer=format_output_language(reading.disclaimer, language),
    )


class ChartReadingOrchestrator:
    """Orchestrates grounded AI chart reading with 413 shrink-retry, validation retry, and fallback."""

    def __init__(self, llm_client: Optional[LLMClient] = None):
        self.llm_client = llm_client or LLMClient()

    def validate_request(self, focus: str, language: str) -> Tuple[str, str]:
        """Validates safety and focus value before reading generation or cache lookup."""
        lang = normalize_lang(language)
        safety = evaluate_safety_policy(focus, language=lang)
        if not safety["is_safe"]:
            raise UnsafeRequestError(
                safety.get("remediation_message")
                or "This request cannot be fulfilled under safety guidelines."
            )
        normalized_focus = (focus or "general").strip().lower()
        if normalized_focus not in ALLOWED_FOCUSES:
            raise InvalidFocusError(
                f"Invalid focus '{focus}'. Allowed values: {', '.join(ALLOWED_FOCUSES)}."
            )
        return normalized_focus, lang

    async def generate_reading(
        self,
        chart_snapshot: Dict[str, Any],
        language: str = "en",
        focus: str = "general",
    ) -> Tuple[ChartReadingContent, ChartEvidence, bool, str]:
        """
        Generates, validates, retries once on 413 (with smaller top-8 factors) or
        validation failure, and falls back deterministically.
        Raises LLMServiceUnavailableError only on network/auth/timeout/429 exhaustion.
        """
        normalized_focus, lang = self.validate_request(focus, language)
        evidence = build_chart_evidence(chart_snapshot, focus=normalized_focus)

        active_max_factors = DEFAULT_MAX_FACTORS
        messages = compose_reading_prompt(
            evidence,
            focus=normalized_focus,
            language=lang,
            max_factors=active_max_factors,
        )

        try:
            raw_output = await self._call_llm(messages)
        except LLMPayloadTooLargeError:
            logger.warning(
                "LLM returned 413 Payload Too Large; retrying once with top %d factors.",
                COMPACT_RETRY_MAX_FACTORS,
            )
            active_max_factors = COMPACT_RETRY_MAX_FACTORS
            compact_messages = compose_reading_prompt(
                evidence,
                focus=normalized_focus,
                language=lang,
                max_factors=active_max_factors,
                max_prompt_tokens=min(settings.llm_max_prompt_tokens, 1600),
            )
            try:
                raw_output = await self._call_llm(compact_messages)
            except LLMPayloadTooLargeError:
                logger.warning(
                    "LLM returned 413 again after compact retry; returning deterministic fallback."
                )
                return self._build_fallback(evidence, normalized_focus, lang)

        violations = []
        try:
            parsed = _parse_reading_json(raw_output, lang)
            parsed = _enrich_reading(parsed, evidence, lang)
            is_valid, violations = validate_reading_output(parsed, evidence, language=lang)
            if is_valid:
                return parsed, evidence, False, PROMPT_VERSION
        except (ValueError, json.JSONDecodeError, ValidationError) as exc:
            violations = [f"Invalid JSON structure: {exc}"]

        # Retry once with a corrective prompt
        retry_messages = compose_correction_prompt(
            evidence=evidence,
            focus=normalized_focus,
            language=lang,
            invalid_output=raw_output,
            violations=violations,
            max_factors=active_max_factors,
        )
        try:
            retry_output = await self._call_llm(retry_messages)
        except LLMPayloadTooLargeError:
            logger.warning(
                "LLM returned 413 during corrective retry; returning deterministic fallback."
            )
            return self._build_fallback(evidence, normalized_focus, lang)

        try:
            retry_parsed = _parse_reading_json(retry_output, lang)
            retry_parsed = _enrich_reading(retry_parsed, evidence, lang)
            retry_valid, _ = validate_reading_output(retry_parsed, evidence, language=lang)
            if retry_valid:
                return retry_parsed, evidence, False, PROMPT_VERSION
        except (ValueError, json.JSONDecodeError, ValidationError):
            pass

        return self._build_fallback(evidence, normalized_focus, lang)

    @staticmethod
    def _build_fallback(
        evidence: ChartEvidence,
        focus: str,
        language: str,
    ) -> Tuple[ChartReadingContent, ChartEvidence, bool, str]:
        fallback = build_deterministic_fallback(
            evidence=evidence,
            focus=focus,
            language=language,
        )
        fallback = _enrich_reading(fallback, evidence, language)
        return fallback, evidence, True, PROMPT_VERSION

    async def _call_llm(self, messages: list[Dict[str, str]]) -> str:
        try:
            return await self.llm_client.generate_strict(
                messages=messages,
                model=settings.llm_model_main,
                json_schema={"type": "json_object"},
                max_retries=2,
                timeout_seconds=settings.reading_llm_timeout_seconds,
            )
        except LLMPayloadTooLargeError:
            raise
        except LLMRateLimitError as exc:
            raise LLMServiceUnavailableError(
                "AI reading service is temporarily rate-limited on the free tier. Please try again shortly."
            ) from exc
        except LLMTimeoutError as exc:
            raise LLMServiceUnavailableError(
                "AI reading service timed out. Please try again shortly."
            ) from exc
        except (LLMServiceError, LLMError) as exc:
            raise LLMServiceUnavailableError(
                "AI reading service is temporarily unavailable. Please try again later."
            ) from exc


class PipelineOrchestrator:
    """Legacy orchestrator placeholder retained for /ask compatibility."""

    def __init__(self):
        pass

    def run(
        self,
        user_question: str,
        chart_snapshot: Dict[str, Any],
        language: str = "en",
    ) -> Dict[str, Any]:
        return {}
