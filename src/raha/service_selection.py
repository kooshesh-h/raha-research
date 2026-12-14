"""Deterministic, execution-neutral selection over trusted service metadata."""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from .intent_understanding import IntentGoal, IntentUnderstanding
from .models import ServiceDescriptor
from .service_catalog import TrustedServiceCatalog


class CandidateService(BaseModel):
    """A descriptive candidate, never an authorization or invocation request."""

    model_config = ConfigDict(frozen=True)
    service: ServiceDescriptor
    score: int = Field(ge=1)
    matched_fields: tuple[str, ...] = Field(min_length=1)
    missing_required_inputs: tuple[str, ...] = ()
    rationale: str = Field(min_length=1, max_length=1000)


class ServiceRejection(BaseModel):
    model_config = ConfigDict(frozen=True)
    service_id: str = Field(min_length=1)
    reason: Literal["unknown_service", "unauthorized_service"]


class GoalServiceSelection(BaseModel):
    model_config = ConfigDict(frozen=True)
    goal: IntentGoal
    candidates: tuple[CandidateService, ...] = ()
    missing_capability: str | None = None


class ServiceSelectionResult(BaseModel):
    """Selection results for each interpreted goal, with no workflow semantics."""

    model_config = ConfigDict(frozen=True)
    selections: tuple[GoalServiceSelection, ...] = Field(min_length=1)
    rejected_services: tuple[ServiceRejection, ...] = ()


class DynamicServiceSelector:
    """Ranks only known, authorized catalog descriptions using lexical evidence.

    The scoring source is the catalog metadata itself: names, descriptions,
    capability/tag labels, input/output schemas, preconditions, and effects.
    There is intentionally no intent-to-service lookup table and no invocation.
    """

    def __init__(self, catalog: TrustedServiceCatalog) -> None:
        self._catalog = catalog

    def select(
        self,
        understanding: IntentUnderstanding,
        *,
        permissions: Iterable[str] = (),
        requested_service_ids: Iterable[str] = (),
        limit_per_goal: int = 3,
    ) -> ServiceSelectionResult:
        if limit_per_goal < 1:
            raise ValueError("limit_per_goal must be at least 1")
        granted = frozenset(permissions)
        requested = tuple(requested_service_ids)
        rejections = self._validate_requested_services(requested, granted)
        eligible = tuple(
            service
            for service in self._catalog.list_services()
            if set(service.required_permissions).issubset(granted)
            and (not requested or service.service_id in requested)
        )
        selections = tuple(
            self._select_goal(goal, eligible, limit_per_goal)
            for goal in understanding.goals
        )
        return ServiceSelectionResult(
            selections=selections, rejected_services=rejections
        )

    def _validate_requested_services(
        self, requested: tuple[str, ...], granted: frozenset[str]
    ) -> tuple[ServiceRejection, ...]:
        rejections: list[ServiceRejection] = []
        for service_id in dict.fromkeys(requested):
            service = self._catalog.get(service_id)
            if service is None:
                rejections.append(
                    ServiceRejection(service_id=service_id, reason="unknown_service")
                )
            elif not set(service.required_permissions).issubset(granted):
                rejections.append(
                    ServiceRejection(
                        service_id=service_id, reason="unauthorized_service"
                    )
                )
        return tuple(rejections)

    def _select_goal(
        self, goal: IntentGoal, eligible: tuple[ServiceDescriptor, ...], limit: int
    ) -> GoalServiceSelection:
        query_terms = self._query_terms(self._goal_text(goal))
        candidates = []
        for service in eligible:
            score, matched_fields = self._score(query_terms, service)
            if score:
                candidates.append(
                    CandidateService(
                        service=service,
                        score=score,
                        matched_fields=matched_fields,
                        missing_required_inputs=self._missing_inputs(goal, service),
                        rationale=self._rationale(service, matched_fields),
                    )
                )
        ranked = tuple(
            sorted(candidates, key=lambda item: (-item.score, item.service.service_id))[
                :limit
            ]
        )
        missing = (
            None
            if ranked
            else f"No authorized catalog capability matched goal: {goal.intent}."
        )
        return GoalServiceSelection(
            goal=goal, candidates=ranked, missing_capability=missing
        )

    @staticmethod
    def _goal_text(goal: IntentGoal) -> str:
        return " ".join(
            (
                goal.intent,
                *(entity.name + " " + entity.value for entity in goal.entities),
                *(constraint.description for constraint in goal.constraints),
            )
        )

    @staticmethod
    def _terms(text: str) -> frozenset[str]:
        normalized = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
        return frozenset(re.findall(r"[a-z0-9]+", normalized.lower()))

    @classmethod
    def _query_terms(cls, text: str) -> frozenset[str]:
        """Apply small general-language expansions, never service identifiers."""
        terms = set(cls._terms(text))
        expansions = {"status": ("state",), "track": ("retrieve",)}
        for term in tuple(terms):
            terms.update(expansions.get(term, ()))
        return frozenset(terms)

    def _score(
        self, query_terms: frozenset[str], service: ServiceDescriptor
    ) -> tuple[int, tuple[str, ...]]:
        fields: tuple[tuple[str, str, int], ...] = (
            ("name", service.name + " " + service.service_id, 5),
            ("description", service.description, 3),
            ("capabilities", " ".join(service.capabilities + service.tags), 3),
            ("input_schema", self._flatten(service.input_schema), 2),
            ("output_schema", self._flatten(service.output_schema), 1),
            ("preconditions", " ".join(service.preconditions), 2),
            ("business_effects", " ".join(service.business_effects), 2),
        )
        score = 0
        matched = []
        for name, text, weight in fields:
            if query_terms & self._terms(text):
                score += weight * len(query_terms & self._terms(text))
                matched.append(name)
        return score, tuple(matched)

    @staticmethod
    def _flatten(value: Any) -> str:
        if isinstance(value, dict):
            return " ".join(
                str(key) + " " + DynamicServiceSelector._flatten(item)
                for key, item in value.items()
            )
        if isinstance(value, list):
            return " ".join(DynamicServiceSelector._flatten(item) for item in value)
        return str(value)

    @staticmethod
    def _missing_inputs(
        goal: IntentGoal, service: ServiceDescriptor
    ) -> tuple[str, ...]:
        required = service.input_schema.get("required", [])
        provided = {entity.name.lower() for entity in goal.entities}
        return tuple(name for name in required if name.lower() not in provided)

    @staticmethod
    def _rationale(service: ServiceDescriptor, matched_fields: tuple[str, ...]) -> str:
        fields = ", ".join(matched_fields)
        return f"Matched trusted catalog {fields}; requires permissions: {', '.join(service.required_permissions)}."
