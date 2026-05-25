# Text2SQL Multi-Agent System

Production-style FastAPI service for answering natural-language questions over an AWS Redshift warehouse containing population, campaign, and purchase data. The pipeline uses clarification, routing, retrieval, cache lookup, SQL generation, Redshift execution, and response synthesis.

## Architecture

```text
User Query
  -> Question Clarification Agent
  -> Generic vs Non-Generic Classifier
  -> RAG Agent
  -> Cache Agent
  -> SQL Generation Agent
  -> Redshift Execution
  -> Natural-language Response
  -> Optional Save to Cache
```

## Project Structure

```text
agents/
  cache_agent.py
  classifier_agent.py
  clarification_agent.py
  general_knowledge_agent.py
  orchestration_agent.py
  rag_agent.py
  response_agent.py
  sql_agent.py
api/
  main.py
cache/
  cache_store.json
  json_cache.py
config/
  logging.py
  settings.py
db/
  redshift.py
  schema.py
examples/
  example_queries.md
  prompts.md
rag/
  json_rag.py
  knowledge_base.json
schemas/
  domain.py
tests/
  ...
tools/
  llm.py
  prompt_templates.py
  similarity.py
```

## Features

- Clarifies ambiguous requests before SQL generation.
- Routes non-database questions to a general-knowledge path.
- Checks curated FAQ answers before invoking SQL.
- Checks a short-term cache for repeated or near-duplicate questions.
- Uses schema-aware prompt construction for Redshift SQL generation.
- Enforces read-only SQL and avoids unsupported columns by grounding prompts in schema metadata.
- Includes Redshift schema introspection, retry handling, structured logging, and minimal tests.
- Favors aggregate answers and avoids row-level PII by default.

## Quick Start

1. Create a virtual environment and install dependencies:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e .[dev]
```

2. Copy the environment template and fill in credentials:

```bash
copy .env.example .env
```

3. Run the API:

```bash
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

4. Production example with Gunicorn:

```bash
gunicorn api.main:app -k uvicorn.workers.UvicornWorker --workers 4 --bind 0.0.0.0:8000
```

## Configuration

Important environment variables:

- `REDSHIFT_DSN`: SQLAlchemy DSN for Redshift.
- `REDSHIFT_SCHEMA`: default schema to introspect.
- `SQL_MODEL_PROVIDER`: `mock`, `defog`, or `anthropic`.
- `GENERAL_MODEL_PROVIDER`: `mock` or `anthropic`.
- `RAG_MATCH_THRESHOLD`: similarity threshold for FAQ retrieval.
- `CACHE_MATCH_THRESHOLD`: similarity threshold for cache lookup.
- `MOCK_QUERY_EXECUTION`: when `true`, the DB wrapper can be tested without a live warehouse.

## API

### `POST /query`

Request:

```json
{
  "question": "How many users own a car and have pets in California?",
  "save_result": false
}
```

Response shape:

```json
{
  "route": "database",
  "source": "sql",
  "answer": "There are 12,481 users in California who own a car and have pets.",
  "sql": "SELECT COUNT(*) AS user_count ...",
  "clarification_needed": false,
  "save_prompt": "Would you like to save this question and answer to the cache for future reuse?"
}
```

### `POST /cache/save`

Persists a question and answer pair for future similarity lookup.

### `GET /health`

Returns a simple health payload.

## Running Tests

```bash
pytest
```

## LLM Providers

The SQL agent is pluggable:

- `MockLLMClient`: deterministic local development.
- `DefogLLMClient`: placeholder HTTP adapter for a fine-tuned SQL endpoint.
- `AnthropicLLMClient`: generic message completion adapter.

The default local setup uses `mock`, which keeps the app runnable while you wire real credentials.

## Security Notes

- The SQL validator only permits read-only statements.
- The prompt instructs the model to avoid raw PII and prefer aggregates.
- The response formatter is optimized for aggregate insights instead of exposing row-level demographic data.

## Example Questions

- "How many users own a car and have pets in California?"
- "What’s the distribution of users by age group and pet ownership?"
- "What was the total revenue in Q2 2024?"
- "How many customers purchased a premium plan last month?"
- "What is the capital of California?" -> routed to the general-knowledge path.

