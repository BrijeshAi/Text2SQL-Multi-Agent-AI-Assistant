from db.schema import SchemaIntrospector
from tools.prompt_templates import build_sql_generation_prompt


def test_sql_prompt_contains_schema_and_rules() -> None:
    schema = SchemaIntrospector(None, "public").get_schema_metadata()
    prompt = build_sql_generation_prompt("How many users are in California?", schema)
    assert "Return only executable SQL" in prompt
    assert "population_profiles" in prompt
    assert "campaign_purchases" in prompt

