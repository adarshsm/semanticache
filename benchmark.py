"""
SemantiCache benchmark script.

Run this against your own repo after `pip install semanticache-py[local]`:
    python semanticache_benchmark.py

It uses zero real API calls — a fake LLM tracks how many times it would
have been called. Results are printed to stdout and written to results.json.
"""

import json
import time
import random
from dataclasses import dataclass, field, asdict
from typing import Callable

# ---------------------------------------------------------------------------
# Fake LLM — stands in for OpenAI / Anthropic during benchmarking
# ---------------------------------------------------------------------------

LLM_CALL_COUNT = 0
LLM_LATENCY_S = 0.0
FAKE_LATENCY_PER_CALL = 0.8  # seconds — realistic p50 for GPT-4o


def fake_llm(prompt: str) -> str:
    global LLM_CALL_COUNT, LLM_LATENCY_S
    LLM_CALL_COUNT += 1
    time.sleep(FAKE_LATENCY_PER_CALL)
    LLM_LATENCY_S += FAKE_LATENCY_PER_CALL
    return f"[LLM response for: {prompt[:40]}]"


# ---------------------------------------------------------------------------
# Representative query dataset — covers typical chatbot / Q&A patterns
# Each group contains semantically equivalent paraphrases of one underlying
# question, plus a set of genuinely distinct queries to test false positives.
# ---------------------------------------------------------------------------

SEMANTIC_GROUPS = [
    # Group 1 — capital cities
    [
        "What is the capital of France?",
        "Tell me the capital city of France",
        "Which city is the capital of France?",
        "What's France's capital?",
        "Capital of France?",
    ],
    # Group 2 — Python basics
    [
        "How do I reverse a list in Python?",
        "What's the Python way to reverse a list?",
        "Reverse a list in Python",
        "How to flip a list in Python?",
        "Python list reversal",
    ],
    # Group 3 — pricing
    [
        "How much does GPT-4o cost per token?",
        "What is the price of GPT-4o?",
        "GPT-4o pricing per 1M tokens",
        "How expensive is GPT-4o?",
        "What does it cost to use GPT-4o?",
    ],
    # Group 4 — sorting
    [
        "What is quicksort?",
        "Explain the quicksort algorithm",
        "How does quicksort work?",
        "Describe quicksort",
        "Quicksort algorithm explanation",
    ],
    # Group 5 — transformers
    [
        "What is a transformer in machine learning?",
        "Explain transformer architecture",
        "How do transformer models work?",
        "What are transformers in AI?",
        "Transformer neural network explained",
    ],
    # Group 6 — HTTP basics
    [
        "What is the difference between GET and POST?",
        "GET vs POST HTTP methods",
        "How do GET and POST differ?",
        "Explain GET and POST requests",
        "What's the difference between HTTP GET and POST?",
    ],
    # Group 7 — Git
    [
        "How do I undo the last git commit?",
        "Undo last commit in git",
        "Git: how to revert the most recent commit",
        "Reverting the last commit in git",
        "How to go back one commit in git?",
    ],
    # Group 8 — SQL
    [
        "What is a SQL JOIN?",
        "Explain JOIN in SQL",
        "How does SQL JOIN work?",
        "What do JOINs do in SQL?",
        "SQL JOIN explained",
    ],
    # Group 9 — Docker
    [
        "What is Docker?",
        "Explain Docker containers",
        "What are Docker containers used for?",
        "How does Docker work?",
        "What is containerization with Docker?",
    ],
    # Group 10 — REST APIs
    [
        "What is a REST API?",
        "Explain RESTful APIs",
        "How do REST APIs work?",
        "What does REST stand for in API?",
        "REST API explained",
    ],
]

# Unique queries — these should NOT hit cache for any group above
UNIQUE_QUERIES = [
    "Write me a haiku about autumn",
    "What year was the Eiffel Tower built?",
    "Translate 'hello' to Japanese",
    "Debug this Python traceback: IndexError on line 42",
    "What's 15% of 380?",
    "Summarize the plot of 1984 by Orwell",
    "How do I center a div in CSS?",
    "What is the boiling point of water at altitude?",
    "Give me a regex to validate email addresses",
    "What is the speed of light?",
]


# ---------------------------------------------------------------------------
# Benchmark runner
# ---------------------------------------------------------------------------

@dataclass
class BenchmarkResult:
    threshold: float
    total_queries: int
    cache_hits: int
    cache_misses: int
    hit_rate: float
    false_positives: int
    false_positive_rate: float
    # Cost estimates at GPT-4o pricing ($5/1M input tokens, avg 50 tokens/prompt)
    cost_without_cache_usd: float
    cost_with_cache_usd: float
    savings_usd: float
    savings_pct: float
    wall_time_s: float


