from __future__ import annotations

from tools.llm import LLMClient
from tools.prompt_templates import GENERAL_SYSTEM_PROMPT


class GeneralKnowledgeAgent:
    def __init__(self, client: LLMClient) -> None:
        self.client = client

    def run(self, question: str) -> str:
        return self.client.complete(question, system_prompt=GENERAL_SYSTEM_PROMPT)

