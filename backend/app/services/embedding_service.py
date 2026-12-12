"""Sentence-Transformers embedding service."""

from __future__ import annotations

import threading
from typing import Sequence

import numpy as np
from sentence_transformers import SentenceTransformer

from app.utils.config import logger, settings


class EmbeddingService:
    """Singleton wrapper around SentenceTransformer for document and query embeddings."""

    def __init__(self, model_name: str | None = None) -> None:
        self.model_name = model_name or settings.embedding_model_name
        self._model: SentenceTransformer | None = None
        self._lock = threading.Lock()
        self._dimension: int = 384

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    @property
    def dimension(self) -> int:
        if self._model is not None:
            dim_fn = getattr(
                self._model, "get_embedding_dimension", self._model.get_sentence_embedding_dimension
            )
            dim = dim_fn()
            if dim:
                self._dimension = int(dim)
        return self._dimension

    def load_model(self) -> SentenceTransformer:
        if self._model is None:
            with self._lock:
                if self._model is None:
                    logger.info("Loading embedding model '%s'...", self.model_name)
                    try:
                        model = SentenceTransformer(self.model_name, local_files_only=True)
                    except Exception:
                        model = SentenceTransformer(self.model_name)
                    dim_fn = getattr(
                        model, "get_embedding_dimension", model.get_sentence_embedding_dimension
                    )
                    dim = dim_fn()
                    if dim:
                        self._dimension = int(dim)
                    self._model = model
                    logger.info("Embedding model loaded (dim=%d).", self._dimension)
        return self._model

    def embed_texts(self, texts: Sequence[str]) -> np.ndarray:
        """Generate L2-normalized float32 embeddings for a sequence of texts."""
        if not texts:
            return np.empty((0, self.dimension), dtype=np.float32)
        model = self.load_model()
        vectors = model.encode(
            list(texts),
            batch_size=32,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return np.asarray(vectors, dtype=np.float32)

    def embed_query(self, query: str) -> np.ndarray:
        """Generate a single L2-normalized float32 query embedding of shape (1, dim)."""
        return self.embed_texts([query])


embedding_service = EmbeddingService()
