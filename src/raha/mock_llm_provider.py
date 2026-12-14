"""Deterministic offline provider used by unit tests and notebooks."""

from __future__ import annotations

import json
from collections import deque
from dataclasses import dataclass
from typing import Deque

from pydantic import BaseModel, ValidationError

from .llm_provider import (
    LLMInvalidResponseError,
    LLMProvider,
    OutputModel,
    StructuredLLMResult,
    TokenUsage,
)


@dataclass(frozen=True)
class MockLLMResponse:
    text: str
    model: str = "mock-raha-v1"
    usage: TokenUsage = TokenUsage(input_tokens=10, output_tokens=5, total_tokens=15)


class DeterministicMockProvider(LLMProvider):
    """Returns queued synthetic JSON responses in a deterministic order."""

    def __init__(self, responses: list[MockLLMResponse]) -> None:
        self._responses: Deque[MockLLMResponse] = deque(responses)
        self.requests: list[tuple[str, str]] = []

    def generate_structured(
        self, *, instructions: str, input_text: str, response_model: type[OutputModel]
    ) -> StructuredLLMResult[OutputModel]:
        self.requests.append((instructions, input_text))
        if not self._responses:
            raise LLMInvalidResponseError(
                "Mock provider has no remaining synthetic response."
            )
        response = self._responses.popleft()
        try:
            output = response_model.model_validate(json.loads(response.text))
        except (json.JSONDecodeError, ValidationError):
            raise LLMInvalidResponseError(
                "Mock output failed JSON/schema validation."
            ) from None
        return StructuredLLMResult(
            output=output, model=response.model, usage=response.usage
        )