def run_benchmark(
    make_cache: Callable,
    threshold: float,
    verbose: bool = False,
) -> BenchmarkResult:
    global LLM_CALL_COUNT, LLM_LATENCY_S
    LLM_CALL_COUNT = 0
    LLM_LATENCY_S = 0.0

    cache = make_cache(threshold)

    @cache
    def cached_llm(prompt: str) -> str:
        return fake_llm(prompt)

    # Build query list: first prompt of each group (cache seeds), then the
    # remaining paraphrases, then all unique queries — shuffled within each
    # category to mimic realistic interleaving.
    seed_queries = [(g[0], grp_idx, True) for grp_idx, g in enumerate(SEMANTIC_GROUPS)]
    paraphrase_queries = [
        (q, grp_idx, True)
        for grp_idx, g in enumerate(SEMANTIC_GROUPS)
        for q in g[1:]
    ]
    unique_qs = [(q, -1, False) for q in UNIQUE_QUERIES]

    random.seed(42)
    random.shuffle(paraphrase_queries)
    all_queries = seed_queries + paraphrase_queries + unique_qs

    total = len(all_queries)
    hits = 0
    misses = 0
    false_positives = 0  # unique query matched to a semantic group

    start = time.perf_counter()

    for query, expected_group, should_hit_after_seed in all_queries:
        llm_before = LLM_CALL_COUNT
        result = cached_llm(query)
        llm_after = LLM_CALL_COUNT
        actual_miss = llm_after > llm_before  # LLM was called → cache miss

        if not should_hit_after_seed:
            # Unique query: should always be a miss. If it was a hit, it's
            # a false positive (a unique query matched something in cache).
            if not actual_miss:
                false_positives += 1
                if verbose:
                    print(f"  ⚠ False positive: '{query[:50]}'")
        elif query == SEMANTIC_GROUPS[expected_group][0]:
            # This is the seed query — always a miss by definition
            misses += 1
        else:
            # Paraphrase: should be a hit
            if actual_miss:
                misses += 1
            else:
                hits += 1

    wall_time = time.perf_counter() - start

    # Cost model: GPT-4o at $5/1M input tokens, average 50 tokens per prompt
    tokens_per_query = 50
    cost_per_token = 5.0 / 1_000_000
    cost_without = total * tokens_per_query * cost_per_token
    cost_with = LLM_CALL_COUNT * tokens_per_query * cost_per_token
    savings = cost_without - cost_with

    paraphrase_total = sum(len(g) - 1 for g in SEMANTIC_GROUPS)
    hit_rate = hits / paraphrase_total if paraphrase_total > 0 else 0.0
    fp_rate = false_positives / len(UNIQUE_QUERIES)

    return BenchmarkResult(
        threshold=threshold,
        total_queries=total,
        cache_hits=hits,
        cache_misses=misses,
        hit_rate=round(hit_rate, 4),
        false_positives=false_positives,
        false_positive_rate=round(fp_rate, 4),
        cost_without_cache_usd=round(cost_without, 4),
        cost_with_cache_usd=round(cost_with, 4),
        savings_usd=round(savings, 4),
        savings_pct=round(savings / cost_without * 100, 1),
        wall_time_s=round(wall_time, 2),
    )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    try:
        from semanticache_py import SemanticCache
    except ImportError:
        print("ERROR: semanticache-py not installed.")
        print("  pip install semanticache-py[local]")
        raise SystemExit(1)

    thresholds = [0.85, 0.88, 0.90, 0.92, 0.95]
    results = []

    print("SemantiCache Benchmark")
    print("=" * 60)
    print(f"Dataset: {sum(len(g) for g in SEMANTIC_GROUPS)} semantic queries "
          f"({len(SEMANTIC_GROUPS)} groups × avg {sum(len(g) for g in SEMANTIC_GROUPS)//len(SEMANTIC_GROUPS)} paraphrases) "
          f"+ {len(UNIQUE_QUERIES)} unique queries")
    print(f"Fake LLM latency: {FAKE_LATENCY_PER_CALL}s/call")
    print()

    for threshold in thresholds:
        print(f"Running threshold={threshold}...", end=" ", flush=True)

        def make_cache(t):
            # defaults are already local embeddings (all-MiniLM-L6-v2) + in-memory storage
            return SemanticCache(threshold=t)

        r = run_benchmark(make_cache, threshold, verbose=False)
        results.append(r)

        print(f"hit_rate={r.hit_rate:.1%}  false_positives={r.false_positives}  "
              f"savings={r.savings_pct:.1f}%  (${r.savings_usd:.4f})")

    print()
    print("=" * 60)
    print("Results table:")
    print()
    print(f"{'Threshold':>10} {'Hit Rate':>10} {'False Pos':>10} {'Savings $':>10} {'Savings %':>10}")
    print("-" * 55)
    for r in results:
        print(f"{r.threshold:>10.2f} {r.hit_rate:>10.1%} "
              f"{r.false_positive_rate:>10.1%} "
              f"${r.savings_usd:>9.4f} {r.savings_pct:>9.1f}%")
    print()

    # Write JSON for BENCHMARKS.md generation
    out = [asdict(r) for r in results]
    with open("benchmark_results.json", "w") as f:
        json.dump(out, f, indent=2)
    print("Results written to benchmark_results.json")

    # Recommend threshold
    best = max(results, key=lambda r: r.hit_rate - r.false_positive_rate * 5)
    print(f"\nRecommended threshold: {best.threshold} "
          f"(hit_rate={best.hit_rate:.1%}, "
          f"false_positive_rate={best.false_positive_rate:.1%})")


if __name__ == "__main__":
    main()
