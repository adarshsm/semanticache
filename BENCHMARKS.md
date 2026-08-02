# SemantiCache Benchmarks

Measured results for SemantiCache across similarity thresholds on a paraphrase dataset.

All numbers on this page are produced by `benchmark.py` and committed to
[`benchmark_results.json`](benchmark_results.json). Re-run it yourself with the
instructions at the bottom — if your output disagrees with this page, please open an issue.

---

## Methodology

**Dataset:** 60 queries total —

- 10 semantic groups × 5 phrasings each = 50 queries
  (10 "seed" queries that prime the cache + 40 paraphrases that *should* hit)
- 10 genuinely unique queries that should *never* hit

Topics: capital cities, Python list operations, pricing, sorting algorithms, transformer
architecture, HTTP methods, Git operations, SQL joins, Docker, REST APIs.

**Embedding model:** `all-MiniLM-L6-v2` via sentence-transformers, running locally.

**LLM:** a stub that counts calls — no real API calls are made. Cost is derived from the
call count, not measured against a bill.

**Cost model:** GPT-4o input pricing at $5.00 / 1M tokens, assuming 50 tokens per prompt.
This models *input* cost only; real savings also include output tokens, so these figures
are conservative for cost but ignore any embedding compute cost.

### Two different rates — don't conflate them

| Metric | Denominator | What it means |
|---|---|---|
| **Paraphrase recall** | 40 paraphrases | Of the duplicates that *could* be caught, how many were |
| **Cost reduction** | 60 total queries | Share of API calls actually avoided |

Seed queries and unique queries are misses by definition, so cost reduction is always
lower than recall. Cost reduction is the number that shows up on your bill.

---

## Results

| Threshold | Paraphrase recall | False positives | Cost (cached) | Cost (no cache) | **Cost reduction** |
|-----------|-------------------|-----------------|---------------|-----------------|--------------------|
| **0.85** | **70.0%** | **0 / 10** | **$0.0080** | $0.0150 | **46.7%** |
| 0.88 | 55.0% | 0 / 10 | $0.0095 | $0.0150 | 36.7% |
| 0.90 | 45.0% | 0 / 10 | $0.0105 | $0.0150 | 30.0% |
| 0.92 (current default) | 32.5% | 0 / 10 | $0.0118 | $0.0150 | 21.7% |
| 0.95 | 12.5% | 0 / 10 | $0.0138 | $0.0150 | 8.3% |

**Zero false positives at every threshold tested**, including the loosest.

---

## Why the default threshold is probably too strict

The interesting result isn't the hit rate — it's the *separation* between paraphrases and
unrelated queries:

| Measurement | Cosine similarity |
|---|---|
| Median seed↔paraphrase similarity | **0.856** |
| Highest seed↔paraphrase similarity | 0.986 |
| Lowest seed↔paraphrase similarity | 0.678 |
| **Highest similarity between an unrelated query and any seed** | **0.328** |

There is a wide empty band between 0.328 and 0.678. Nothing unrelated comes anywhere near
the threshold range, which is why false positives stay at zero even at 0.85 — and it
suggests thresholds below 0.85 are worth testing on a larger dataset.

The flip side: at the current 0.92 default, **most real paraphrases are missed** (32.5%
recall), because the median paraphrase only scores 0.856. `benchmark.py`'s own
recommendation logic selects **0.85**.

**Caveat:** 10 unique queries is a small false-positive sample. "Zero false positives"
here means "none in 10 attempts at each of 5 thresholds," not a guarantee. Tune the
threshold on your own traffic before trusting it in production.

---

## Where the embeddings struggle

Not every paraphrase is caught. Lexical overlap still dominates:

| Seed | Paraphrase | Similarity | Hit at 0.85? |
|---|---|---|---|
| How do I reverse a list in Python? | Reverse a list in Python | 0.986 | yes |
| What is the capital of France? | What's France's capital? | 0.977 | yes |
| How do I undo the last git commit? | Undo last commit in git | 0.935 | yes |
| What is the difference between GET and POST? | GET vs POST HTTP methods | 0.770 | no |
| What is a transformer in machine learning? | How do transformer models work? | 0.701 | no |
| What is a transformer in machine learning? | What are transformers in AI? | 0.678 | no |

The transformer group is the worst performer across the board — "what is X" and "how does
X work" are semantically close to a human but land far apart in MiniLM's embedding space.
A larger embedding model would likely close this gap; that's untested.

---

## Overhead

Every query pays for one embedding, hit or miss. Measured over 60 distinct short prompts
with the model already warm:

| Backend | p50 | p95 |
|---------|-----|-----|
| `local` (all-MiniLM-L6-v2) | **6.0 ms** | **17.3 ms** |

Measured on an Apple-silicon Mac; expect meaningfully slower figures on a cold model load
(first call includes weight loading) and on CPU-constrained hosts. The `openai` embedding
backend adds a network round-trip and has not been benchmarked here.

For comparison, a GPT-4o call typically takes 800 ms–3 s, so local embedding overhead is
roughly 0.2–2% of the latency it saves on a hit.

---

## Extrapolation

Scaling these numbers to production traffic requires assuming your query mix resembles
this 60-query set, which is a strong assumption. A support bot with heavy repetition will
do better; a code-generation tool with long, unique prompts will do considerably worse.

Rather than publish a projected monthly figure, measure yours:

```python
cache.stats  # {'hits': ..., 'misses': ..., 'hit_rate': ...}
```

---

## Run It Yourself

```bash
git clone https://github.com/adarshsm/semanticache
cd semanticache
pip install -e ".[dev]"
python benchmark.py
```

Takes about 3 minutes (the stub LLM sleeps 0.8s per simulated call). Results print to
stdout and are written to `benchmark_results.json`.

Last run: Python 3.14.6, sentence-transformers 5.6.1, macOS (arm64).
