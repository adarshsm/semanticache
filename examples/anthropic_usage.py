"""
Anthropic Claude example.
Requires:  pip install anthropic  and  ANTHROPIC_API_KEY set.
"""

import os
from anthropic import Anthropic
from semanticache_py import SemanticCache, SQLiteStorage

client = Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

# Use default local embeddings + persistent storage
cache = SemanticCache(
    threshold=0.92,
    storage=SQLiteStorage("~/.cache/semanticache_anthropic.db"),
)


def ask_claude(prompt: str) -> str:
    message = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text


# Wrap with cache
cached_ask = cache(ask_claude)

if __name__ == "__main__":
    print("First call (cache miss):")
    print(cached_ask("What is quantum computing?"))
    print("\nSecond call (similar prompt, should hit cache):")
    print(cached_ask("Explain quantum computing"))
    print("\n" + "="*60)
    print(cache.stats)
    print(f"\nCache hit rate: {cache.stats['hit_rate']:.0%}")
