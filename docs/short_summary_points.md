# Short Summary in Points

- This project is a multi-agent Text-to-SQL system for a marketing analytics Redshift warehouse.
- It answers natural-language questions and returns concise business-friendly responses.
- The request flow is: clarification -> classification -> RAG -> cache -> SQL generation -> Redshift execution -> response formatting.
- The clarification agent stops ambiguous questions before they reach SQL generation.
- The classifier routes non-database questions to a general-knowledge path.
- The RAG layer checks curated FAQ answers first to reduce latency and LLM cost.
- The cache layer checks previous question-answer pairs for repeated or near-duplicate queries.
- The SQL agent uses schema-aware prompting and only allows read-only SQL.
- The schema introspector grounds SQL generation in actual Redshift tables and columns.
- The response agent converts SQL results into short stakeholder-friendly answers.
- The system avoids exposing raw PII by default and prefers aggregated insights.
- The architecture is modular, so any agent or provider can be replaced independently.
- The backend is built with FastAPI and is ready for Gunicorn deployment.
- The LLM layer is pluggable and currently supports mock, Defog-style, and Anthropic-style clients.
- Sample RAG and cache JSON files are included for quick local testing.
- Basic tests cover classification, clarification, retrieval, cache matching, prompt formatting, and DB execution wrapper behavior.
- The current local setup can run safely in mock mode until real Redshift and model credentials are configured.

