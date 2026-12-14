"""Synthetic offline evaluation fixtures for deterministic service selection."""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from .intent_understanding import IntentUnderstanding
from .service_selection import DynamicServiceSelector, ServiceSelectionResult


class ServiceSelectionEvaluationCase(BaseModel):
    model_config = ConfigDict(frozen=True)
    case_id: str = Field(pattern=r"^selection-\d{2}$")
    understanding: IntentUnderstanding
    permissions: tuple[str, ...] = ()
    requested_service_ids: tuple[str, ...] = ()
    expected_candidate_ids: tuple[tuple[str, ...], ...]
    expected_missing_capabilities: tuple[str | None, ...]
    expected_rejections: tuple[tuple[str, str], ...] = ()


def load_cases(path: Path) -> tuple[ServiceSelectionEvaluationCase, ...]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return tuple(ServiceSelectionEvaluationCase.model_validate(item) for item in raw)


def evaluate(
    selector: DynamicServiceSelector, cases: tuple[ServiceSelectionEvaluationCase, ...]
) -> tuple[tuple[str, bool, ServiceSelectionResult], ...]:
    results = []
    for case in cases:
        actual = selector.select(
            case.understanding,
            permissions=case.permissions,
            requested_service_ids=case.requested_service_ids,
        )
        candidate_ids = tuple(
            tuple(c.service.service_id for c in goal.candidates)
            for goal in actual.selections
        )
        missing = tuple(goal.missing_capability for goal in actual.selections)
        rejections = tuple(
            (item.service_id, item.reason) for item in actual.rejected_services
        )
        passed = (
            candidate_ids == case.expected_candidate_ids
            and missing == case.expected_missing_capabilities
            and rejections == case.expected_rejections
        )
        results.append((case.case_id, passed, actual))
    return tuple(results)


def summary(
    results: tuple[tuple[str, bool, ServiceSelectionResult], ...],
) -> dict[str, int]:
    return {
        "total": len(results),
        "passed": sum(passed for _, passed, _ in results),
        "failed": sum(not passed for _, passed, _ in results),
    }
