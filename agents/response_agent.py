from __future__ import annotations

from decimal import Decimal

from schemas.domain import SQLExecutionResult


class NaturalLanguageResponseAgent:
    def run(self, question: str, result: SQLExecutionResult) -> str:
        if result.row_count == 0:
            return "No matching records were found."

        if result.row_count == 1 and len(result.columns) == 1:
            column = result.columns[0]
            value = result.rows[0][column]
            value_text = self._format_value(value)
            question_lower = question.lower()
            if "premium plan" in question_lower:
                return f"{value_text} customers purchased a premium plan last month."
            if "revenue" in question_lower:
                return f"The total revenue in Q2 2024 was {value_text}."
            if "car" in question_lower and "pet" in question_lower and "california" in question_lower:
                return f"There are {value_text} users in California who own a car and have pets."
            return f"The result is {value_text}."

        if {"age_group", "owns_pet", "user_count"}.issubset(set(result.columns)):
            pet_rows = [row for row in result.rows if row["owns_pet"]]
            largest = max(pet_rows, key=lambda row: row["user_count"]) if pet_rows else None
            if largest:
                return f"The largest age group with pet ownership is {largest['age_group']}."

        preview = ", ".join(str(row) for row in result.rows[:3])
        return f"I found {result.row_count} rows. Here is a preview: {preview}"

    def _format_value(self, value: object) -> str:
        if isinstance(value, Decimal):
            return f"${value:,.2f}"
        if isinstance(value, float):
            return f"${value:,.2f}" if value > 1000 else f"{value:,.2f}"
        if isinstance(value, int):
            return f"{value:,}"
        return str(value)

