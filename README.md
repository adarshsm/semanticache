# SemantiCache

**Stop paying twice for the same question, asked differently.**

On the included 60-query benchmark, SemantiCache avoids **47% of API calls at threshold
0.85 with zero false positives** ([measured, not projected](BENCHMARKS.md)).

Instead of only hitting the cache on exact prompt matches, SemantiCache uses sentence embeddings to recognize when two differently-worded questions mean the same thing—and returns the cached response without making another expensive API call.

```python
from semanticache_py import SemanticCache

cache = SemanticCache(threshold=0.92)

@cache
def ask_llm(prompt: str) -> str:
    return openai.ChatCompletion.create(...)  # Your LLM call

# First call hits the API
ask_llm("What's the capital of France?")

# Second call is semantically similar → cache hit, $0 spent
ask_llm("Tell me the capital city of France")

print(cache.stats)
# {'hits': 1, 'misses': 1, 'total_requests': 2, 'hit_rate': 0.5,
#  'cached_entries': 1, 'total_llm_time_ms': 1203.4}
```

(Those two phrasings score 0.924 cosine similarity — just above the 0.92 default.)

---

## Why SemantiCache?

**The problem:** Users ask the same question 50 different ways. Exact-match caching (Redis, in-memory) only works when prompts are byte-for-byte identical. You pay for duplicate semantic work.

**The solution:** SemantiCache compares *meaning*, not strings. If two prompts have cosine similarity > 0.92 (configurable), serve from cache.

**How much it helps** depends entirely on how repetitive your traffic is. On the included
paraphrase benchmark it avoids 47% of calls; on a workload of long, genuinely unique
prompts it would save close to nothing. See [BENCHMARKS.md](BENCHMARKS.md) for the full
methodology, the raw numbers, and the cases where it fails.

---

## Installation

```bash
pip install semanticache-py
```

**Optional backends:**
```bash
# Local embeddings (no API key needed)
pip install semanticache-py[local]

# OpenAI embeddings
pip install semanticache-py[openai]

# Everything
pip install semanticache-py[all]
```

---

## Quick Start

### Basic usage (local embeddings)

```python
from semanticache_py import SemanticCache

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
| `local` (sentence-transformers) | Free | Fast | `pip install semanticache-py[local]` |
| `openai` | ~$0.0001/1K tokens | Very fast | Requires API key |

---

## Monitoring

```python
from semanticache_py import SemanticCache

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

## Benchmarks

60 queries — 10 topics × 5 phrasings, plus 10 unrelated queries to catch false positives.
Run `python benchmark.py` to reproduce; raw output is committed in
[`benchmark_results.json`](benchmark_results.json).

| Threshold | Paraphrases caught | False positives | API calls avoided |
|-----------|--------------------|-----------------|-------------------|
| **0.85** | **70.0%** | **0 / 10** | **46.7%** |
| 0.90 | 45.0% | 0 / 10 | 30.0% |
| 0.92 (default) | 32.5% | 0 / 10 | 21.7% |
| 0.95 | 12.5% | 0 / 10 | 8.3% |

Unrelated queries never scored above **0.328** similarity against anything in the cache,
while real paraphrases averaged **0.856** — a wide safety margin that suggests the 0.92
default is stricter than it needs to be.

See [BENCHMARKS.md](BENCHMARKS.md) for methodology, per-threshold detail, and the
paraphrase types that are currently missed.

---

## Comparison to Alternatives

| | SemantiCache | GPTCache | Redis (exact match) |
|---------|--------------|----------|---------------------|
| Semantic matching | ✅ | ✅ | ❌ |
| Local embeddings, no API key | ✅ | ✅ (ONNX / SentenceTransformers) | N/A |
| Runs with no external service | ✅ | ✅ (SQLite + FAISS) | ❌ |
| Required dependencies | none | many | Redis server |
| Decorator-first API | ✅ | adapter / patching model | ❌ |
| Size | ~18 KB, 5 modules | full framework | N/A |
| Maturity | alpha, new | 8k★, battle-tested | industry standard |
| Last release | active | 0.1.44 (Aug 2024) | active |

GPTCache is the more capable and far more proven library — it supports multi-modal
caching, LangChain and llama_index integrations, and a range of vector stores. If you need
those, use it.

**When SemantiCache might suit you better:**
- You want one small dependency-free module you can read end to end, not a framework
- A decorator over your existing LLM function is the whole integration you want
- You'd rather track a project that is actively taking patches today

**Honest caveat:** this library is new and alpha-stage. GPTCache has years of production
use behind it. Choose accordingly.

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
A: Local embeddings measured at 6ms p50 / 17ms p95 per lookup on an Apple-silicon Mac (see [BENCHMARKS.md](BENCHMARKS.md)); slower on CPU-constrained hosts. The OpenAI embedding backend adds a network round-trip and hasn't been benchmarked. Either way it's small next to LLM latency of 1–3 seconds.

**Q: How much does this actually save in production?**  
A: Entirely dependent on query diversity, and I don't have production deployments to cite yet — only the benchmark in this repo, which avoids 47% of calls at threshold 0.85 on a deliberately paraphrase-heavy dataset. Treat that as an upper-ish bound for repetitive FAQ-style traffic, and expect far less for creative writing or code generation where prompts are genuinely unique. Measure `cache.stats` on your own workload before relying on a number.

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
@software{semanticache2026,
  author = {Adarsh SM},
  title = {SemantiCache: Semantic LLM Response Caching},
  year = {2026},
  url = {https://github.com/adarshsm/semanticache}
}
```

---

**Built by [@adarshsm](https://github.com/adarshsm)**  
⭐ Star this repo if it saved you money!
