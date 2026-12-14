"""Synthetic offline evaluation support for workflow synthesis."""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from .intent_understanding import IntentUnderstanding
from .workflow_synthesis import WorkflowSynthesizer


class WorkflowEvaluationCase(BaseModel):
    model_config = ConfigDict(frozen=True)
    case_id: str = Field(pattern=r"^workflow-\d{2}$")
    understanding: IntentUnderstanding
    permissions: tuple[str, ...] = ()
    expected_nodes: int = Field(ge=0)
    expected_missing_inputs: int = Field(ge=0)
    expected_unmet_goals: int = Field(ge=0)


def load_cases(path: Path) -> tuple[WorkflowEvaluationCase, ...]:
    return tuple(
        WorkflowEvaluationCase.model_validate(item)
        for item in json.loads(path.read_text(encoding="utf-8"))
    )


def evaluate(
    synthesizer: WorkflowSynthesizer, cases: tuple[WorkflowEvaluationCase, ...]
) -> tuple[tuple[str, bool], ...]:
    results = []
    for case in cases:
        result = synthesizer.synthesize(
            case.understanding, permissions=case.permissions
        )
        graph = result.workflow
        results.append(
            (
                case.case_id,
                len(graph.nodes) == case.expected_nodes
                and len(graph.missing_inputs) == case.expected_missing_inputs
                and len(graph.unmet_goals) == case.expected_unmet_goals,
            )
        )
    return tuple(results)


def summary(results: tuple[tuple[str, bool], ...]) -> dict[str, int]:
    return {
        "total": len(results),
        "passed": sum(passed for _, passed in results),
        "failed": sum(not passed for _, passed in results),
    }
