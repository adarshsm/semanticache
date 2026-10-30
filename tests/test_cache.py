"""
Tests for semanticache core logic.
Run:  pytest tests/ -v
"""

import pytest
from semanticache_py import SemanticCache, InMemoryStorage, SQLiteStorage
from semanticache_py.exceptions import CacheMissError
from semanticache_py.storage import _cosine_similarity


# ---------------------------------------------------------------------------
# Helpers / fixtures
# ---------------------------------------------------------------------------

class FakeEmbedder:
    """Deterministic embedder that maps strings to fixed vectors."""

    _MAP = {
        "What is Python?":              [1.0, 0.0, 0.0],
        "Tell me about Python language": [0.98, 0.1, 0.0],
        "What is Java?":                 [0.0, 1.0, 0.0],
        "What is the weather today?":    [0.0, 0.0, 1.0],
    }

    def embed(self, text):
        import math
        vec = self._MAP.get(text, [0.5, 0.5, 0.0])
        # normalise
        mag = math.sqrt(sum(x * x for x in vec))
        return [x / mag for x in vec]


@pytest.fixture
def cache():
    return SemanticCache(threshold=0.90, embedding_backend=FakeEmbedder())


# ---------------------------------------------------------------------------
# cosine similarity
# ---------------------------------------------------------------------------

def test_cosine_identical():
    assert _cosine_similarity([1, 0, 0], [1, 0, 0]) == pytest.approx(1.0)


def test_cosine_orthogonal():
    assert _cosine_similarity([1, 0], [0, 1]) == pytest.approx(0.0)


def test_cosine_zero_vector():
    assert _cosine_similarity([0, 0], [1, 0]) == 0.0


# ---------------------------------------------------------------------------
# Cache miss / hit
# ---------------------------------------------------------------------------

def test_cache_miss_on_empty(cache):
    with pytest.raises(CacheMissError):
        cache.lookup("What is Python?")


def test_store_and_exact_hit(cache):
    cache.store("What is Python?", "A general-purpose programming language.")
    response, sim = cache.lookup("What is Python?")
    assert response == "A general-purpose programming language."
    assert sim == pytest.approx(1.0)


def test_semantic_hit(cache):
    cache.store("What is Python?", "A general-purpose programming language.")
    # "Tell me about Python language" is 0.98-similar per our FakeEmbedder
    response, sim = cache.lookup("Tell me about Python language")
    assert response == "A general-purpose programming language."
    assert sim > 0.90


def test_semantic_miss_below_threshold(cache):
    cache.store("What is Python?", "A general-purpose programming language.")
    # "What is the weather today?" is orthogonal
    with pytest.raises(CacheMissError):
        cache.lookup("What is the weather today?")


# ---------------------------------------------------------------------------
# get_or_call
# ---------------------------------------------------------------------------

def test_get_or_call_miss_then_hit(cache):
    call_count = {"n": 0}

    def fake_llm(prompt):
        call_count["n"] += 1
        return "Python is great."

    result1 = cache.get_or_call("What is Python?", fake_llm)
    result2 = cache.get_or_call("What is Python?", fake_llm)

    assert result1 == result2 == "Python is great."
    assert call_count["n"] == 1  # LLM called only once


# ---------------------------------------------------------------------------
# Decorator usage
# ---------------------------------------------------------------------------

def test_decorator_usage():
    c = SemanticCache(threshold=0.90, embedding_backend=FakeEmbedder())
    calls = {"n": 0}

    @c
    def ask(prompt):
        calls["n"] += 1
        return f"Answer to: {prompt}"

    r1 = ask("What is Python?")
    r2 = ask("What is Python?")
    assert r1 == r2
    assert calls["n"] == 1


# ---------------------------------------------------------------------------
# Stats
# ---------------------------------------------------------------------------

def test_stats(cache):
    cache.store("What is Python?", "Python answer.")
    cache.lookup("What is Python?")   # hit
    try:
        cache.lookup("What is the weather today?")  # miss
    except CacheMissError:
        pass

    s = cache.stats
    assert s["hits"] == 1
    assert s["misses"] == 1
    assert s["hit_rate"] == 0.5
    assert s["cached_entries"] == 1


def test_clear_resets_stats(cache):
    cache.store("What is Python?", "Answer.")
    cache.lookup("What is Python?")
    cache.clear()
    assert cache.stats["hits"] == 0
    assert cache.stats["cached_entries"] == 0


# ---------------------------------------------------------------------------
# SQLiteStorage
# ---------------------------------------------------------------------------

def test_sqlite_storage_persistence(tmp_path):
    db = tmp_path / "test.db"
    storage = SQLiteStorage(str(db))

    from semanticache_py.storage import CacheEntry
    entry = CacheEntry(prompt="hi", response="hello", embedding=[1.0, 0.0])
    storage.add(entry)
    assert len(storage) == 1

    # Re-open same DB
    storage2 = SQLiteStorage(str(db))
    assert len(storage2) == 1
    result = storage2.find_nearest([1.0, 0.0], threshold=0.99)
    assert result is not None
    assert result[0].response == "hello"


def test_sqlite_clear(tmp_path):
    db = tmp_path / "test.db"
    storage = SQLiteStorage(str(db))
    from semanticache_py.storage import CacheEntry
    storage.add(CacheEntry(prompt="x", response="y", embedding=[1.0, 0.0]))
    storage.clear()
    assert len(storage) == 0


# ---------------------------------------------------------------------------
# Regression tests
# ---------------------------------------------------------------------------

def test_cosine_rejects_dimension_mismatch():
    """Mixing embedding backends must fail loudly, not silently look similar."""
    with pytest.raises(ValueError, match="dimension mismatch"):
        _cosine_similarity([1.0, 0.0, 0.0], [1.0, 0.0, 0.0, 0.0, 0.0])


def test_switching_backend_raises_instead_of_wrong_answer(cache):
    cache.store("What is Python?", "Python answer.")

    class OtherDimEmbedder:
        def embed(self, text):
            return [1.0, 0.0, 0.0, 0.0]

    cache._embedder = OtherDimEmbedder()
    with pytest.raises(ValueError, match="dimension mismatch"):
        cache.lookup("What is Python?")


def test_decorator_does_not_serve_cached_value_for_other_args():
    c = SemanticCache(threshold=0.90, embedding_backend=FakeEmbedder())

    @c
    def ask(prompt, model):
        return f"{model}: {prompt}"

    assert ask("What is Python?", "gpt-4") == "gpt-4: What is Python?"
    # Same prompt, different model -> must not return the gpt-4 answer
    assert ask("What is Python?", "gpt-3") == "gpt-3: What is Python?"


def test_get_or_call_embeds_prompt_once():
    class CountingEmbedder(FakeEmbedder):
        calls = 0

        def embed(self, text):
            CountingEmbedder.calls += 1
            return super().embed(text)

    c = SemanticCache(threshold=0.90, embedding_backend=CountingEmbedder())
    c.get_or_call("What is Python?", lambda p: "answer")
    assert CountingEmbedder.calls == 1  # was 2: one for lookup, one for store
