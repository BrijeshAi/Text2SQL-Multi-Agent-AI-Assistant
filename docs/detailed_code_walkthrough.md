# Detailed Code Walkthrough

## Purpose

This project is a modular multi-agent Text-to-SQL system for marketing analytics on AWS Redshift. It accepts a natural-language question, decides how to handle it, optionally retrieves an existing answer, generates safe SQL when needed, executes the query, and returns a concise human-readable response.

The implementation is optimized for:

- low latency through RAG and cache reuse
- lower LLM cost by avoiding unnecessary SQL generation
- modularity so each agent can be replaced independently
- safer analytics defaults that favor aggregates over row-level PII

## High-Level Flow

```mermaid
flowchart TD
    A["User sends question"] --> B["FastAPI /query endpoint"]
    B --> C["OrchestrationAgent"]
    C --> D["SchemaIntrospector loads Redshift schema metadata"]
    D --> E["ClarificationAgent checks ambiguity"]
    E -->|Needs clarification| F["Return clarification question to user"]
    E -->|Clear enough| G["QueryClassifierAgent chooses route"]
    G -->|General knowledge| H["GeneralKnowledgeAgent"]
    H --> I["Human-readable answer"]
    G -->|Database question| J["RagAgent checks canonical FAQ JSON"]
    J -->|Match found| I
    J -->|No match| K["CacheAgent checks short-term JSON cache"]
    K -->|Match found| I
    K -->|No match| L["SQLGenerationAgent builds prompt and generates SQL"]
    L --> M["SQL safety validation"]
    M --> N["RedshiftClient executes SQL"]
    N --> O["NaturalLanguageResponseAgent formats answer"]
    O --> P["Optional cache save"]
    P --> I
```

## Main Entry Point

The API starts in [api/main.py](C:/Users/Ashutosh/Desktop/Oracle/Python/TextToSQL/Text2SQL/api/main.py:1).

Responsibilities:

- loads app settings from environment variables
- configures logging
- builds shared dependencies like the matcher, JSON stores, LLM clients, and Redshift client
- constructs the `OrchestrationAgent`
- exposes API endpoints:
  - `GET /health`
  - `POST /query`
  - `POST /cache/save`

### Why this file matters

This is the composition root of the system. None of the agents know how the app is bootstrapped. That keeps the domain logic testable and easy to swap out.

## Core Orchestration

The request lifecycle is controlled in [agents/orchestration_agent.py](C:/Users/Ashutosh/Desktop/Oracle/Python/TextToSQL/Text2SQL/agents/orchestration_agent.py:1).

### What it does

1. Reads the incoming question.
2. Loads schema metadata from the `SchemaIntrospector`.
3. Runs the clarification step first.
4. If the query is not ambiguous, classifies it as database or general.
5. For database queries, checks RAG first.
6. If RAG misses, checks the short-term cache.
7. If cache misses, generates SQL and executes it.
8. Converts the SQL result into a concise answer.
9. Saves the result to cache if requested.

### Why the order matters

The order is intentional:

- clarification first prevents garbage SQL on underspecified questions
- classification early avoids database work for general questions
- RAG before cache allows curated canonical answers to win
- cache before SQL reduces latency and cost for repeated questions
- SQL is the expensive fallback, not the default

## Agent-by-Agent Walkthrough

## 1. Clarification Agent

Implemented in [agents/clarification_agent.py](C:/Users/Ashutosh/Desktop/Oracle/Python/TextToSQL/Text2SQL/agents/clarification_agent.py:1).

Purpose:

- detects ambiguous or schema-mismatched business language
- asks a targeted follow-up question before continuing

Example:

- input: `Show me animal owners in New York`
- output: asks whether the user means pet owners, cat owners, or dog owners

This protects the SQL agent from inventing columns that do not exist.

## 2. Generic vs Non-Generic Classifier

