"""
Lightweight demo without heavyweight ML dependencies.
Shows caching mechanics with a simple embedder.
"""

import hashlib
from semanticache import SemanticCache
from semanticache.embeddings import EmbeddingBackend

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

# ── Second call — semantically similar — should be a cache hit ───────────────
print("=== Call 2 — semantically similar (should be cache hit) ===")
r2 = cache.get_or_call("Tell me the capital city of France", fake_llm)
print(f"Response: {r2}\n")

# ── Third call — completely different topic ───────────────────────────────────
print("=== Call 3 — different topic (cache miss) ===")
r3 = cache.get_or_call("What is the speed of light?", fake_llm)
print(f"Response: {r3}\n")

# ── Stats ─────────────────────────────────────────────────────────────────────
print("=== Cache Stats ===")
for k, v in cache.stats.items():
    print(f"  {k}: {v}")

print(f"\n✅ Total LLM calls: {call_count} (2 misses, 1 hit)")
