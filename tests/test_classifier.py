from agents.classifier_agent import QueryClassifierAgent
from db.schema import SchemaIntrospector


def test_database_query_classification() -> None:
    schema = SchemaIntrospector(None, "public").get_schema_metadata()
    agent = QueryClassifierAgent()
    assert agent.run("How many customers purchased a premium plan last month?", schema).value == "database"


def test_general_query_classification() -> None:
    schema = SchemaIntrospector(None, "public").get_schema_metadata()
    agent = QueryClassifierAgent()
    assert agent.run("What is the capital of California?", schema).value == "general"

