from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from schemas.domain import RetrievalMatch
from tools.similarity import SimilarityMatcher


class JsonKnowledgeBase:
    def __init__(self, path: Path, matcher: SimilarityMatcher) -> None:
        self.path = path
        self.matcher = matcher
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text("[]", encoding="utf-8")

    def load(self) -> list[dict[str, Any]]:
        return json.loads(self.path.read_text(encoding="utf-8"))

    def find(self, question: str, threshold: float) -> RetrievalMatch:
        best_match: dict[str, Any] | None = None
        best_score = 0.0
        for item in self.load():
            score = self.matcher.score(question, item["question"])
            if score > best_score:
                best_score = score
                best_match = item

        if best_match and best_score >= threshold:
            return RetrievalMatch(
                found=True,
                score=best_score,
                question=best_match["question"],
                answer=best_match["answer"],
                metadata=best_match.get("metadata", {}),
            )
        return RetrievalMatch(found=False, score=best_score)

