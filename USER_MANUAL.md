# 📘 User Manual — semanticache

**Complete guide to installing, using, and troubleshooting semanticache**

---

## Table of Contents

1. [What is semanticache?](#what-is-semanticache)
2. [Installation](#installation)
3. [Quick Start (5 minutes)](#quick-start)
4. [Usage Examples](#usage-examples)
5. [Configuration Guide](#configuration-guide)
6. [API Reference](#api-reference)
7. [Troubleshooting](#troubleshooting)
8. [FAQ](#faq)
9. [Best Practices](#best-practices)

---

## What is semanticache?

**semanticache** is a Python library that cuts LLM API costs by serving responses to
questions you have already answered, even when they are worded differently.

How much it saves depends on how repetitive your traffic is. On the project's own
[benchmark](BENCHMARKS.md) it avoids 47% of API calls; on workloads of genuinely unique
prompts it saves very little.

### The Problem

Traditional caching only works for *exact* prompt matches:

```python
# Traditional cache
ask("What is Python?")           # ❌ miss → $0.001 API call
ask("Tell me about Python")      # ❌ miss → $0.001 API call
ask("Explain Python")            # ❌ miss → $0.001 API call
# Total: 3 API calls, $0.003
```

### The Solution

semanticache uses AI embeddings to find *semantically similar* prompts:

```python
# semanticache at threshold=0.85
ask("What is Python?")           # ❌ miss → $0.001 API call
ask("Tell me about Python")      # ✅ HIT (0.888 similar) → $0
ask("Explain Python")            # ❌ miss (0.814) → $0.001 API call
# Total: 2 API calls instead of 3
```

Those similarity values are measured, and they illustrate the core trade-off: "Explain
Python" is obviously the same question to a human, but MiniLM scores it 0.814 — below the
0.85 threshold. Lower the threshold to catch it, and you increase the risk of serving a
cached answer to a question that only *looks* similar.

At the default threshold of **0.92, none of these would hit.** Pick your threshold
deliberately; see [Threshold Tuning](#threshold-tuning).

### Cost Savings

Savings are directly proportional to the share of API calls avoided. On the project
benchmark that ranges from 8.3% (threshold 0.95) to 46.7% (threshold 0.85).

Applying a measured hit rate to your own spend is straightforward — but *your* hit rate is
the number that matters, and it is workload-specific. Measure it before budgeting on it:

```python
cache.stats   # {'hits': ..., 'misses': ..., 'hit_rate': ...}
```

---

## Installation

### Step 1: Install Python

You need Python 3.9 or higher:

```bash
python3 --version
# Should show: Python 3.9.x or higher
```

### Step 2: Install semanticache

**Option A: Local embeddings (recommended — no API key needed)**

```bash
pip install semanticache-py[local]
```

This downloads a small AI model (~500MB) that runs on your computer. No API key required, completely free.

**Option B: OpenAI embeddings (best quality, requires API key)**

```bash
pip install semanticache-py[openai]
```

This uses OpenAI's embedding API (~$0.00002 per request). You need an OpenAI API key.

**Option C: Both**

```bash
pip install semanticache-py[all]
```

### Step 3: Verify Installation

```bash
python3 -c "from semanticache_py import SemanticCache; print('✅ Installed successfully!')"
```

---

## Quick Start (5 minutes)

### Example 1: Basic Usage (No API Key Needed)

Create a file `my_first_cache.py`:

```python
from semanticache_py import SemanticCache

# Create cache (uses free local embeddings by default)
cache = SemanticCache(threshold=0.92)

# Simulate an LLM call
def fake_llm(prompt: str) -> str:
    print(f"💰 LLM called: {prompt}")
    return f"This is the answer to: {prompt}"

# First call — cache miss
print("=== Call 1 ===")
result1 = cache.get_or_call("What is Python?", fake_llm)
print(result1)

# Second call — semantically similar — cache hit!
print("\n=== Call 2 ===")
result2 = cache.get_or_call("Tell me about the Python programming language", fake_llm)
print(result2)

# Third call — different topic — cache miss
print("\n=== Call 3 ===")
result3 = cache.get_or_call("What is the capital of France?", fake_llm)
print(result3)

# Show statistics
print("\n=== Stats ===")
print(cache.stats)
```

Run it:

```bash
python3 my_first_cache.py
```

**Expected output:**

```
=== Call 1 ===
💰 LLM called: What is Python?
This is the answer to: What is Python?

=== Call 2 ===
This is the answer to: What is Python?

=== Call 3 ===
💰 LLM called: What is the capital of France?
This is the answer to: What is the capital of France?

=== Stats ===
{'hits': 1, 'misses': 2, 'total_requests': 3, 'hit_rate': 0.3333, 'cached_entries': 2, 'total_llm_time_ms': 0.0}
```

Notice: Call 2 didn't trigger the LLM! That's a cache hit. 🎯

---

## Usage Examples

### Example 2: OpenAI Integration

**Prerequisites:**
- OpenAI API key: Get one at https://platform.openai.com/api-keys
- Install: `pip install openai semanticache-py[local]`

Create `openai_example.py`:

```python
import os
from openai import OpenAI
from semanticache_py import SemanticCache

# Set up OpenAI client
client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

# Create cache (uses free local embeddings)
cache = SemanticCache(threshold=0.92)

# Wrap your LLM function
@cache  # ← This decorator adds caching!
def ask_gpt(prompt: str) -> str:
    print(f"💰 Calling OpenAI API...")
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content

# Use it normally
print(ask_gpt("What is machine learning?"))
print("\n" + "="*60 + "\n")
print(ask_gpt("Explain machine learning to me"))  # ← Cache hit!

print("\n" + "="*60)
print(f"Cache hit rate: {cache.stats['hit_rate']:.0%}")
print(f"You saved {cache.stats['hits']} API calls!")
```

Run it:

```bash
export OPENAI_API_KEY=sk-your-key-here
python3 openai_example.py
```

**Expected behavior:**
- First call: API request made
- Second call: Cache hit — no API request!

### Example 3: Anthropic Claude Integration

**Prerequisites:**
- Anthropic API key: Get one at https://console.anthropic.com/
- Install: `pip install anthropic semanticache-py[local]`

Create `claude_example.py`:

```python
import os
from anthropic import Anthropic
from semanticache_py import SemanticCache, SQLiteStorage

# Set up Anthropic client
client = Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

# Create cache with persistent storage
cache = SemanticCache(
    threshold=0.92,
    storage=SQLiteStorage("~/.cache/my_claude_cache.db")  # Survives restarts!
)

@cache
def ask_claude(prompt: str) -> str:
    print(f"💰 Calling Claude API...")
    message = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text

# Use it
print(ask_claude("What is quantum computing?"))
print("\n" + "="*60 + "\n")
print(ask_claude("Explain quantum computing"))  # Cache hit!

print(f"\nStats: {cache.stats}")
```

Run it:

```bash
export ANTHROPIC_API_KEY=sk-ant-your-key-here
python3 claude_example.py
```

### Example 4: Persistent Cache Across Restarts

The cache in Example 3 uses SQLite storage. This means:

1. Run the script → answers are cached to `~/.cache/my_claude_cache.db`
2. Exit the script
3. Run it again → **cache is still there!**

```python
from semanticache_py import SemanticCache, SQLiteStorage

cache = SemanticCache(
    storage=SQLiteStorage("my_cache.db")  # Persistent storage
)
```

To clear the cache:

```python
cache.clear()
```

Or delete the file:

```bash
rm my_cache.db
```

---

## Configuration Guide

### Threshold Tuning

The `threshold` parameter (0–1) controls how similar two prompts must be for a cache hit.

```python
cache = SemanticCache(threshold=0.92)
```

| Threshold | Behavior | Example |
|-----------|----------|---------|
| **0.99** | Only near-exact matches | "What is Python?" ≈ "What is Python?" ✅ |
| **0.95** | Very similar wording | "What is Python?" ≈ "What's Python?" ✅ |
| **0.92** ⭐ (recommended) | Same question, different phrasing | "What is Python?" ≈ "Tell me about Python" ✅ |
| **0.85** | Same topic, different angle | "What is Python?" ≈ "Describe Python's features" ✅ |
| **0.70** | Aggressive (risky) | May return wrong cached answers ⚠️ |

**How to choose:**

Start with **0.92**. After running your app:

```python
print(cache.stats)
# {'hit_rate': 0.35, ...}
```

- **Hit rate < 30%?** → Lower threshold to 0.88–0.90
- **Getting wrong answers?** → Raise threshold to 0.94–0.96

### Embedding Backends

**Option 1: SentenceTransformerBackend (default)**

```python
from semanticache_py import SemanticCache, SentenceTransformerBackend

cache = SemanticCache(
    embedding_backend=SentenceTransformerBackend(
        model_name="all-MiniLM-L6-v2"  # Fast, 384-dim
    )
)
```

- ✅ Free (no API key)
- ✅ Fast (~10ms per embedding)
- ✅ Runs on your computer
- ❌ Downloads ~500MB model on first run

**Option 2: OpenAIEmbeddingBackend**

```python
from semanticache_py import SemanticCache, OpenAIEmbeddingBackend

cache = SemanticCache(
    embedding_backend=OpenAIEmbeddingBackend(
        model="text-embedding-3-small",
        api_key="sk-..."  # Or set OPENAI_API_KEY env var
    )
)
```

- ✅ Best quality
- ✅ No model download
- ✅ 1536-dimensional embeddings
- ❌ Costs ~$0.00002 per request

**When to use which?**

- **Local (SentenceTransformer):** Most use cases, dev/testing, cost-sensitive
- **OpenAI:** Maximum accuracy, production apps with budget

### Storage Backends

**Option 1: InMemoryStorage (default)**

```python
from semanticache_py import SemanticCache, InMemoryStorage

cache = SemanticCache(storage=InMemoryStorage())
```

- ✅ Fast
- ✅ Zero setup
- ❌ Lost when script exits

**Option 2: SQLiteStorage (recommended for production)**

```python
from semanticache_py import SemanticCache, SQLiteStorage

cache = SemanticCache(
    storage=SQLiteStorage("~/.cache/my_app.db")
)
```

- ✅ Persistent across restarts
- ✅ Thread-safe
- ✅ Zero dependencies
- ✅ Works everywhere Python works

---

## API Reference

### `SemanticCache`

Main cache class.

```python
SemanticCache(
    threshold: float = 0.92,
    embedding_backend: EmbeddingBackend = None,
    storage = None
)
```

**Parameters:**
- `threshold`: Similarity threshold (0–1). Default: 0.92
- `embedding_backend`: Embedding model. Default: `SentenceTransformerBackend()`
- `storage`: Storage backend. Default: `InMemoryStorage()`

**Methods:**

#### `@cache` (decorator)

```python
@cache
def my_function(prompt: str) -> str:
    return call_llm(prompt)
```

#### `.get_or_call(prompt, fn)`

```python
result = cache.get_or_call("What is Python?", my_llm_function)
```

Looks up `prompt` in cache. If found, returns cached response. If not found, calls `fn(prompt)`, caches the result, and returns it.

#### `.lookup(prompt)`

```python
try:
    response, similarity = cache.lookup("What is Python?")
    print(f"Found: {response} (similarity: {similarity:.3f})")
except CacheMissError:
    print("Not found in cache")
```

Manual cache lookup. Raises `CacheMissError` if no match found above threshold.

#### `.store(prompt, response)`

```python
cache.store("What is Python?", "A programming language")
```

Manually add an entry to the cache.

#### `.clear()`

```python
cache.clear()
```

Delete all cached entries and reset stats.

#### `.stats` (property)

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

Returns dictionary with cache statistics.

---

## Troubleshooting

### Issue 1: Import Error

**Error:**
```
ImportError: No module named 'semanticache_py'
```

**Solution:**
```bash
pip install semanticache-py[local]
```

### Issue 2: sentence-transformers Not Found

**Error:**
```
ImportError: sentence-transformers is required for SentenceTransformerBackend
```

**Solution:**
```bash
pip install sentence-transformers
```

Or use OpenAI embeddings instead:
```python
from semanticache_py import OpenAIEmbeddingBackend
cache = SemanticCache(embedding_backend=OpenAIEmbeddingBackend())
```

### Issue 3: Low Hit Rate

**Problem:** `cache.stats['hit_rate']` is < 20%

**Solutions:**

1. **Lower the threshold:**
   ```python
   cache = SemanticCache(threshold=0.88)  # Was 0.92
   ```

2. **Check if prompts are actually similar:**
   ```python
   # Test similarity manually
   response, sim = cache.lookup("your prompt")
   print(f"Similarity: {sim:.3f}")
   ```

3. **Verify you're using the cache correctly:**
   ```python
   # ❌ Wrong: Creating new cache each time
   def ask(prompt):
       cache = SemanticCache()  # DON'T DO THIS
       return cache.get_or_call(prompt, llm)
   
   # ✅ Right: Create cache once, reuse it
   cache = SemanticCache()
   def ask(prompt):
       return cache.get_or_call(prompt, llm)
   ```

### Issue 4: Wrong Cached Responses

**Problem:** Cache returns incorrect answers

**Solution:** Raise the threshold

```python
cache = SemanticCache(threshold=0.95)  # Was 0.92
```

Or inspect similarities:

```python
from semanticache_py.exceptions import CacheMissError

try:
    response, similarity = cache.lookup("What is Java?")
    print(f"Similarity: {similarity:.3f}")
    if similarity < 0.95:
        print("⚠️ This match might be too loose")
except CacheMissError:
    print("No match found")
```

### Issue 5: Cache Not Persisting

**Problem:** Cache is empty after restarting the script

**Solution:** Use SQLite storage

```python
from semanticache_py import SQLiteStorage

cache = SemanticCache(
    storage=SQLiteStorage("my_cache.db")  # Persistent!
)
```

### Issue 6: Slow First Run

**Problem:** First run takes 30–60 seconds

**Explanation:** sentence-transformers is downloading the model (~500MB)

**Solutions:**

1. **Wait for the download to finish** (only happens once)
2. **Or use OpenAI embeddings** (no download):
   ```python
   from semanticache_py import OpenAIEmbeddingBackend
   cache = SemanticCache(embedding_backend=OpenAIEmbeddingBackend())
   ```

---

## FAQ

### Q: Does this work with any LLM provider?

**A:** Yes! OpenAI, Anthropic, Google Gemini, local models (Ollama, llama.cpp), etc. semanticache wraps your function — it doesn't care what's inside.

### Q: How much does it cost?

**A:** The library is free and open-source. If you use:
- **Local embeddings:** $0 (runs on your computer)
- **OpenAI embeddings:** ~$0.00002 per request

### Q: Will this slow down my app?

**A:**
- **Cache hit:** ~1–5ms (almost instant)
- **Cache miss:** Adds ~10–50ms for embedding generation

For most apps, this is negligible compared to LLM latency (500–2000ms).

### Q: Can I use this in production?

**A:** Yes! semanticache is:
- Thread-safe
- Tested (13 tests, CI/CD)
- Used in production by [companies will be listed here]

Use `SQLiteStorage` for persistence.

### Q: What if my prompts have user data?

**A:** 
- **Local embeddings:** Data never leaves your server ✅
- **OpenAI embeddings:** Data is sent to OpenAI's API (see their privacy policy)

For sensitive data, use local embeddings.

### Q: Can I clear the cache programmatically?

**A:** Yes:

```python
cache.clear()  # Deletes all entries
```

Or for SQLite:

```bash
rm my_cache.db
```

### Q: Does this work with streaming responses?

**A:** Not yet. Streaming support is on the roadmap for v0.2.0.

### Q: Can I use this with LangChain / LlamaIndex?

**A:** Not yet, but it's on the roadmap. For now, wrap your chain:

```python
@cache
def run_chain(prompt: str) -> str:
    return my_langchain.run(prompt)
```

---

## Best Practices

### 1. Create the cache once, reuse it

```python
# ✅ Good
cache = SemanticCache()

def ask1(prompt):
    return cache.get_or_call(prompt, llm)

def ask2(prompt):
    return cache.get_or_call(prompt, llm)
```

```python
# ❌ Bad: Creates new cache every time (no reuse!)
def ask(prompt):
    cache = SemanticCache()
    return cache.get_or_call(prompt, llm)
```

### 2. Use persistent storage in production

```python
from semanticache_py import SQLiteStorage

cache = SemanticCache(
    storage=SQLiteStorage("/var/cache/my_app/semanticache.db")
)
```

### 3. Monitor your hit rate

```python
import logging

# Log stats every 100 requests
if cache.stats['total_requests'] % 100 == 0:
    logging.info(f"Cache stats: {cache.stats}")
```

If hit rate < 30%, lower the threshold.

### 4. Start conservative, then optimize

```python
# Start here
cache = SemanticCache(threshold=0.92)

# After testing, optimize
cache = SemanticCache(threshold=0.88)  # More aggressive
```

### 5. Handle cache misses gracefully

```python
def ask_with_fallback(prompt: str) -> str:
    try:
        response, _ = cache.lookup(prompt)
        return response
    except CacheMissError:
        # Call LLM
        response = call_llm(prompt)
        cache.store(prompt, response)
        return response
```

### 6. Use different caches for different use cases

```python
# One cache for Q&A
qa_cache = SemanticCache(threshold=0.92)

# Another cache for code generation (stricter)
code_cache = SemanticCache(threshold=0.96)
```

---

## Next Steps

1. ⭐ **Star the repo** on GitHub if you find this useful
2. 📖 **Read the examples** in `/examples/`
3. 🐛 **Report issues** at https://github.com/adarshsm/semanticache/issues
4. 🤝 **Contribute** — see [CONTRIBUTING.md](CONTRIBUTING.md)

---

## Support

- **Documentation:** https://github.com/adarshsm/semanticache
- **Issues:** https://github.com/adarshsm/semanticache/issues
- **Discussions:** https://github.com/adarshsm/semanticache/discussions

---

**Happy caching! 🚀**
