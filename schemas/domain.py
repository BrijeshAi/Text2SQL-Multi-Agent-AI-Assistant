from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class QueryRoute(str, Enum):
    DATABASE = "database"
    GENERAL = "general"


class AnswerSource(str, Enum):
    CLARIFICATION = "clarification"
    GENERAL = "general"
    RAG = "rag"
    CACHE = "cache"
    SQL = "sql"


class ColumnSchema(BaseModel):
    name: str
    data_type: str
    description: str | None = None


class TableSchema(BaseModel):
    name: str
    columns: list[ColumnSchema]
    description: str | None = None


class SchemaMetadata(BaseModel):
    schema_name: str
    tables: list[TableSchema]

    def column_names(self) -> set[str]:
        return {
            column.name.lower()
            for table in self.tables
            for column in table.columns
        }

    def table_names(self) -> set[str]:
        return {table.name.lower() for table in self.tables}

    def to_prompt_text(self) -> str:
        sections: list[str] = []
        for table in self.tables:
            header = f"Table {table.name}: {table.description or 'No description'}"
            columns = ", ".join(
                f"{column.name} ({column.data_type})"
                + (f" - {column.description}" if column.description else "")
                for column in table.columns
            )
            sections.append(f"{header}\nColumns: {columns}")
        return "\n\n".join(sections)


class ClarificationResult(BaseModel):
    needs_clarification: bool
    question: str | None = None
    resolved_question: str | None = None
    reason: str | None = None


class RetrievalMatch(BaseModel):
    found: bool
    score: float = 0.0
    question: str | None = None
    answer: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class SQLExecutionResult(BaseModel):
    columns: list[str]
    rows: list[dict[str, Any]]
    row_count: int


class QueryRequest(BaseModel):
    question: str
    save_result: bool = False


class SaveCacheRequest(BaseModel):
    question: str
    answer: str
    sql: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class QueryResponse(BaseModel):
    route: QueryRoute
    source: AnswerSource
    answer: str
    clarification_needed: bool = False
    clarification_question: str | None = None
    sql: str | None = None
    results: list[dict[str, Any]] = Field(default_factory=list)
    cache_saved: bool = False
    save_prompt: str | None = None

