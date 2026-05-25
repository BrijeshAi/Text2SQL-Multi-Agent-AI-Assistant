from __future__ import annotations

import logging

from agents.cache_agent import CacheAgent
from agents.classifier_agent import QueryClassifierAgent
from agents.clarification_agent import ClarificationAgent
from agents.general_knowledge_agent import GeneralKnowledgeAgent
from agents.rag_agent import RagAgent
from agents.response_agent import NaturalLanguageResponseAgent
from agents.sql_agent import SQLGenerationAgent
from db.redshift import RedshiftClient
from db.schema import SchemaIntrospector
from schemas.domain import AnswerSource, QueryRequest, QueryResponse, QueryRoute


LOGGER = logging.getLogger(__name__)


class OrchestrationAgent:
    def __init__(
        self,
        *,
        clarification_agent: ClarificationAgent,
        classifier_agent: QueryClassifierAgent,
        rag_agent: RagAgent,
        cache_agent: CacheAgent,
        sql_agent: SQLGenerationAgent,
        general_agent: GeneralKnowledgeAgent,
        response_agent: NaturalLanguageResponseAgent,
        schema_introspector: SchemaIntrospector,
        redshift_client: RedshiftClient,
    ) -> None:
        self.clarification_agent = clarification_agent
        self.classifier_agent = classifier_agent
        self.rag_agent = rag_agent
        self.cache_agent = cache_agent
        self.sql_agent = sql_agent
        self.general_agent = general_agent
        self.response_agent = response_agent
        self.schema_introspector = schema_introspector
        self.redshift_client = redshift_client

    def run(self, request: QueryRequest) -> QueryResponse:
        question = request.question.strip()
        schema = self.schema_introspector.get_schema_metadata()

        clarification = self.clarification_agent.run(question, schema)
        if clarification.needs_clarification:
            LOGGER.info("Clarification requested: %s", clarification.reason)
            return QueryResponse(
                route=QueryRoute.DATABASE,
                source=AnswerSource.CLARIFICATION,
                answer=clarification.question or "Please clarify your request.",
                clarification_needed=True,
                clarification_question=clarification.question,
            )

        route = self.classifier_agent.run(question, schema)
        LOGGER.info("Query route selected: %s", route)
        if route == QueryRoute.GENERAL:
            answer = self.general_agent.run(question)
            return QueryResponse(route=route, source=AnswerSource.GENERAL, answer=answer)

        rag_match = self.rag_agent.run(question)
        if rag_match.found:
            LOGGER.info("Answered from RAG with score %.4f", rag_match.score)
            return QueryResponse(route=route, source=AnswerSource.RAG, answer=rag_match.answer or "")

        cache_match = self.cache_agent.run(question)
        if cache_match.found:
            LOGGER.info("Answered from cache with score %.4f", cache_match.score)
            return QueryResponse(route=route, source=AnswerSource.CACHE, answer=cache_match.answer or "")

        sql = self.sql_agent.run(question, schema)
        result = self.redshift_client.execute_query(sql)
        answer = self.response_agent.run(question, result)

        cache_saved = False
        if request.save_result:
            self.cache_agent.save(question=question, answer=answer, sql=sql, metadata={"source": "sql"})
            cache_saved = True

        return QueryResponse(
            route=route,
            source=AnswerSource.SQL,
            answer=answer,
            sql=sql,
            results=result.rows,
            cache_saved=cache_saved,
            save_prompt=(
                None
                if request.save_result
                else "Would you like to save this question and answer to the cache for future reuse?"
            ),
        )

