from pathlib import Path

from rag.json_rag import JsonKnowledgeBase
from tools.similarity import SimilarityMatcher


def test_rag_match_retrieval(tmp_path: Path) -> None:
    kb_path = tmp_path / "kb.json"
    kb_path.write_text(
        '[{"question": "What was the total revenue in Q2 2024?", "answer": "Revenue was $10."}]',
        encoding="utf-8",
    )
    kb = JsonKnowledgeBase(kb_path, SimilarityMatcher())
    result = kb.find("total revenue in q2 2024", threshold=0.8)
    assert result.found is True
    assert result.answer == "Revenue was $10."

