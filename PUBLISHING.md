# Publishing to PyPI

Once you're ready to publish `semanticache` to PyPI:

## 1. Install build tools

```bash
pip install build twine
```

## 2. Build the package

```bash
cd /path/to/semanticache
python -m build
```

This creates:
- `dist/semanticache-0.1.0.tar.gz` (source distribution)
- `dist/semanticache-0.1.0-py3-none-any.whl` (wheel)

## 3. Test on TestPyPI first

```bash
# Upload to TestPyPI
twine upload --repository testpypi dist/*

# Test install
pip install --index-url https://test.pypi.org/simple/ semanticache
```

## 4. Publish to PyPI

```bash
twine upload dist/*
```

You'll be prompted for your PyPI credentials (or use an API token).

## 5. Install from PyPI

After publishing, anyone can install with:

```bash
pip install semanticache[local]  # or [openai] or [all]
```

## GitHub Release

1. Tag the release:
```bash
git tag v0.1.0
git push origin v0.1.0
```

2. Create a GitHub release at:
```
https://github.com/adarshsm/semanticache/releases/new
```

Attach the built wheel and tarball from `dist/`.

## Marketing checklist

After publishing:

- [ ] Post on Hacker News: "Show HN: semanticache – Cut LLM API costs 40-70% with semantic caching"
- [ ] Post on Reddit: r/MachineLearning, r/OpenAI, r/LangChain
- [ ] Tweet with benchmarks showing cost savings
- [ ] Add benchmarks to README (real cost savings with gpt-4o)
- [ ] Create a cost calculator on GitHub Pages
- [ ] Write a blog post with real-world case study
- [ ] Submit to awesome-llm-tools lists
- [ ] Add badges to README (PyPI version, downloads, tests passing)
