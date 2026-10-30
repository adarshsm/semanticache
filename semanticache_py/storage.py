"""
Storage backends for semanticache.
Each backend stores (embedding, prompt, response) triples and supports
nearest-neighbour lookup by cosine similarity.
"""

from __future__ import annotations

import json
import math
import sqlite3
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Tuple


@dataclass
class CacheEntry:
    prompt: str
    response: str
    embedding: List[float]
    metadata: dict = field(default_factory=dict)


def _cosine_similarity(a: List[float], b: List[float]) -> float:
    if len(a) != len(b):
        # zip() would silently truncate and return a plausible-looking score for
        # vectors from different models (e.g. 384-dim MiniLM vs 1536-dim OpenAI).
        raise ValueError(
            f"embedding dimension mismatch: {len(a)} vs {len(b)}. "
            "The cached entries were built with a different embedding backend; "
            "use a fresh storage backend."
        )
    dot = sum(x * y for x, y in zip(a, b))
    mag_a = math.sqrt(sum(x * x for x in a))
    mag_b = math.sqrt(sum(x * x for x in b))
    if mag_a == 0 or mag_b == 0:
        return 0.0
    return dot / (mag_a * mag_b)


class InMemoryStorage:
    """
    Fast in-process cache. Data is lost when the process exits.
    Best for: testing, short-lived scripts, or when you just want zero setup.
    """

    def __init__(self) -> None:
        self._entries: List[CacheEntry] = []
        self._lock = threading.Lock()

    def add(self, entry: CacheEntry) -> None:
        with self._lock:
            self._entries.append(entry)

    def find_nearest(
        self, embedding: List[float], threshold: float
    ) -> Optional[Tuple[CacheEntry, float]]:
        """Return (entry, similarity) for the closest match above threshold, or None."""
        best_entry: Optional[CacheEntry] = None
        best_sim = -1.0
        with self._lock:
            for entry in self._entries:
                sim = _cosine_similarity(embedding, entry.embedding)
                if sim > best_sim:
                    best_sim = sim
                    best_entry = entry
        if best_entry is not None and best_sim >= threshold:
            return best_entry, best_sim
        return None

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()

    def __len__(self) -> int:
        return len(self._entries)


class SQLiteStorage:
    """
    Persistent cache backed by SQLite.
    Data survives process restarts.
    Best for: production apps, long-running services.

    Usage:
        storage = SQLiteStorage("~/.cache/semanticache.db")
    """

    def __init__(self, db_path: str = "semanticache.db") -> None:
        self._db_path = Path(db_path).expanduser()
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._local = threading.local()
        self._init_db()

    def _conn(self) -> sqlite3.Connection:
        if not hasattr(self._local, "conn") or self._local.conn is None:
            self._local.conn = sqlite3.connect(str(self._db_path))
        return self._local.conn

    def _init_db(self) -> None:
        conn = self._conn()
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS cache_entries (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                prompt    TEXT    NOT NULL,
                response  TEXT    NOT NULL,
                embedding TEXT    NOT NULL,
                metadata  TEXT    NOT NULL DEFAULT '{}'
            )
            """
        )
        conn.commit()

    def add(self, entry: CacheEntry) -> None:
        conn = self._conn()
        conn.execute(
            "INSERT INTO cache_entries (prompt, response, embedding, metadata) VALUES (?, ?, ?, ?)",
            (
                entry.prompt,
                entry.response,
                json.dumps(entry.embedding),
                json.dumps(entry.metadata),
            ),
        )
        conn.commit()

    def find_nearest(
        self, embedding: List[float], threshold: float
    ) -> Optional[Tuple[CacheEntry, float]]:
        conn = self._conn()
        rows = conn.execute(
            "SELECT prompt, response, embedding, metadata FROM cache_entries"
        ).fetchall()

        best_entry: Optional[CacheEntry] = None
        best_sim = -1.0

        for prompt, response, emb_json, meta_json in rows:
            stored_emb = json.loads(emb_json)
            sim = _cosine_similarity(embedding, stored_emb)
            if sim > best_sim:
                best_sim = sim
                best_entry = CacheEntry(
                    prompt=prompt,
                    response=response,
                    embedding=stored_emb,
                    metadata=json.loads(meta_json),
                )

        if best_entry is not None and best_sim >= threshold:
            return best_entry, best_sim
        return None

    def clear(self) -> None:
        conn = self._conn()
        conn.execute("DELETE FROM cache_entries")
        conn.commit()

    def __len__(self) -> int:
        conn = self._conn()
        row = conn.execute("SELECT COUNT(*) FROM cache_entries").fetchone()
        return row[0] if row else 0
