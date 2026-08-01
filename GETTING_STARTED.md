# Getting Started

## Installation

```bash
# Clone the repository
git clone https://github.com/adarshsm/semanticache.git
cd semanticache

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install with local embeddings (recommended for development)
pip install -e ".[local]"

# Or install with OpenAI embeddings
pip install -e ".[openai]"
```

## Run the tests

```bash
pytest tests/ -v
```

All 13 tests should pass.

## Usage Examples

### 1. Basic decorator usage

```python
from semanticache_py import SemanticCache

cache = SemanticCache(threshold=0.92)

@cache
def ask_llm(prompt: str) -> str:
    # Your actual LLM call here
    return call_openai_api(prompt)

# First call hits the LLM
response1 = ask_llm("What is Python?")

# Second call (semantically similar) hits the cache
response2 = ask_llm("Tell me about the Python programming language")
# ^ Cache hit! No LLM call made

print(cache.stats)
# {'hits': 1, 'misses': 1, 'hit_rate': 0.5, ...}
```

### 2. With OpenAI (full example)

Create `my_app.py`:

```python
import os
from openai import OpenAI
from semanticache_py import SemanticCache, OpenAIEmbeddingBackend, SQLiteStorage

client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])

cache = SemanticCache(
    threshold=0.92,
    embedding_backend=OpenAIEmbeddingBackend(model="text-embedding-3-small"),
    storage=SQLiteStorage("~/.cache/myapp.db"),
)

@cache
def ask(prompt: str) -> str:
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content

if __name__ == "__main__":
    print(ask("What is machine learning?"))
    print(ask("Explain machine learning"))  # cache hit
    print(cache.stats)
```

Run it:
```bash
export OPENAI_API_KEY=sk-...
python my_app.py
```

### 3. Manual control

```python
from semanticache_py import SemanticCache

cache = SemanticCache(threshold=0.90)

# Store a response
cache.store("What is Python?", "A programming language")

# Look up semantically similar prompt
try:
    response, similarity = cache.lookup("Tell me about Python")
    print(f"Found: {response} (similarity: {similarity:.3f})")
except CacheMissError:
    print("No match found")

# Or use get_or_call
result = cache.get_or_call("What is Python?", my_llm_function)
```

## Configuration

### Threshold tuning

| Threshold | Behaviour | Use case |
|-----------|-----------|----------|
| 0.99      | Near-exact matches only | High precision, few false positives |
| 0.92 *(default)* | Same question, different wording | Recommended for most apps |
| 0.85      | Same topic, different framing | Aggressive caching |
| 0.70      | Very loose matching | May return wrong cached responses |

Start with 0.92 and adjust based on your hit rate and false positive rate.

### Embedding backends

**SentenceTransformerBackend** *(default)*
- Pros: Local, free, no API key, fast
- Cons: Requires ~500MB model download on first run
- Model: `all-MiniLM-L6-v2` (384 dimensions)

```python
from semanticache_py import SemanticCache, SentenceTransformerBackend

cache = SemanticCache(
    threshold=0.92,
    embedding_backend=SentenceTransformerBackend(model_name="all-MiniLM-L6-v2")
)
```

**OpenAIEmbeddingBackend**
- Pros: Best quality, no model download
- Cons: Requires API key, costs ~$0.00002 per request
- Model: `text-embedding-3-small` (1536 dimensions)

```python
from semanticache_py import SemanticCache, OpenAIEmbeddingBackend

cache = SemanticCache(
    threshold=0.92,
    embedding_backend=OpenAIEmbeddingBackend(
        model="text-embedding-3-small",
        api_key="sk-..."  # or set OPENAI_API_KEY env var
    )
)
```

### Storage backends

**InMemoryStorage** *(default)*
- Fast, zero setup
- Data lost on process restart
- Good for: testing, short-lived scripts

```python
from semanticache_py import SemanticCache, InMemoryStorage

cache = SemanticCache(storage=InMemoryStorage())
```

**SQLiteStorage**
- Persistent across restarts
- Thread-safe
- Good for: production apps, long-running services

```python
from semanticache_py import SemanticCache, SQLiteStorage

cache = SemanticCache(storage=SQLiteStorage("~/.cache/myapp.db"))
```

## Troubleshooting

### sentence-transformers import error

If you see:
```
ImportError: sentence-transformers is required for SentenceTransformerBackend
```

Solution:
```bash
pip install sentence-transformers
```

If you get dependency conflicts with `tokenizers`, use the OpenAI backend instead:
```bash
pip install openai
```

Then:
```python
from semanticache_py import OpenAIEmbeddingBackend
cache = SemanticCache(embedding_backend=OpenAIEmbeddingBackend())
```

### Low hit rate

If your cache hit rate is < 20%:
- Lower the threshold (try 0.85)
- Check if your prompts are actually semantically similar
- Use `cache.lookup()` manually to inspect similarity scores

### False positives (wrong cached responses)

If the cache returns incorrect answers:
- Raise the threshold (try 0.95)
- Review similarity scores with manual lookups
- Consider using stricter embedding models

## Next steps

- Read the [API Reference](API.md) for detailed docs on all classes
- Check out [examples/](examples/) for more usage patterns
- See [CONTRIBUTING.md](CONTRIBUTING.md) to contribute
