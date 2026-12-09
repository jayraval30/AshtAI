"""
Local Cross-Encoder and Hybrid Scoring Reranker.
When RERANKER_ENABLED=false (default), ranks purely by combined vector and full-text score.
When enabled, uses a local offline cross-encoder with zero external API calls.
"""
import logging
from typing import Any, Dict, List, Optional

from app.config import settings

logger = logging.getLogger(__name__)

class Reranker:
    """Free, local reranker for retrieved astrological knowledge chunks."""

    def __init__(self, enabled: Optional[bool] = None, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
        self.enabled = settings.reranker_enabled if enabled is None else enabled
        self.model_name = model_name
        self._cross_encoder = None

    def _get_cross_encoder(self):
        """Lazy-loads local cross encoder if enabled."""
        if not self.enabled:
            return None
        if self._cross_encoder is None:
            try:
                from sentence_transformers import CrossEncoder
                self._cross_encoder = CrossEncoder(self.model_name)
            except Exception as e:
                logger.warning("Local CrossEncoder unavailable (%s). Falling back to combined score.", e)
                self._cross_encoder = False
        return self._cross_encoder

    def rerank(self, query: str, candidates: List[Dict[str, Any]], top_n: int = 3) -> List[Dict[str, Any]]:
        """
        Reranks candidates.
        If reranker is disabled, sorts candidates by combined vector + BM25 full-text score.
        If reranker is enabled, computes cross-attention scores between query and chunk texts.
        """
        if not candidates:
            return []

        encoder = self._get_cross_encoder()
        if self.enabled and encoder and encoder is not False:
            try:
                pairs = [[query, c.get("chunk_text", "")] for c in candidates]
                scores = encoder.predict(pairs)
                for cand, score in zip(candidates, scores):
                    cand["rerank_score"] = float(score)
                candidates.sort(key=lambda x: x.get("rerank_score", 0.0), reverse=True)
                return candidates[:top_n]
            except Exception as e:
                logger.error("Error during cross-encoder prediction: %s", e)

        # Default free mode: rank by combined vector and full-text score
        candidates.sort(
            key=lambda c: c.get("combined_score", c.get("vector_score", 0.0) * 0.7 + c.get("text_score", 0.0) * 0.3),
            reverse=True
        )
        return candidates[:top_n]
