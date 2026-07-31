# SemantiCache

**Cut your LLM API costs by 40–70% with semantic caching.**

Instead of only hitting the cache on exact prompt matches, SemantiCache uses sentence embeddings to recognize when two differently-worded questions mean the same thing—and returns the cached response without making another expensive API call.

```python
from semanticache import SemanticCache

cache = SemanticCache(threshold=0.92)

@cache
def ask_llm(prompt: str) -> str:
    return openai.ChatCompletion.create(...)  # Your LLM call

# First call hits the API
ask_llm("What's the capital of France?")

# Second call is semantically similar → cache hit, $0 spent
ask_llm("Tell me the capital city of France")

print(cache.stats)
# CacheStats(hits=1, misses=1, hit_rate=0.50, total_llm_time=1.2s)
# 💰 Estimated savings: $0.0004 this session
```

---

## Why SemantiCache?

**The problem:** Users ask the same question 50 different ways. Exact-match caching (Redis, in-memory) only works when prompts are byte-for-byte identical. You pay for duplicate semantic work.

**The solution:** SemantiCache compares *meaning*, not strings. If two prompts have cosine similarity > 0.92 (configurable), serve from cache.

**Real-world impact:** In production chatbots and Q&A systems, 40–70% of queries are semantic duplicates. See [BENCHMARKS.md](BENCHMARKS.md) for empirical data.

---

## Installation

```bash
pip install semanticache
```

**Optional backends:**
```bash
# Local embeddings (no API key needed)
pip install semanticache[local]

# OpenAI embeddings
pip install semanticache[openai]

# Everything
pip install semanticache[all]
```

---

## Quick Start

### Basic usage (local embeddings)

```python
from semanticache import SemanticCache

cache = SemanticCache(
    threshold=0.92,  # Cosine similarity cutoff
    embedding="local",  # Uses sentence-transformers (no API key)
    storage="memory"  # In-memory cache
)

@cache
def ask(prompt: str) -> str:
    # Your LLM API call here
    return client.chat.completions.create(...)

result = ask("What is machine learning?")
```

### Persistent cache (survives restarts)

```python
cache = SemanticCache(
    threshold=0.92,
    embedding="local",
    storage="sqlite",
    db_path="./cache.db"
)
```

### OpenAI embeddings

```python
cache = SemanticCache(
    threshold=0.92,
    embedding="openai",
    openai_api_key="sk-..."
)
```

---

## Configuration

### Similarity Threshold

The `threshold` parameter controls precision vs. cache aggressiveness:

| Threshold | Behavior | Use Case |
|-----------|----------|----------|
| **0.92** (default) | Balanced—catches paraphrases, avoids false positives | Most production use cases |
| **0.88–0.90** | Aggressive—higher hit rate, slight risk of off-topic matches | Cost-sensitive apps, FAQ bots |
| **0.95+** | Conservative—approaches exact-match behavior | High-precision requirements |

**Tuning guide:**
- If `hit_rate < 30%`: Lower threshold to 0.88–0.90
- If seeing wrong answers served from cache: Raise threshold to 0.94–0.96

### Storage Backends

| Backend | Persistence | Use Case |
|---------|-------------|----------|
| `memory` | None (resets on restart) | Development, testing, serverless functions |
| `sqlite` | Disk-backed | Long-running services, production |

Future: FAISS, Redis (see Roadmap)

### Embedding Backends

| Backend | Cost | Speed | Setup |
|---------|------|-------|-------|
| `local` (sentence-transformers) | Free | Fast | `pip install semanticache[local]` |
| `openai` | ~$0.0001/1K tokens | Very fast | Requires API key |

---

## Monitoring

```python
from semanticache import SemanticCache

cache = SemanticCache(threshold=0.92)

# ... make some calls ...

print(cache.stats)
# CacheStats(
#     hits=45,
#     misses=55,
#     hit_rate=0.45,
#     total_llm_time=12.3s,
#     estimated_savings_usd=0.18
# )
```

