class SemanticCacheError(Exception):
    """Base exception for semanticache."""


class CacheMissError(SemanticCacheError):
    """Raised when no sufficiently similar cached entry is found."""
