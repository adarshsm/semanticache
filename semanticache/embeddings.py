"""
Embedding backends for semanticache.
Swap in any backend by subclassing EmbeddingBackend.
"""

from __future__ import annotations

import abc
from typing import List


class EmbeddingBackend(abc.ABC):
    """Abstract base for embedding backends."""

    @abc.abstractmethod
    def embed(self, text: str) -> List[float]:
        """Return a unit-normalised embedding vector for *text*."""


class SentenceTransformerBackend(EmbeddingBackend):
    """
    Local embedding via sentence-transformers (no API key required).

    Install:  pip install sentence-transformers
    Default model: all-MiniLM-L6-v2  (fast, 384-dim, good quality)
    """

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise ImportError(
                "sentence-transformers is required for SentenceTransformerBackend. "
                "Install it with:  pip install sentence-transformers"
            ) from exc

        self._model = SentenceTransformer(model_name)

    def embed(self, text: str) -> List[float]:
        vec = self._model.encode(text, normalize_embeddings=True)
        return vec.tolist()


class OpenAIEmbeddingBackend(EmbeddingBackend):
    """
    Remote embedding via the OpenAI Embeddings API.

    Install:  pip install openai
    Requires: OPENAI_API_KEY environment variable (or pass api_key=).
    """

    def __init__(
        self,
        model: str = "text-embedding-3-small",
        api_key: str | None = None,
    ):
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise ImportError(
                "openai is required for OpenAIEmbeddingBackend. "
                "Install it with:  pip install openai"
            ) from exc

        import os

        self._client = OpenAI(api_key=api_key or os.environ.get("OPENAI_API_KEY"))
        self._model = model

    def embed(self, text: str) -> List[float]:
        response = self._client.embeddings.create(input=text, model=self._model)
        return response.data[0].embedding
