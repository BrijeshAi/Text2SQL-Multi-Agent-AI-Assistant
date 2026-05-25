from agents.clarification_agent import ClarificationAgent
from db.schema import SchemaIntrospector


def test_ambiguous_query_needs_clarification() -> None:
    schema = SchemaIntrospector(None, "public").get_schema_metadata()
    agent = ClarificationAgent()
    result = agent.run("Show me animal owners in New York", schema)
    assert result.needs_clarification is True
    assert "pet owners" in (result.question or "")

