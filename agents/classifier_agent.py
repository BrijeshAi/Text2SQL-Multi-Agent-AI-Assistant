from __future__ import annotations

import re

from schemas.domain import QueryRoute, SchemaMetadata


class QueryClassifierAgent:
    analytics_terms = {
        "count",
        "how many",
        "distribution",
        "revenue",
        "purchased",
        "purchase",
        "campaign",
        "customers",
        "users",
        "age group",
        "california",
        "last month",
        "q2",
        "state",
    }
    general_terms = {
        "capital",
        "weather",
        "history",
        "meaning of life",
        "recipe",
    }

    def run(self, question: str, schema: SchemaMetadata) -> QueryRoute:
        text = question.lower()
        if any(term in text for term in self.general_terms):
            return QueryRoute.GENERAL
        if any(term in text for term in self.analytics_terms):
            return QueryRoute.DATABASE

        tokens = set(re.findall(r"[a-z_]+", text))
        schema_overlap = len(tokens & (schema.column_names() | schema.table_names()))
        return QueryRoute.DATABASE if schema_overlap > 0 else QueryRoute.GENERAL
