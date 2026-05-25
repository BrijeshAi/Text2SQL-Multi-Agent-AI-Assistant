from __future__ import annotations

import re
from difflib import SequenceMatcher


class SimilarityMatcher:
    """Lightweight similarity matcher without external embedding dependencies."""

    word_pattern = re.compile(r"[a-z0-9_]+")
    stop_words = {
        "a",
        "an",
        "and",
        "are",
        "by",
        "for",
        "has",
        "have",
        "how",
        "in",
        "is",
        "me",
        "many",
        "of",
        "own",
        "owns",
        "show",
        "the",
        "to",
        "was",
        "what",
        "with",
    }

    def normalize(self, text: str) -> str:
        return " ".join(
            self._canonicalize_token(token)
            for token in self.word_pattern.findall(text.lower())
            if token not in self.stop_words
        )

    def _canonicalize_token(self, token: str) -> str:
        if len(token) > 3 and token.endswith("s"):
            return token[:-1]
        return token

    def tokenize(self, text: str) -> set[str]:
        return set(self.normalize(text).split())

    def score(self, left: str, right: str) -> float:
        left_norm = self.normalize(left)
        right_norm = self.normalize(right)
        if not left_norm or not right_norm:
            return 0.0

        sequence_score = SequenceMatcher(None, left_norm, right_norm).ratio()
        left_tokens = self.tokenize(left_norm)
        right_tokens = self.tokenize(right_norm)
        union = left_tokens | right_tokens
        token_score = len(left_tokens & right_tokens) / len(union) if union else 0.0
        containment_bonus = 1.0 if left_tokens.issubset(right_tokens) or right_tokens.issubset(left_tokens) else 0.0
        prefix_bonus = 1.0 if left_norm == right_norm else 0.0
        return round(
            (sequence_score * 0.35)
            + (token_score * 0.45)
            + (containment_bonus * 0.10)
            + (prefix_bonus * 0.10),
            4,
        )
