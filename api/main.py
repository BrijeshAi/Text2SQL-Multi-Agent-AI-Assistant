"""
api/main.py — Text2SQL Multi-Agent FastAPI Application
Supports LLM providers: mock | anthropic | defog | vertex

BUG FIX #3: Removed reload=True on Windows (causes immediate shutdown).
            Use launch.json or run uvicorn directly without --reload.
"""
from __future__ import annotations

import logging
import sys

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from agents.cache_agent import CacheAgent
from agents.classifier_agent import QueryClassifierAgent
from agents.clarification_agent import ClarificationAgent
from agents.general_knowledge_agent import GeneralKnowledgeAgent
from agents.orchestration_agent import OrchestrationAgent
from agents.rag_agent import RagAgent
from agents.response_agent import NaturalLanguageResponseAgent
from agents.sql_agent import SQLGenerationAgent
from cache.json_cache import JsonCacheStore
from config.logging import configure_logging
from config.settings import get_settings
from db.redshift import RedshiftClient
from db.schema import SchemaIntrospector
from rag.json_rag import JsonKnowledgeBase
from schemas.domain import QueryRequest, QueryResponse, SaveCacheRequest
from tools.llm import AnthropicLLMClient, DefogLLMClient, LLMClient, MockLLMClient
from tools.similarity import SimilarityMatcher

LOGGER = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────
# LLM client factory
# ─────────────────────────────────────────────────────────────

def build_llm_client(
    provider: str,
    model_name: str,
    *,
    api_url: str | None = None,
    api_key: str | None = None,
    vertex_project: str | None = None,
    vertex_location: str = "us-central1",
) -> LLMClient:
    """
    Factory that returns the correct LLMClient.

    Providers (SQL_MODEL_PROVIDER / GENERAL_MODEL_PROVIDER in .env):
        mock      — no credentials, safe for local dev / CI
        vertex    — Google Vertex AI (Gemini models)
        anthropic — Anthropic Messages API
        defog     — Defog SQL endpoint
    """
    p = provider.lower()

    # ── Vertex AI ───────────────────────────────────────────
    if p == "vertex":
        try:
            import vertexai
            from vertexai.generative_models import GenerationConfig, GenerativeModel
        except ImportError as exc:
            raise RuntimeError(
                "google-cloud-aiplatform is not installed.\n"
                "Run: pip install google-cloud-aiplatform"
            ) from exc

        if not vertex_project:
            raise RuntimeError(
                "VERTEX_PROJECT is missing in your .env file.\n"
                "Add: VERTEX_PROJECT=your-gcp-project-id"
            )

        class _VertexClient(LLMClient):
            def __init__(self) -> None:
                vertexai.init(project=vertex_project, location=vertex_location)
                self._model = GenerativeModel(model_name)
                self._cfg = GenerationConfig(max_output_tokens=700, temperature=0.0)
                LOGGER.info(
                    "Vertex AI ready | project=%s location=%s model=%s",
                    vertex_project, vertex_location, model_name,
                )

            def complete(self, prompt: str, *, system_prompt: str | None = None) -> str:
                content = (
                    f"[System]\n{system_prompt}\n\n[User]\n{prompt}"
                    if system_prompt else prompt
                )
                try:
                    return self._model.generate_content(
                        content, generation_config=self._cfg
                    ).text.strip()
                except Exception as exc:
                    LOGGER.error("Vertex AI error: %s", exc)
                    raise

        return _VertexClient()

    # ── Anthropic ────────────────────────────────────────────
    if p == "anthropic":
        if not api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is required for the anthropic provider.")
        return AnthropicLLMClient(
            api_url=api_url or "https://api.anthropic.com/v1/messages",
            api_key=api_key,
            model_name=model_name,
        )

    # ── Defog ────────────────────────────────────────────────
    if p == "defog":
        if not api_key or not api_url:
            raise RuntimeError("DEFOG_API_URL and DEFOG_API_KEY are required.")
        return DefogLLMClient(api_url=api_url, api_key=api_key, model_name=model_name)

    # ── Mock (default fallback) ───────────────────────────────
    LOGGER.info("Using MockLLMClient for provider='%s'.", provider)
    return MockLLMClient()


