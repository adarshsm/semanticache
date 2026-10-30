"""
SemanticCache — the main public API.
"""

from __future__ import annotations

import functools
import time
from typing import Any, Callable, List, Optional, Tuple

from .embeddings import EmbeddingBackend, SentenceTransformerBackend
from .exceptions import CacheMissError
from .storage import CacheEntry, InMemoryStorage


class SemanticCache:
    """
    Semantic cache for LLM responses.

    Parameters
    ----------
    threshold : float
        Cosine similarity threshold (0–1). Higher = stricter matching.
        Recommended: 0.90–0.95 for most use-cases.
    embedding_backend : EmbeddingBackend, optional
        Embedding model to use. Defaults to SentenceTransformerBackend
        (all-MiniLM-L6-v2, local, no API key required).
    storage : storage backend, optional
        Where to persist entries. Defaults to InMemoryStorage.
        Use SQLiteStorage for persistence across restarts.

    Quick start
    -----------
    >>> from semanticache_py import SemanticCache
    >>> cache = SemanticCache(threshold=0.92)
    >>>
    >>> @cache
    ... def ask(prompt: str) -> str:
    ...     return my_llm_call(prompt)
    >>>
    >>> ask("What is the capital of France?")   # hits LLM
    >>> ask("Tell me the capital city of France")  # cache hit!
    """

    def __init__(
        self,
        threshold: float = 0.92,
        embedding_backend: Optional[EmbeddingBackend] = None,
        storage=None,
    ) -> None:
        if not 0.0 < threshold <= 1.0:
            raise ValueError("threshold must be in (0, 1]")

        self.threshold = threshold
        self._embedder: EmbeddingBackend = embedding_backend or SentenceTransformerBackend()
        self._storage = storage or InMemoryStorage()

        # Stats
        self._hits = 0
        self._misses = 0
        self._total_llm_ms = 0.0

    # ------------------------------------------------------------------
    # Core API
    # ------------------------------------------------------------------

    def lookup(self, prompt: str) -> Tuple[str, float]:
        """
        Look up a cached response for *prompt*.

        Returns
        -------
        (response, similarity) if a match is found above threshold.

        Raises
        ------
        CacheMissError if no sufficiently similar entry exists.
        """
        embedding = self._embedder.embed(prompt)
        return self._lookup(embedding)

    def _lookup(self, embedding: List[float]) -> Tuple[str, float]:
        result = self._storage.find_nearest(embedding, self.threshold)
        if result is None:
            self._misses += 1
            raise CacheMissError(f"No cache entry found above threshold {self.threshold}")
        entry, similarity = result
        self._hits += 1
        return entry.response, similarity

    def store(self, prompt: str, response: str, metadata: dict | None = None) -> None:
        """Store a new (prompt, response) pair in the cache."""
        self._store(self._embedder.embed(prompt), prompt, response, metadata)

    def _store(
        self,
        embedding: List[float],
        prompt: str,
        response: str,
        metadata: dict | None = None,
    ) -> None:
        self._storage.add(
            CacheEntry(
                prompt=prompt,
                response=response,
                embedding=embedding,
                metadata=metadata or {},
            )
        )

    def get_or_call(self, prompt: str, fn: Callable[[str], str]) -> str:
        """
        Try cache first; fall back to *fn(prompt)* on miss.
        Automatically stores the result on a cache miss.

        Example
        -------
        >>> result = cache.get_or_call("What is Python?", my_llm)
        """
        embedding = self._embedder.embed(prompt)  # embedded once, reused on miss
        try:
            response, _ = self._lookup(embedding)
            return response
        except CacheMissError:
            t0 = time.perf_counter()
            response = fn(prompt)
            self._total_llm_ms += (time.perf_counter() - t0) * 1000
            self._store(embedding, prompt, response)
            return response

    def clear(self) -> None:
        """Evict all cached entries and reset stats."""
        self._storage.clear()
        self._hits = 0
        self._misses = 0
        self._total_llm_ms = 0.0

    # ------------------------------------------------------------------
    # Decorator usage:  @cache  or  @cache(threshold=0.95)
    # ------------------------------------------------------------------

    def __call__(self, fn: Callable) -> Callable:
        """
        Use the cache instance as a decorator.

        >>> @cache
        ... def ask(prompt: str) -> str: ...
        """
        @functools.wraps(fn)
        def wrapper(prompt: str, *args: Any, **kwargs: Any) -> str:
            # Only the prompt is part of the key, so extra args would collide and
            # return a wrong cached value. Bypass the cache rather than risk that.
            if args or kwargs:
                return fn(prompt, *args, **kwargs)
            return self.get_or_call(prompt, fn)
        return wrapper

    # ------------------------------------------------------------------
    # Stats / introspection
    # ------------------------------------------------------------------

    @property
    def stats(self) -> dict:
        total = self._hits + self._misses
        return {
            "hits": self._hits,
            "misses": self._misses,
            "total_requests": total,
            "hit_rate": round(self._hits / total, 4) if total else 0.0,
            "cached_entries": len(self._storage),
            "total_llm_time_ms": round(self._total_llm_ms, 2),
        }

    def __repr__(self) -> str:
        s = self.stats
        return (
            f"SemanticCache(threshold={self.threshold}, "
            f"entries={s['cached_entries']}, "
            f"hit_rate={s['hit_rate']:.0%})"
        )
