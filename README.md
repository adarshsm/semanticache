# semanticache 🧠💰

> **Semantic LLM response cache — cut your API costs by 40–70% with one line of code.**

Instead of only caching *exact* prompt matches, `semanticache` uses sentence embeddings to find *semantically similar* prompts and return the cached response — no repeated API calls for questions that mean the same thing.

```
"What is the capital of France?"
"Tell me the capital city of France"   ← same meaning → cache hit ✅
"France's capital — what is it?"       ← same meaning → cache hit ✅
"What is the capital of Germany?"      ← different    → LLM call  🌐
```

---

## Install

```bash
# Local embeddings (no API key needed — recommended)
pip install semanticache[local]

# OpenAI embeddings
pip install semanticache[openai]

# Both
pip install semanticache[all]
```

---

## Quick Start

### As a decorator

```python
from semanticache import SemanticCache

cache = SemanticCache(threshold=0.92)

@cache
def ask(prompt: str) -> str:
    return my_llm_api_call(prompt)   # your OpenAI / Anthropic / etc. call

ask("What is Python?")                   # hits LLM (miss)
ask("Tell me about the Python language") # cache hit ✅ — LLM never called
```

### Inline

```python
result = cache.get_or_call("What is Python?", my_llm)
```

### Manual control

```python
cache.store("What is Python?", "A general-purpose programming language.")
response, similarity = cache.lookup("Tell me about Python")
print(f"Hit! similarity={similarity:.3f}")
```

---

## Backends

### Embedding backends

| Backend | Requires | Notes |
|---|---|---|
| `SentenceTransformerBackend` *(default)* | `sentence-transformers` | Local, free, fast, no API key |
| `OpenAIEmbeddingBackend` | `openai` | Best quality, costs ~$0.00002/req |

```python
from semanticache import SemanticCache, OpenAIEmbeddingBackend

cache = SemanticCache(
    threshold=0.92,
    embedding_backend=OpenAIEmbeddingBackend(model="text-embedding-3-small"),
)
```

### Storage backends

| Backend | Notes |
|---|---|
| `InMemoryStorage` *(default)* | Fast, lost on restart |
| `SQLiteStorage` | Persistent across restarts, zero extra deps |

```python
from semanticache import SemanticCache, SQLiteStorage

cache = SemanticCache(
    threshold=0.92,
    storage=SQLiteStorage("~/.cache/my_app_cache.db"),
)
```

---

## Threshold tuning

The `threshold` parameter controls how similar two prompts must be for a cache hit.

| Threshold | Behaviour |
|---|---|
| `0.99` | Near-exact matches only |
| `0.92` *(recommended)* | Same question, slightly different wording |
| `0.85` | Same topic, different framing |
| `0.70` | Aggressive — may return wrong cached responses |

---

## Stats

```python
print(cache.stats)
# {
#   'hits': 42,
#   'misses': 8,
#   'total_requests': 50,
#   'hit_rate': 0.84,
#   'cached_entries': 8,
#   'total_llm_time_ms': 12043.5
# }
```

---

## Real-world cost savings

At 10,000 requests/day with `gpt-4o-mini` (~$0.00015/req) and an 80% cache hit rate:

| | Without cache | With cache |
|---|---|---|
| LLM calls/day | 10,000 | 2,000 |
| Cost/day | $1.50 | $0.30 |
| **Savings/month** | — | **~$36** |

Scale that to `gpt-4o` and the savings are 20×.

---

## Full OpenAI example

```python
import os
from openai import OpenAI
from semanticache import SemanticCache, OpenAIEmbeddingBackend, SQLiteStorage

client = OpenAI()
cache = SemanticCache(
    threshold=0.92,
    embedding_backend=OpenAIEmbeddingBackend(),
    storage=SQLiteStorage("~/.cache/myapp.db"),
)

@cache
def ask(prompt: str) -> str:
    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
    )
    return resp.choices[0].message.content

ask("What is machine learning?")     # LLM call
ask("Explain machine learning")      # cache hit ✅
print(cache.stats)
```

---

## Roadmap

- [ ] Async support (`async def ask`)
- [ ] FAISS / ChromaDB storage backend for millions of entries
- [ ] TTL (time-to-live) expiry per entry
- [ ] LangChain / LlamaIndex integration
- [ ] Streaming response caching

---

## Contributing

PRs welcome. Run tests with:

```bash
pip install -e ".[dev]"
pytest
```

---

## License

MIT
