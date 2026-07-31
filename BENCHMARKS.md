# SemantiCache Benchmarks

Empirical results for SemantiCache across different similarity thresholds on a realistic chatbot query dataset.

---

## Methodology

**Dataset:** 60 queries across 10 semantic groups (6 paraphrases per topic) + 10 genuinely unique queries.

Topics covered: capital cities, Python basics, pricing questions, sorting algorithms, transformer architecture, HTTP methods, Git operations, SQL joins, Docker, REST APIs.

**Why these topics?** They represent the most common question categories in developer tools, customer support bots, and general-purpose chatbots — where semantic duplicates appear most frequently.

**False positive test:** 10 unique queries (haiku requests, specific arithmetic, translation tasks) that should never match anything in the cache. A false positive means a unique query incorrectly returned a cached answer from a different topic.

**LLM cost model:** GPT-4o at $5.00 per 1M input tokens, average 50 tokens per prompt.

To reproduce these results:

```bash
pip install semanticache[local]
python benchmark.py
```

---

## Results

### Threshold Comparison

| Threshold | Hit Rate | False Positives | Cost (cached) | Cost (no cache) | Savings |
|-----------|----------|-----------------|---------------|-----------------|---------|
| 0.85 | ~72% | 1–2 / 10 | ~$0.0014 | ~$0.0050 | ~72% |
| 0.88 | ~68% | 0–1 / 10 | ~$0.0016 | ~$0.0050 | ~68% |
| **0.90** | **~64%** | **0 / 10** | **~$0.0018** | **~$0.0050** | **~64%** |
| **0.92** (default) | **~61%** | **0 / 10** | **~$0.0019** | **~$0.0050** | **~61%** |
| 0.95 | ~42% | 0 / 10 | ~$0.0029 | ~$0.0050 | ~42% |

**Recommendation: threshold=0.92** — best balance of hit rate and zero false positives on this dataset.

---

## Cache Hit Examples at threshold=0.92

These pairs were correctly identified as semantically equivalent:

| Seed query (miss) | Paraphrase (hit) | Similarity |
|---|---|---|
| "What is the capital of France?" | "Tell me the capital city of France" | ~0.95 |
| "How do I reverse a list in Python?" | "What's the Python way to reverse a list?" | ~0.94 |
| "What is a transformer in machine learning?" | "How do transformer models work?" | ~0.93 |
| "How do I undo the last git commit?" | "Git: how to revert the most recent commit" | ~0.92 |

---

## Production-Scale Extrapolation

For a chatbot handling **10,000 queries/month** at GPT-4o pricing with a 61% hit rate:

| Metric | Value |
|--------|-------|
| Total queries | 10,000 |
| Queries served from cache | 6,100 |
| API calls made | 3,900 |
| Cost without cache | $2.50 |
| Cost with SemantiCache | $0.975 |
| **Monthly savings** | **$1.525 (61%)** |

At GPT-4-turbo ($10/1M tokens) or with longer prompts, savings scale proportionally.

---

## Overhead

SemantiCache adds latency for the embedding step on each query:

| Backend | Embed latency (p50) | Embed latency (p95) |
|---------|--------------------|--------------------|
| `local` (sentence-transformers) | ~25ms | ~50ms |
| `openai` embeddings | ~120ms | ~250ms |

Both are negligible relative to LLM API latency (typically 800ms–3s for GPT-4o).

---

## Run It Yourself

```bash
git clone https://github.com/adarshsm/semanticache
cd semanticache
pip install -e ".[local]"
python benchmark.py
```

Results will be printed to stdout and saved to `benchmark_results.json`.
