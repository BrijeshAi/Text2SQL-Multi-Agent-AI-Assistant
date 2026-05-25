from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class AppSettings(BaseSettings):
    app_name: str = "Text2SQL Agent"
    app_env: str = "development"
    log_level: str = "INFO"
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    redshift_dsn: str | None = None
    redshift_schema: str = "public"
    max_sql_retries: int = 2

    sql_model_provider: str = "mock"
    sql_model_name: str = "gemini-1.5-pro"
    general_model_provider: str = "mock"
    general_model_name: str = "gemini-1.5-pro"

    defog_api_url: str | None = None
    defog_api_key: str | None = None
    anthropic_api_url: str = "https://api.anthropic.com/v1/messages"
    anthropic_api_key: str | None = None

    # ── Vertex AI ─────────────────────────────────────────────
    vertex_project: str | None = None
    vertex_location: str = "us-central1"
    vertex_model_name: str = "gemini-1.5-pro"

    rag_match_threshold: float = Field(default=0.88, ge=0.0, le=1.0)
    cache_match_threshold: float = Field(default=0.93, ge=0.0, le=1.0)
    mock_query_execution: bool = True

    rag_store_path: Path = BASE_DIR / "rag" / "knowledge_base.json"
    cache_store_path: Path = BASE_DIR / "cache" / "cache_store.json"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache(maxsize=1)
def get_settings() -> AppSettings:
    return AppSettings()