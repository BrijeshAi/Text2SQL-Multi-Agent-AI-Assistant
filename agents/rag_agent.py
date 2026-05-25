from __future__ import annotations

from rag.json_rag import JsonKnowledgeBase
from schemas.domain import RetrievalMatch


class RagAgent:
    def __init__(self, knowledge_base: JsonKnowledgeBase, threshold: float) -> None:
        self.knowledge_base = knowledge_base
        self.threshold = threshold

    def run(self, question: str) -> RetrievalMatch:
        return self.knowledge_base.find(question, self.threshold)

