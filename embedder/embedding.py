"""
Embedding Module
Wraps sentence-transformers for text → vector conversion.
Model: all-MiniLM-L6-v2 (384 dimensions, runs locally, zero cost)
"""

import numpy as np
from sentence_transformers import SentenceTransformer
from config.settings import EMBEDDING_MODEL, EMBEDDING_DIM


class Embedder:
    """
    Embedding wrapper using sentence-transformers.
    Lazy-loads model on first use.
    """

    def __init__(self, model_name: str | None = None):
        self.model_name = model_name or EMBEDDING_MODEL
        self._model: SentenceTransformer | None = None

    @property
    def model(self) -> SentenceTransformer:
        """Lazy-load the model."""
        if self._model is None:
            self._model = SentenceTransformer(self.model_name)
        return self._model

    @property
    def dimension(self) -> int:
        """Return embedding dimension."""
        return EMBEDDING_DIM

    def encode(self, texts: list[str], batch_size: int = 32) -> np.ndarray:
        """
        Encode a list of texts into embeddings.

        Args:
            texts: List of strings to embed
            batch_size: Batch size for encoding

        Returns:
            np.ndarray of shape (len(texts), 384)
        """
        if not texts:
            return np.array([])

        embeddings = self.model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=False,
            normalize_embeddings=True,  # L2 normalize for cosine similarity
        )
        return embeddings

    def encode_query(self, query: str) -> list[float]:
        """
        Encode a single query string into a vector.

        Args:
            query: Query text

        Returns:
            List of floats (384-dim vector)
        """
        embedding = self.model.encode(
            [query],
            normalize_embeddings=True,
        )
        return embedding[0].tolist()
