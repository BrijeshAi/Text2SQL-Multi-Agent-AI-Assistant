from __future__ import annotations

import logging
import time

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from schemas.domain import SQLExecutionResult

LOGGER = logging.getLogger(__name__)


class RedshiftClient:
    def __init__(self, dsn: str | None, *, mock_mode: bool = True, max_retries: int = 2) -> None:
        self.dsn = dsn
        self.mock_mode = mock_mode
        self.max_retries = max_retries

        # ── BUG FIX: never create an engine in mock mode ──────────────
        # Previously: engine was always created when DSN was set,
        # causing psycopg to attempt a real connection even with mock_mode=True.
        if mock_mode:
            self._engine = None
            LOGGER.info("RedshiftClient started in MOCK mode — no DB connection made.")
        else:
            if not dsn:
                raise RuntimeError("REDSHIFT_DSN must be set when MOCK_QUERY_EXECUTION=false.")
            self._engine = create_engine(dsn, pool_pre_ping=True)
            LOGGER.info("RedshiftClient connected to Redshift.")

    @property
    def engine(self) -> Engine | None:
        return self._engine

    def execute_query(self, sql: str) -> SQLExecutionResult:
        if self.mock_mode:
            return self._mock_result(sql)

        if self._engine is None:
            raise RuntimeError("REDSHIFT_DSN is not configured.")

        last_error: Exception | None = None
        for attempt in range(1, self.max_retries + 2):
            try:
                LOGGER.info("Executing SQL (attempt %s): %s", attempt, sql)
                with self._engine.connect() as connection:
                    result = connection.execute(text(sql))
                    rows = [dict(row._mapping) for row in result]
                    columns = list(result.keys())
                    return SQLExecutionResult(columns=columns, rows=rows, row_count=len(rows))
            except SQLAlchemyError as exc:
                last_error = exc
                LOGGER.exception("SQL execution failed on attempt %s", attempt)
                if attempt > self.max_retries:
                    break
                time.sleep(0.2 * attempt)
        raise RuntimeError(f"Redshift query failed after retries: {last_error}") from last_error

    def _mock_result(self, sql: str) -> SQLExecutionResult:
        sql_lower = sql.lower()
        if "premium_plan_customers" in sql_lower:
            return SQLExecutionResult(
                columns=["premium_plan_customers"],
                rows=[{"premium_plan_customers": 534}],
                row_count=1,
            )
        if "total_revenue" in sql_lower:
            return SQLExecutionResult(
                columns=["total_revenue"],
                rows=[{"total_revenue": 1284500.75}],
                row_count=1,
            )
        if "user_count" in sql_lower and "state = 'ca'" in sql_lower:
            return SQLExecutionResult(
                columns=["user_count"],
                rows=[{"user_count": 12481}],
                row_count=1,
            )
        if "group by age_group, owns_pet" in sql_lower:
            return SQLExecutionResult(
                columns=["age_group", "owns_pet", "user_count"],
                rows=[
                    {"age_group": "18-24", "owns_pet": True, "user_count": 1930},
                    {"age_group": "25-34", "owns_pet": True, "user_count": 4820},
                    {"age_group": "35-44", "owns_pet": True, "user_count": 5330},
                    {"age_group": "45-54", "owns_pet": True, "user_count": 4010},
                ],
                row_count=4,
            )
        return SQLExecutionResult(
            columns=["message"],
            rows=[{"message": "No mock result configured for this query."}],
            row_count=1,
        )