Implemented in [agents/classifier_agent.py](C:/Users/Ashutosh/Desktop/Oracle/Python/TextToSQL/Text2SQL/agents/classifier_agent.py:1).

Purpose:

- decides whether a question belongs to the analytics warehouse flow or a general-knowledge flow

Examples:

- `How many customers purchased a premium plan last month?` -> database
- `What is the capital of California?` -> general

This keeps non-database questions away from the SQL pipeline.

## 3. RAG Agent

Implemented in [agents/rag_agent.py](C:/Users/Ashutosh/Desktop/Oracle/Python/TextToSQL/Text2SQL/agents/rag_agent.py:1) using [rag/json_rag.py](C:/Users/Ashutosh/Desktop/Oracle/Python/TextToSQL/Text2SQL/rag/json_rag.py:1).

Purpose:

- searches curated FAQ-style JSON content for known high-value questions
- returns a canonical answer immediately when similarity is high enough

Seed data lives in [rag/knowledge_base.json](C:/Users/Ashutosh/Desktop/Oracle/Python/TextToSQL/Text2SQL/rag/knowledge_base.json:1).

Why it helps:

- faster than SQL generation and query execution
- cheaper than calling an LLM
- good for repeated executive KPIs or standardized business questions

## 4. Cache Agent

Implemented in [agents/cache_agent.py](C:/Users/Ashutosh/Desktop/Oracle/Python/TextToSQL/Text2SQL/agents/cache_agent.py:1) using [cache/json_cache.py](C:/Users/Ashutosh/Desktop/Oracle/Python/TextToSQL/Text2SQL/cache/json_cache.py:1).

Purpose:

- stores previous question-answer pairs
- supports similarity lookup for near-duplicate questions
- can save SQL-backed answers for future reuse

Seed cache lives in [cache/cache_store.json](C:/Users/Ashutosh/Desktop/Oracle/Python/TextToSQL/Text2SQL/cache/cache_store.json:1).

Difference from RAG:

- RAG is curated and canonical
- cache is short-term operational memory

## 5. SQL Generation Agent

Implemented in [agents/sql_agent.py](C:/Users/Ashutosh/Desktop/Oracle/Python/TextToSQL/Text2SQL/agents/sql_agent.py:1).

Purpose:

- turns a user question into executable Redshift SQL
- validates that the SQL is read-only
- strips formatting noise like markdown fences

Prompt construction lives in [tools/prompt_templates.py](C:/Users/Ashutosh/Desktop/Oracle/Python/TextToSQL/Text2SQL/tools/prompt_templates.py:1).

Key prompt rules:

- output SQL only
- use only schema-provided tables and columns
- prefer aggregated results
- avoid exposing raw PII unless explicitly requested
- return an unsupported sentinel query when the schema cannot answer the question

The SQL model itself is abstracted behind [tools/llm.py](C:/Users/Ashutosh/Desktop/Oracle/Python/TextToSQL/Text2SQL/tools/llm.py:1), which currently supports:

- `MockLLMClient`
- `DefogLLMClient`
- `AnthropicLLMClient`

This makes it easy to plug in Defog 7B now and swap providers later.

## 6. Redshift Execution Layer

Implemented in [db/redshift.py](C:/Users/Ashutosh/Desktop/Oracle/Python/TextToSQL/Text2SQL/db/redshift.py:1).

Purpose:

- owns Redshift connectivity through SQLAlchemy
- executes generated SQL
- retries transient failures
- returns normalized result objects

Important behavior:

- supports a mock mode for development and testing
- keeps database access in one place
- logs generated SQL execution attempts

This makes the rest of the system independent from the DB driver details.

## 7. Schema Introspection

Implemented in [db/schema.py](C:/Users/Ashutosh/Desktop/Oracle/Python/TextToSQL/Text2SQL/db/schema.py:1).

Purpose:

- pulls table and column metadata from `information_schema.columns`
- provides prompt-friendly schema context to the SQL agent
- falls back to a sample schema when no live Redshift connection is configured

Why it matters:

