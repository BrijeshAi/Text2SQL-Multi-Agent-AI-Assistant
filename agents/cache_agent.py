from __future__ import annotations

from cache.json_cache import JsonCacheStore
from schemas.domain import RetrievalMatch


class CacheAgent:
    def __init__(self, store: JsonCacheStore, threshold: float) -> None:
        self.store = store
        self.threshold = threshold

    def run(self, question: str) -> RetrievalMatch:
        return self.store.find(question, self.threshold)

    def save(self, question: str, answer: str, sql: str | None = None, metadata: dict | None = None) -> None:
        self.store.add(question=question, answer=answer, sql=sql, metadata=metadata)

