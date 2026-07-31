"""
semanticache — Semantic LLM Response Cache
Drop-in caching for any LLM call using sentence embeddings.
"""

from .cache import SemanticCache
from .embeddings import EmbeddingBackend, SentenceTransformerBackend, OpenAIEmbeddingBackend
from .storage import InMemoryStorage, SQLiteStorage
from .exceptions import SemanticCacheError, CacheMissError

__version__ = "0.1.0"
__all__ = [
    "SemanticCache",
    "EmbeddingBackend",
    "SentenceTransformerBackend",
    "OpenAIEmbeddingBackend",
    "InMemoryStorage",
    "SQLiteStorage",
    "SemanticCacheError",
    "CacheMissError",
]
