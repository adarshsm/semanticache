# semanticache 🧠💰

> **Semantic LLM response cache — cut your API costs by 40–70% with one line of code.**

[![Tests](https://github.com/adarshsm/semanticache/workflows/Tests/badge.svg)](https://github.com/adarshsm/semanticache/actions)
[![Python](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

Instead of only caching *exact* prompt matches, `semanticache` uses sentence embeddings to find *semantically similar* prompts and return the cached response — no repeated API calls for questions that mean the same thing.

```python
"What is the capital of France?"
"Tell me the capital city of France"   ← same meaning → cache hit ✅
"France's capital — what is it?"       ← same meaning → cache hit ✅
"What is the capital of Germany?"      ← different    → LLM call  🌐
```

---

## 📊 Real Cost Savings

At **10,000 requests/day** with `gpt-4o-mini` (~$0.00015/req) and an **80% cache hit rate:**

| | Without cache | With semanticache |
|---|---|---|
| **LLM calls/day** | 10,000 | 2,000 |
| **Cost/day** | $1.50 | $0.30 |
| **Cost/month** | $45 | $9 |
| **💰 Savings/month** | — | **$36** |

Scale that to `gpt-4o` and the savings are **20×**.

---

## ⚡ Quick Start

### Install

```bash
# Local embeddings (no API key needed — recommended)
pip install semanticache[local]

# OpenAI embeddings (best quality)
pip install semanticache[openai]
```

### Use

```python
from semanticache import SemanticCache

cache = SemanticCache(threshold=0.92)

@cache
def ask(prompt: str) -> str:
    return my_llm_api_call(prompt)   # your OpenAI / Anthropic / etc. call

ask("What is Python?")                   # hits LLM (miss)
ask("Tell me about the Python language") # cache hit ✅ — LLM never called
```

**That's it.** One decorator. Instant savings.

---

## 📚 Full Documentation

- **[USER_MANUAL.md](USER_MANUAL.md)** — Complete guide with examples and troubleshooting
- **[GETTING_STARTED.md](GETTING_STARTED.md)** — Detailed setup and configuration
- **[API Reference](USER_MANUAL.md#api-reference)** — All methods and parameters

---

## 🎯 Features

✅ **Drop-in integration** — one decorator, no config  
✅ **Provider-agnostic** — works with OpenAI, Anthropic, Gemini, local models  
✅ **Pluggable backends** — swap embedding/storage layers  
✅ **Persistent caching** — SQLite survives restarts  
✅ **Thread-safe** — production-ready  
✅ **Type-hinted** — full IDE support  
✅ **Zero hard dependencies** — embedding backends are optional  
✅ **13 passing tests** — with CI/CD  

---

## 💡 Usage Examples

### OpenAI

```python
import os
from openai import OpenAI
from semanticache import SemanticCache, SQLiteStorage

client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])

cache = SemanticCache(
    threshold=0.92,
    storage=SQLiteStorage("~/.cache/my_app.db"),  # Persistent!
)

@cache
def ask(prompt: str) -> str:
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content

ask("What is machine learning?")     # LLM call
ask("Explain machine learning")      # cache hit ✅
print(cache.stats)  # {'hit_rate': 0.5, ...}
```

### Anthropic Claude

```python
import os
from anthropic import Anthropic
from semanticache import SemanticCache

client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
cache = SemanticCache(threshold=0.92)

@cache
def ask(prompt: str) -> str:
    message = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text

ask("What is quantum computing?")
ask("Explain quantum computing")  # cache hit!
```

**See [USER_MANUAL.md](USER_MANUAL.md) for more examples: Gemini, local models, streaming, etc.**

---

## 🔧 Configuration

### Threshold tuning

The `threshold` parameter controls how similar two prompts must be for a cache hit.

| Threshold | Behaviour | Use case |
|-----------|-----------|----------|
| `0.99` | Near-exact matches only | High precision |
| `0.92` *(default)* | Same question, different wording | **Recommended** |
| `0.85` | Same topic, different framing | Aggressive caching |
| `0.70` | Very loose matching | May return wrong responses |

```python
cache = SemanticCache(threshold=0.92)  # Start here
```

### Embedding backends

**SentenceTransformerBackend** *(default)*
- ✅ Local, free, no API key
- ✅ Fast (~10ms per embedding)
- ❌ Requires ~500MB model download on first run

**OpenAIEmbeddingBackend**
- ✅ Best quality, no model download
- ❌ Requires API key, costs ~$0.00002 per request

```python
from semanticache import SemanticCache, OpenAIEmbeddingBackend

cache = SemanticCache(
    threshold=0.92,
    embedding_backend=OpenAIEmbeddingBackend(model="text-embedding-3-small"),
)
```

### Storage backends

**InMemoryStorage** *(default)*  
Fast, lost on restart. Good for: testing, short-lived scripts.

**SQLiteStorage**  
Persistent across restarts. Good for: production apps, long-running services.

```python
from semanticache import SemanticCache, SQLiteStorage

cache = SemanticCache(storage=SQLiteStorage("~/.cache/my_app.db"))
```

---

## 📈 Monitoring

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

**If hit rate < 30%:** Lower the threshold to 0.88–0.90  
**If getting wrong answers:** Raise the threshold to 0.94–0.96

---

## 🧪 Testing

```bash
git clone https://github.com/adarshsm/semanticache.git
cd semanticache
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest tests/ -v
```

All 13 tests pass ✅

---

## 🗺️ Roadmap

**v0.2.0**
- [ ] Async support (`async def`)
- [ ] TTL/expiry per entry
- [ ] Streaming response caching

**v0.3.0**
- [ ] FAISS backend (millions of entries)
- [ ] ChromaDB integration
- [ ] Redis distributed cache

**v1.0.0**
- [ ] LangChain plugin
- [ ] LlamaIndex integration
- [ ] Prometheus metrics

---

## 🤝 Contributing

Contributions welcome! See [CONTRIBUTING.md](CONTRIBUTING.md).

**Good first issues:**
- Add async support
- Create more examples (Gemini, local models)
- Add TTL/expiry
- Improve documentation

---

## 📄 License

MIT License — see [LICENSE](LICENSE)

---

## 🙏 Credits

**Author:** [Adarsh SM](https://github.com/adarshsm)  
**Built with:** Python, sentence-transformers, SQLite  

---

## ⭐ Star History

If you find this useful, please star the repo! It helps others discover the project.

---

## 📞 Support

- **Documentation:** [USER_MANUAL.md](USER_MANUAL.md)
- **Issues:** [GitHub Issues](https://github.com/adarshsm/semanticache/issues)
- **Discussions:** [GitHub Discussions](https://github.com/adarshsm/semanticache/discussions)

---

**Ready to cut your LLM costs? Install now:**

```bash
pip install semanticache[local]
```

🚀
