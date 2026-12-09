"""
Local Multilingual Astrological Text Embedder.
Uses sentence-transformers to generate dense vector representations locally on CPU/GPU.
Fully offline; supports Gujarati, Hindi, and English without any paid API keys.
"""
import logging
from typing import List, Optional

from app.config import settings

logger = logging.getLogger(__name__)

class TextEmbedder:
    """Offline embedding generator using open-source sentence-transformers."""

    def __init__(
        self,
        model_name: Optional[str] = None,
        dimension: Optional[int] = None
    ):
        self.model_name = model_name or settings.embedding_model
        self.dimension = dimension or settings.embedding_dim
        self._model = None

    def _get_model(self):
        """Lazy-loads the SentenceTransformer model into memory."""
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
                self._model = SentenceTransformer(self.model_name, device="cpu")
            except Exception as e:
                logger.warning("sentence-transformers not initialized (%s). Using fallback vectors.", e)
                self._model = False
        return self._model

    def embed_chunks(self, texts: List[str]) -> List[List[float]]:
        """Generates embeddings for a batch of text chunks."""
        if not texts:
            return []
        model = self._get_model()
        if model and model is not False:
            embeddings = model.encode(texts, convert_to_numpy=True, normalize_embeddings=True)
            return [emb.tolist() for emb in embeddings]
        # Deterministic dimension-matching fallback for testing without pre-downloaded weights
        return [[0.0] * self.dimension for _ in texts]

    def embed_query(self, query: str) -> List[float]:
        """Generates embedding for a single user search query."""
        results = self.embed_chunks([query])
        return results[0] if results else [0.0] * self.dimension
