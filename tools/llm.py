from __future__ import annotations

import json
from abc import ABC, abstractmethod
from typing import Any

import httpx


class LLMClient(ABC):
    @abstractmethod
    def complete(self, prompt: str, *, system_prompt: str | None = None) -> str:
        raise NotImplementedError


class MockLLMClient(LLMClient):
    """Deterministic fallback for local development and tests."""

    def complete(self, prompt: str, *, system_prompt: str | None = None) -> str:
        prompt_lower = prompt.lower()
        if "capital of california" in prompt_lower:
            return "Sacramento is the capital of California."
        if "premium plan" in prompt_lower:
            return (
                "SELECT COUNT(DISTINCT customer_id) AS premium_plan_customers "
                "FROM purchases WHERE plan_tier = 'premium' "
                "AND purchase_date >= dateadd(month, -1, current_date);"
            )
        if "total revenue" in prompt_lower and "q2 2024" in prompt_lower:
            return (
                "SELECT SUM(revenue) AS total_revenue FROM campaign_purchases "
                "WHERE purchase_date >= DATE '2024-04-01' "
                "AND purchase_date < DATE '2024-07-01';"
            )
        if "car" in prompt_lower and "pet" in prompt_lower and "california" in prompt_lower:
            return (
                "SELECT COUNT(*) AS user_count FROM population_profiles "
                "WHERE owns_vehicle = true AND owns_pet = true AND state = 'CA';"
            )
        if "age group" in prompt_lower and "pet ownership" in prompt_lower:
            return (
                "SELECT age_group, owns_pet, COUNT(*) AS user_count "
                "FROM population_profiles GROUP BY age_group, owns_pet "
                "ORDER BY age_group, owns_pet;"
            )
        return "SELECT 'UNSUPPORTED_QUERY' AS error_message;"


class AnthropicLLMClient(LLMClient):
    def __init__(self, api_url: str, api_key: str, model_name: str, timeout: float = 30.0) -> None:
        self.api_url = api_url
        self.api_key = api_key
        self.model_name = model_name
        self.timeout = timeout

    def complete(self, prompt: str, *, system_prompt: str | None = None) -> str:
        payload: dict[str, Any] = {
            "model": self.model_name,
            "system": system_prompt or "",
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 700,
        }
        response = httpx.post(
            self.api_url,
            headers={
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            content=json.dumps(payload),
            timeout=self.timeout,
        )
        response.raise_for_status()
        data = response.json()
        content = data.get("content", [])
        if not content:
            raise ValueError("Anthropic response did not contain message content.")
        return content[0].get("text", "").strip()


class DefogLLMClient(LLMClient):
    """Generic HTTP adapter for a hosted Defog-style SQL endpoint."""

    def __init__(self, api_url: str, api_key: str, model_name: str, timeout: float = 30.0) -> None:
        self.api_url = api_url
        self.api_key = api_key
        self.model_name = model_name
        self.timeout = timeout

    def complete(self, prompt: str, *, system_prompt: str | None = None) -> str:
        payload = {
            "model": self.model_name,
            "prompt": prompt,
            "system_prompt": system_prompt or "",
        }
        response = httpx.post(
            self.api_url,
            headers={"authorization": f"Bearer {self.api_key}", "content-type": "application/json"},
            json=payload,
            timeout=self.timeout,
        )
        response.raise_for_status()
        data = response.json()
        return str(data.get("sql") or data.get("completion") or "").strip()

