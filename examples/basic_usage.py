"""
Basic usage example — no LLM API key required.
Demonstrates cache hits with a fake LLM.
"""

from semanticache_py import SemanticCache

# ── Setup ────────────────────────────────────────────────────────────────────
# threshold=0.92 means prompts must be at least 92% semantically similar
# to get a cache hit.  Lower = more aggressive caching.
cache = SemanticCache(threshold=0.92)

# Simulate an LLM call (replace with openai.chat.completions.create etc.)
call_count = 0

def fake_llm(prompt: str) -> str:
    global call_count
    call_count += 1
    print(f"  [LLM called #{call_count}] {prompt!r}")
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
