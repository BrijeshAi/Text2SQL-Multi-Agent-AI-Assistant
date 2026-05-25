from pathlib import Path

from cache.json_cache import JsonCacheStore
from tools.similarity import SimilarityMatcher


def test_cache_similarity_lookup(tmp_path: Path) -> None:
    cache_path = tmp_path / "cache.json"
    cache_path.write_text(
        '[{"question": "How many users own a car and have pets in California?", "answer": "12481"}]',
        encoding="utf-8",
    )
    store = JsonCacheStore(cache_path, SimilarityMatcher())
    result = store.find("users with cars and pets in california", threshold=0.5)
    assert result.found is True
    assert result.answer == "12481"

