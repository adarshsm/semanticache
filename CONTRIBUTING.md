# Contributing to semanticache

Thanks for your interest in contributing!

## Development setup

```bash
git clone https://github.com/adarshsm/semanticache.git
cd semanticache
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Running tests

```bash
pytest tests/ -v
```

With coverage:
```bash
pytest tests/ --cov=semanticache_py --cov-report=html
open htmlcov/index.html
```

## Code style

- Follow PEP 8
- Use type hints for all public APIs
- Add docstrings for public classes and methods
- Keep line length under 100 characters

## Pull request process

1. Fork the repo
2. Create a branch: `git checkout -b feature/your-feature`
3. Make your changes
4. Add tests for new functionality
5. Ensure all tests pass: `pytest tests/ -v`
6. Commit: `git commit -m "Add: your feature description"`
7. Push: `git push origin feature/your-feature`
8. Open a Pull Request

## Areas for contribution

Good first issues:
- [ ] Add async support (`async def` functions)
- [ ] Add TTL (time-to-live) expiry per cache entry
- [ ] Improve documentation and examples
- [ ] Add more embedding backend adapters (Cohere, HuggingFace Inference API)

Larger features:
- [ ] FAISS / ChromaDB storage backend for millions of entries
- [ ] LangChain integration
- [ ] LlamaIndex integration
- [ ] Streaming response caching
- [ ] Distributed cache (Redis backend)

## Reporting bugs

Open an issue with:
- Python version
- OS
- Full error traceback
- Minimal reproduction code

## Questions?

Open a GitHub Discussion or issue.
