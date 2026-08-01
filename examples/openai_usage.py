"""
OpenAI drop-in example.
Requires:  pip install openai  and  OPENAI_API_KEY set.
"""

import os
from openai import OpenAI
from semanticache_py import SemanticCache
from semanticache_py import OpenAIEmbeddingBackend, SQLiteStorage

client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])

# Use OpenAI embeddings + persistent SQLite storage
cache = SemanticCache(
    threshold=0.92,
    embedding_backend=OpenAIEmbeddingBackend(model="text-embedding-3-small"),
    storage=SQLiteStorage("~/.cache/semanticache_openai.db"),
)


def ask_gpt(prompt: str) -> str:
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content


# Wrap with cache
cached_ask = cache(ask_gpt)   # decorator-style
# or:  cache.get_or_call(prompt, ask_gpt)

if __name__ == "__main__":
    print(cached_ask("What is machine learning?"))
    print(cached_ask("Explain machine learning to me"))  # likely cache hit
    print(cache.stats)
