"""Execution-neutral extraction of user-stated goals and requirements.

This module deliberately has no dependency on the service catalog, discovery,
risk, approval, or execution components.  Its output describes the request;
downstream phases remain responsible for deciding what, if anything, can act.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from .llm_provider import LLMProvider, StructuredLLMResult


class RequestDisposition(StrEnum):
    CLEAR = "clear"
    AMBIGUOUS = "ambiguous"
    UNSUPPORTED = "unsupported"
    MULTI_INTENT = "multi_intent"


class Entity(BaseModel):
    """A value explicitly present in the user's language."""

    model_config = ConfigDict(frozen=True)
    name: str = Field(min_length=1, max_length=80)
    value: str = Field(min_length=1, max_length=500)


class Constraint(BaseModel):
    """A user-stated condition, preference, boundary, or deadline."""

    model_config = ConfigDict(frozen=True)
    description: str = Field(min_length=1, max_length=500)


class IntentGoal(BaseModel):
    """An open-vocabulary goal; ``intent`` is intentionally not an enum."""

    model_config = ConfigDict(frozen=True)
    intent: str = Field(min_length=1, max_length=160)
    entities: tuple[Entity, ...] = ()
    constraints: tuple[Constraint, ...] = ()
    missing_information: tuple[str, ...] = ()


class IntentUnderstanding(BaseModel):
    """Typed, descriptive interpretation of a natural-language request."""

    model_config = ConfigDict(frozen=True)
    disposition: RequestDisposition
    goals: tuple[IntentGoal, ...] = Field(min_length=1, max_length=12)
    ambiguities: tuple[str, ...] = ()
    unsupported_aspects: tuple[str, ...] = ()


INTENT_INSTRUCTIONS = """You extract a faithful, execution-neutral description of a user's request.
Return only the supplied JSON schema. Identify every independently requested goal.
Use concise open-vocabulary intent labels derived from the request; do not select services,
assess risk, decide approvals, promise an action, or invent missing values. Capture explicit
entities and constraints per goal. List information needed to make each goal actionable.
Set disposition to clear for one sufficiently specified goal, ambiguous when the user language
has a material unresolved interpretation, unsupported when an aspect is outside the synthetic
e-commerce research domain, and multi_intent when two or more independent goals occur. A
multi-intent request may also have ambiguities or unsupported aspects."""


class IntentUnderstandingEngine:
    """Thin provider-backed interpreter with no authority beyond structured analysis."""

    def __init__(self, provider: LLMProvider) -> None:
        self._provider = provider

    def understand(self, request_text: str) -> StructuredLLMResult[IntentUnderstanding]:
        if not request_text.strip():
            raise ValueError("request_text must not be empty")
        return self._provider.generate_structured(
            instructions=INTENT_INSTRUCTIONS,
            input_text=request_text,
            response_model=IntentUnderstanding,
        )
