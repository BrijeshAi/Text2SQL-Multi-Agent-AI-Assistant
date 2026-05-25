from __future__ import annotations

import logging
import re

from schemas.domain import SchemaMetadata
from tools.llm import LLMClient
from tools.prompt_templates import build_sql_generation_prompt


LOGGER = logging.getLogger(__name__)


class SQLSafetyError(ValueError):
    pass


class SQLGenerationAgent:
    def __init__(self, client: LLMClient) -> None:
        self.client = client

    def run(self, question: str, schema: SchemaMetadata) -> str:
        prompt = build_sql_generation_prompt(question, schema)
        response = self.client.complete(prompt)
        sql = self._sanitize_sql(response)
        self._validate_read_only(sql)
        LOGGER.info("Generated SQL: %s", sql)
        return sql

    def _sanitize_sql(self, raw_output: str) -> str:
        cleaned = raw_output.strip()
        cleaned = cleaned.removeprefix("```sql").removeprefix("```").removesuffix("```").strip()
        cleaned = cleaned.rstrip(";").strip()
        return f"{cleaned};"

    def _validate_read_only(self, sql: str) -> None:
        compact = re.sub(r"\s+", " ", sql.lower()).strip()
        if not (compact.startswith("select") or compact.startswith("with")):
            raise SQLSafetyError("Only read-only SELECT statements are allowed.")
        blocked = {"insert ", "update ", "delete ", "drop ", "alter ", "truncate ", "create "}
        if any(keyword in compact for keyword in blocked):
            raise SQLSafetyError("Mutating SQL detected.")

