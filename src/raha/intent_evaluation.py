"""Offline evaluation helpers for synthetic intent-understanding fixtures."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from .intent_understanding import IntentUnderstanding, IntentUnderstandingEngine


class IntentEvaluationCase(BaseModel):
    model_config = ConfigDict(frozen=True)
    case_id: str = Field(pattern=r"^intent-\d{2}$")
    request_text: str = Field(min_length=1)
    expected: IntentUnderstanding


@dataclass(frozen=True)
class EvaluationResult:
    case_id: str
    passed: bool
    expected: IntentUnderstanding
    actual: IntentUnderstanding
    model: str


def load_cases(path: Path) -> tuple[IntentEvaluationCase, ...]:
    """Load a researcher-authored synthetic oracle; never call a provider."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    return tuple(IntentEvaluationCase.model_validate(item) for item in raw)


def evaluate(
    engine: IntentUnderstandingEngine, cases: tuple[IntentEvaluationCase, ...]
) -> tuple[EvaluationResult, ...]:
    """Run a supplied engine and retain per-case results for future experiments."""
    results = []
    for case in cases:
        response = engine.understand(case.request_text)
        results.append(
            EvaluationResult(
                case_id=case.case_id,
                passed=response.output == case.expected,
                expected=case.expected,
                actual=response.output,
                model=response.model,
            )
        )
    return tuple(results)


def summary(results: tuple[EvaluationResult, ...]) -> dict[str, int]:
    return {
        "total": len(results),
        "passed": sum(result.passed for result in results),
        "failed": sum(not result.passed for result in results),
    }
