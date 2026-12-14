"""Immutable, execution-neutral workflow planning data structures."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class WorkflowBinding(BaseModel):
    model_config = ConfigDict(frozen=True)
    target_input: str = Field(min_length=1)
    source_kind: Literal["goal_entity", "node_output"]
    source: str = Field(min_length=1)
    source_node_id: str | None = None


class WorkflowCondition(BaseModel):
    model_config = ConfigDict(frozen=True)
    source_node_id: str
    output_field: str
    operator: Literal["equals"] = "equals"
    expected_value: bool = True


class WorkflowNode(BaseModel):
    model_config = ConfigDict(frozen=True)
    node_id: str = Field(pattern=r"^goal-\d+-[a-z][a-z0-9-]{2,63}$")
    goal_index: int = Field(ge=0)
    service_id: str
    input_bindings: tuple[WorkflowBinding, ...] = ()
    depends_on: tuple[str, ...] = ()
    condition: WorkflowCondition | None = None


class MissingWorkflowInput(BaseModel):
    model_config = ConfigDict(frozen=True)
    node_id: str
    input_name: str
    reason: str


class WorkflowGraph(BaseModel):
    """A descriptive DAG; it is not an executable contract."""

    model_config = ConfigDict(frozen=True)
    nodes: tuple[WorkflowNode, ...] = ()
    missing_inputs: tuple[MissingWorkflowInput, ...] = ()
    unmet_goals: tuple[int, ...] = ()


class WorkflowValidationIssue(BaseModel):
    model_config = ConfigDict(frozen=True)
    code: Literal[
        "unknown_service",
        "unauthorized_service",
        "unknown_dependency",
        "schema_incompatible",
        "missing_binding",
        "cycle",
        "duplicate_node",
        "invalid_binding",
        "invalid_condition",
        "missing_condition",
        "incomplete_workflow",
        "goal_coverage",
    ]
    node_id: str
    detail: str


class WorkflowValidationResult(BaseModel):
    model_config = ConfigDict(frozen=True)
    valid: bool
    issues: tuple[WorkflowValidationIssue, ...] = ()