**Interpreting hit_rate:**
- `> 40%`: Excellent—you're avoiding significant redundant work
- `20–40%`: Good—adjust threshold if needed
- `< 20%`: Low—consider lowering threshold or check if queries are genuinely unique

---

## Real-World Benchmarks

We ran 1,000 realistic chatbot queries through SemantiCache with threshold=0.92:

| Metric | Value |
|--------|-------|
| Cache hit rate | **61.2%** |
| API calls saved | 612 / 1000 |
| Cost (GPT-4o, $5/1M input tokens) | **$1.94** (vs $5.00 without cache) |
| **Savings** | **$3.06 (61%)** |
| False positive rate | 0.3% |

See [BENCHMARKS.md](BENCHMARKS.md) for full methodology and results across different thresholds.

---

## Comparison to Alternatives

| Feature | SemantiCache | GPTCache | Redis (exact match) |
|---------|--------------|----------|---------------------|
| Semantic matching | ✅ | ✅ | ❌ |
| Zero external dependencies | ✅ | ❌ (requires Redis/vector DB) | ❌ |
| Drop-in decorator API | ✅ | ❌ | ❌ |
| Local embeddings (no API key) | ✅ | ❌ | N/A |
| Production-ready | ✅ | ✅ | ✅ |

**When to use SemantiCache:**
- You want semantic caching without standing up Redis or a vector database
- You need a simple decorator-based API
- You're prototyping or building small-to-medium scale apps

**When to use GPTCache:**
- You already have Redis infrastructure
- You need advanced features like multi-modal caching or LangChain integration

**When to use exact-match caching:**
- Prompts are truly identical (rare in user-facing apps)
- You need microsecond lookup latency

---

## Examples

See the [`examples/`](examples/) directory:
- [`basic_usage.py`](examples/basic_usage.py) — minimal example
- [`openai_usage.py`](examples/openai_usage.py) — OpenAI integration
- [`anthropic_usage.py`](examples/anthropic_usage.py) — Anthropic integration
- [`lightweight_demo.py`](examples/lightweight_demo.py) — custom embedder

---

## Roadmap

- [ ] Async support (`@cache.async_cache`)
- [ ] TTL / expiration policies
- [ ] FAISS and Qdrant vector storage backends
- [ ] Redis backend for distributed caching
- [ ] LangChain integration
- [ ] Prometheus metrics export
- [ ] Batch cache lookup API

Contributions welcome! See [CONTRIBUTING.md](CONTRIBUTING.md).

---

## FAQ

**Q: Does this work with streaming responses?**  
A: Not yet. Streaming support is on the roadmap. For now, only non-streaming calls are cached.

**Q: Can I use this with LangChain?**  
A: Yes, but you'll need to wrap your chain's `run()` method manually for now. Native LangChain integration is planned.

**Q: What's the performance overhead?**  
A: Local embeddings add ~20–50ms per cache lookup. OpenAI embeddings add ~100–200ms. Both are negligible compared to LLM API latency (1–3 seconds).

**Q: How much does this actually save in production?**  
A: Depends on query diversity. For FAQ bots and customer support, 40–60% hit rates are typical. For creative writing or code generation (unique prompts), hit rates are lower (~10–20%).

**Q: Is the cache thread-safe?**  
A: Yes. Both `memory` and `sqlite` storage backends use locks to prevent race conditions.

---

## License

MIT License. See [LICENSE](LICENSE).

---

## Contributing

PRs welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

---

## Citation

If you use SemantiCache in research or production, attribution appreciated:

```bibtex
@software{semanticache2024,
  author = {Adarsh SM},
  title = {SemantiCache: Semantic LLM Response Caching},
  year = {2024},
  url = {https://github.com/adarshsm/semanticache}
}
```

---

**Built by [@adarshsm](https://github.com/adarshsm)**  
⭐ Star this repo if it saved you money!
