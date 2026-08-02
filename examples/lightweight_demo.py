"""
Lightweight demo without heavyweight ML dependencies.

This shows the *cache mechanics* — lookup, store, threshold, stats — using a toy
character-trigram embedder so the example runs with no model download.

Important: the toy embedder measures string overlap, not meaning. It catches near-
duplicate wording but misses real paraphrases ("Tell me the capital city of France"
scores only 0.742 against "What is the capital of France?"). For actual semantic
matching, use the default SentenceTransformerBackend — see basic_usage.py.
"""

import hashlib
from semanticache_py import SemanticCache
from semanticache_py.embeddings import EmbeddingBackend

class SimpleHashEmbedder(EmbeddingBackend):
    """
    Fast demo embedder. Uses normalized character trigrams for similarity.
    Good enough to show cache hits on similar prompts.
    """
    def embed(self, text: str) -> list[float]:
        text = text.lower().strip()
        # Extract character trigrams
        trigrams = [text[i:i+3] for i in range(len(text)-2)]
        # Hash to fixed-size vector (64-dim)
        vec = [0.0] * 64
        for tri in trigrams:
            h = int(hashlib.md5(tri.encode()).hexdigest(), 16)
            vec[h % 64] += 1.0
        # Normalize
        mag = sum(x*x for x in vec) ** 0.5
        return [x/mag if mag > 0 else 0.0 for x in vec]

# ── Setup ────────────────────────────────────────────────────────────────────
cache = SemanticCache(threshold=0.85, embedding_backend=SimpleHashEmbedder())

# Simulate an LLM call
call_count = 0

def fake_llm(prompt: str) -> str:
    global call_count
    call_count += 1
    print(f"  [LLM called #{call_count}] {prompt!r}")
    if "france" in prompt.lower():
        return "The capital of France is Paris."
    elif "light" in prompt.lower():
        return "The speed of light is approximately 299,792,458 m/s."
    return f"Mock answer for: {prompt}"


# ── First call — cache miss ───────────────────────────────────────────────────
print("=== Call 1 — cache miss (will hit LLM) ===")
r1 = cache.get_or_call("What is the capital of France?", fake_llm)
print(f"Response: {r1}\n")

# ── Second call — near-duplicate wording — cache hit (0.907) ─────────────────
print("=== Call 2 — near-duplicate wording (cache hit) ===")
r2 = cache.get_or_call("What's the capital of France?", fake_llm)
print(f"Response: {r2}\n")

# ── Third call — true paraphrase — the toy embedder MISSES this (0.742) ──────
print("=== Call 3 — real paraphrase (toy embedder misses this) ===")
r3 = cache.get_or_call("Tell me the capital city of France", fake_llm)
print(f"Response: {r3}\n")

# ── Fourth call — completely different topic ─────────────────────────────────
print("=== Call 4 — different topic (cache miss) ===")
r4 = cache.get_or_call("What is the speed of light?", fake_llm)
print(f"Response: {r4}\n")

# ── Stats ─────────────────────────────────────────────────────────────────────
print("=== Cache Stats ===")
stats = cache.stats
for k, v in stats.items():
    print(f"  {k}: {v}")

print(f"\nTotal LLM calls: {call_count} "
      f"({stats['misses']} misses, {stats['hits']} hit(s))")
print("Call 3 missed because trigram overlap != semantic similarity. "
      "The default embedder catches it.")