# ─────────────────────────────────────────────────────────────
# App factory
# ─────────────────────────────────────────────────────────────

def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)

    LOGGER.info(
        "Starting %s | env=%s | sql_provider=%s | general_provider=%s",
        settings.app_name, settings.app_env,
        settings.sql_model_provider, settings.general_model_provider,
    )

    matcher     = SimilarityMatcher()
    rag_store   = JsonKnowledgeBase(settings.rag_store_path, matcher)
    cache_store = JsonCacheStore(settings.cache_store_path, matcher)

    redshift_client = RedshiftClient(
        settings.redshift_dsn,
        mock_mode=settings.mock_query_execution,
        max_retries=settings.max_sql_retries,
    )
    schema_introspector = SchemaIntrospector(
        redshift_client.engine, settings.redshift_schema
    )

    vertex_kwargs = dict(
        vertex_project=settings.vertex_project,
        vertex_location=settings.vertex_location,
    )

    sql_llm = build_llm_client(
        settings.sql_model_provider,
        settings.vertex_model_name if settings.sql_model_provider == "vertex" else settings.sql_model_name,
        api_url=settings.defog_api_url or settings.anthropic_api_url,
        api_key=settings.defog_api_key or settings.anthropic_api_key,
        **vertex_kwargs,
    )
    general_llm = build_llm_client(
        settings.general_model_provider,
        settings.vertex_model_name if settings.general_model_provider == "vertex" else settings.general_model_name,
        api_url=settings.anthropic_api_url,
        api_key=settings.anthropic_api_key,
        **vertex_kwargs,
    )

    orchestrator = OrchestrationAgent(
        clarification_agent=ClarificationAgent(),
        classifier_agent=QueryClassifierAgent(),
        rag_agent=RagAgent(rag_store, settings.rag_match_threshold),
        cache_agent=CacheAgent(cache_store, settings.cache_match_threshold),
        sql_agent=SQLGenerationAgent(sql_llm),
        general_agent=GeneralKnowledgeAgent(general_llm),
        response_agent=NaturalLanguageResponseAgent(),
        schema_introspector=schema_introspector,
        redshift_client=redshift_client,
    )

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="Natural-language query interface over Redshift via Vertex AI.",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health", tags=["ops"])
    def health() -> dict:
        return {
            "status": "ok",
            "environment": settings.app_env,
            "sql_provider": settings.sql_model_provider,
            "general_provider": settings.general_model_provider,
            "mock_query": settings.mock_query_execution,
        }

    @app.post("/query", response_model=QueryResponse, tags=["query"])
    def query(request: QueryRequest) -> QueryResponse:
        try:
            return orchestrator.run(request)
        except Exception as exc:
            LOGGER.exception("Error processing query: %s", exc)
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/cache/save", tags=["cache"])
    def save_cache(request: SaveCacheRequest) -> dict:
        try:
            cache_store.add(
                question=request.question,
                answer=request.answer,
                sql=request.sql,
                metadata=request.metadata,
            )
            return {"saved": True}
        except Exception as exc:
            LOGGER.exception("Cache save failed: %s", exc)
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.get("/cache", tags=["cache"])
    def list_cache() -> list[dict]:
        return cache_store.all()

    @app.delete("/cache", tags=["cache"])
    def clear_cache() -> dict:
        cache_store.clear()
        return {"cleared": True}

    return app


app = create_app()

# ── Entry point (python api/main.py) ────────────────────────
if __name__ == "__main__":
    import uvicorn

    _s = get_settings()

    # BUG FIX #3: --reload crashes immediately on Windows (spawn multiprocessing).
    # Only enable reload on Linux/macOS.
    _reload = _s.app_env == "development" and sys.platform != "win32"
    if sys.platform == "win32" and _s.app_env == "development":
        LOGGER.warning("Windows detected: --reload disabled. Use VS Code launch.json for debug mode.")

    uvicorn.run(
        "api.main:app",
        host=_s.api_host,
        port=_s.api_port,
        reload=_reload,
        log_level=_s.log_level.lower(),
    )