from __future__ import annotations

import logging
from functools import lru_cache

from sqlalchemy import text
from sqlalchemy.engine import Engine

from schemas.domain import ColumnSchema, SchemaMetadata, TableSchema


LOGGER = logging.getLogger(__name__)


class SchemaIntrospector:
    def __init__(self, engine: Engine | None, schema_name: str) -> None:
        self.engine = engine
        self.schema_name = schema_name

    @lru_cache(maxsize=1)
    def get_schema_metadata(self) -> SchemaMetadata:
        if self.engine is None:
            LOGGER.warning("No database engine configured; using sample schema metadata.")
            return self._sample_schema()

        query = text(
            """
            SELECT table_name, column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = :schema_name
            ORDER BY table_name, ordinal_position
            """
        )
        table_map: dict[str, list[ColumnSchema]] = {}
        with self.engine.connect() as connection:
            for row in connection.execute(query, {"schema_name": self.schema_name}):
                table_map.setdefault(
                    row.table_name,
                    [],
                ).append(ColumnSchema(name=row.column_name, data_type=row.data_type))

        tables = [TableSchema(name=name, columns=columns) for name, columns in table_map.items()]
        return SchemaMetadata(schema_name=self.schema_name, tables=tables)

    def _sample_schema(self) -> SchemaMetadata:
        return SchemaMetadata(
            schema_name=self.schema_name,
            tables=[
                TableSchema(
                    name="population_profiles",
                    description="US consumer and demographic profile table.",
                    columns=[
                        ColumnSchema(name="customer_id", data_type="bigint"),
                        ColumnSchema(name="state", data_type="varchar", description="Two-letter US state code"),
                        ColumnSchema(name="age_group", data_type="varchar"),
                        ColumnSchema(name="owns_vehicle", data_type="boolean"),
                        ColumnSchema(name="owns_pet", data_type="boolean"),
                        ColumnSchema(name="household_income_band", data_type="varchar"),
                    ],
                ),
                TableSchema(
                    name="campaign_purchases",
                    description="Purchase and campaign attribution facts.",
                    columns=[
                        ColumnSchema(name="customer_id", data_type="bigint"),
                        ColumnSchema(name="campaign_id", data_type="varchar"),
                        ColumnSchema(name="plan_tier", data_type="varchar"),
                        ColumnSchema(name="purchase_date", data_type="date"),
                        ColumnSchema(name="revenue", data_type="numeric"),
                    ],
                ),
                TableSchema(
                    name="campaign_events",
                    description="Campaign engagement events.",
                    columns=[
                        ColumnSchema(name="customer_id", data_type="bigint"),
                        ColumnSchema(name="campaign_id", data_type="varchar"),
                        ColumnSchema(name="event_type", data_type="varchar"),
                        ColumnSchema(name="event_timestamp", data_type="timestamp"),
                    ],
                ),
            ],
        )