- reduces hallucinated columns
- keeps prompts grounded in the real warehouse
- supports safer SQL generation

## 8. Natural-Language Response Agent

Implemented in [agents/response_agent.py](C:/Users/Ashutosh/Desktop/Oracle/Python/TextToSQL/Text2SQL/agents/response_agent.py:1).

Purpose:

- formats query results into concise stakeholder-friendly language
- avoids dumping raw SQL result structures on end users

Examples:

- `534 customers purchased a premium plan last month.`
- `There are 12,481 users in California who own a car and have pets.`
- `The largest age group with pet ownership is 35-44.`

## Shared Models and Types

The request and response contracts live in [schemas/domain.py](C:/Users/Ashutosh/Desktop/Oracle/Python/TextToSQL/Text2SQL/schemas/domain.py:1).

These Pydantic models define:

- route types
- answer source types
- schema metadata shapes
- cache and retrieval match payloads
- API request and response objects

This gives the app a consistent typed interface across modules.

## Similarity Logic

Implemented in [tools/similarity.py](C:/Users/Ashutosh/Desktop/Oracle/Python/TextToSQL/Text2SQL/tools/similarity.py:1).

Purpose:

- powers both RAG lookup and cache lookup
- supports near-duplicate matching without external embedding infrastructure

Current approach:

- token normalization
- stop-word removal
- light singularization
- token overlap scoring
- sequence similarity scoring

This is intentionally simple and cheap. It is easy to replace later with embeddings if needed.

## Configuration

Environment-driven configuration is handled in [config/settings.py](C:/Users/Ashutosh/Desktop/Oracle/Python/TextToSQL/Text2SQL/config/settings.py:1).

Key settings:

- API host and port
- Redshift DSN and schema
- LLM provider selection
- provider credentials
- RAG and cache thresholds
- mock execution toggle
- retry count

The sample environment template is in [.env.example](C:/Users/Ashutosh/Desktop/Oracle/Python/TextToSQL/Text2SQL/.env.example:1).

## Example End-to-End Scenarios

## Scenario 1: Cached analytical question

Question:

```text
How many users own a car and have pets in California?
```

Flow:

1. Clarification agent says no clarification needed.
2. Classifier routes to database.
3. RAG misses.
4. Cache finds a close match.
5. Answer is returned immediately.

## Scenario 2: Canonical FAQ match

Question:

```text
How many customers purchased a premium plan last month?
```

Flow:

1. Clarification passes.
2. Classifier routes to database.
3. RAG finds a canonical answer.
4. SQL generation is skipped.

## Scenario 3: New analytical question

Question:

```text
What’s the distribution of users by age group and pet ownership?
```

Flow:

1. Clarification passes.
2. Classifier routes to database.
3. RAG misses.
4. Cache misses.
5. SQL agent generates grouped SQL.
6. Redshift executes it.
7. Response agent summarizes the dominant pet-owning age group.

## Scenario 4: Out-of-scope question

Question:

```text
What is the capital of California?
```

Flow:

1. Clarification passes.
2. Classifier routes to general.
3. General knowledge agent answers directly.
4. SQL is never generated.

## Testing Coverage

Minimal tests were added in the [tests](C:/Users/Ashutosh/Desktop/Oracle/Python/TextToSQL/Text2SQL/tests:1) folder for:

- query classification
- clarification detection
- RAG match retrieval
- cache lookup
- SQL prompt formatting
- Redshift execution wrapper

## Extension Points

This codebase is intentionally easy to extend:

- replace JSON RAG with vector search
- replace JSON cache with Redis
- replace mock SQL generation with Defog or Claude
- add conversation state for multi-turn clarification
- add richer SQL validation and governance rules
- add auth, rate limiting, and audit logging for production

## Final Takeaway

The system is built as a layered decision pipeline rather than a single monolithic agent. That gives you better control, lower cost, safer SQL generation, and clearer observability into why a particular answer path was chosen.

