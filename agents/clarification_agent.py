from __future__ import annotations

import re

from schemas.domain import ClarificationResult, SchemaMetadata


class ClarificationAgent:
    def __init__(self) -> None:
        self.alias_patterns = {
            "animal owners": "Do you mean pet owners, cat owners, or dog owners?",
            "owners": "Which ownership type do you mean: vehicle ownership, pet ownership, or another attribute in the warehouse?",
        }

    def run(self, question: str, schema: SchemaMetadata) -> ClarificationResult:
        question_lower = question.lower().strip()
        for phrase, clarification in self.alias_patterns.items():
            if phrase in question_lower and "pet" not in question_lower:
                return ClarificationResult(
                    needs_clarification=True,
                    question=clarification,
                    reason=f"Ambiguous business term detected: {phrase}",
                )

        if "new york" in question_lower and "animal" in question_lower:
            return ClarificationResult(
                needs_clarification=True,
                question="I don’t see an `animal` field in the schema. Do you mean pet owners, cat owners, or dog owners in New York?",
                reason="User term does not map directly to the schema.",
            )

        tokens = set(re.findall(r"[a-z_]+", question_lower))
        schema_terms = schema.column_names() | schema.table_names()
        unsupported_terms = {"animal"} & tokens
        if unsupported_terms and "owns_pet" not in schema_terms:
            return ClarificationResult(
                needs_clarification=True,
                question="Can you clarify which attribute you want to analyze? I could not map that term to the available schema.",
                reason="Schema mismatch",
            )

        return ClarificationResult(needs_clarification=False, resolved_question=question)

