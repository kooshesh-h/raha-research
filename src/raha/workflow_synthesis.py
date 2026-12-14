"""Metadata-derived, execution-neutral workflow graph synthesis.

This phase plans only.  It neither invokes descriptors nor grants authority to
invoke them.  The LLM boundary is limited to the existing intent engine.
"""

from __future__ import annotations

from collections.abc import Iterable

from pydantic import BaseModel, ConfigDict

from .intent_understanding import IntentUnderstanding, IntentUnderstandingEngine
from .llm_provider import StructuredLLMResult
from .service_catalog import TrustedServiceCatalog
from .service_selection import DynamicServiceSelector, ServiceSelectionResult
from .workflow_models import (
    MissingWorkflowInput,
    WorkflowBinding,
    WorkflowCondition,
    WorkflowGraph,
    WorkflowNode,
    WorkflowValidationResult,
)
from .workflow_validation import IndependentWorkflowValidator, WorkflowValidator


class WorkflowSynthesisResult(BaseModel):
    model_config = ConfigDict(frozen=True)
    understanding: IntentUnderstanding
    selection: ServiceSelectionResult
    workflow: WorkflowGraph
    validation: WorkflowValidationResult


class WorkflowSynthesizer:
    """Creates a graph from selected metadata, schema names, and stated entities."""

    def __init__(self, catalog: TrustedServiceCatalog) -> None:
        self._catalog = catalog
        self._selector = DynamicServiceSelector(catalog)
        self._validator = IndependentWorkflowValidator(catalog)

    def synthesize(
        self, understanding: IntentUnderstanding, *, permissions: Iterable[str] = ()
    ) -> WorkflowSynthesisResult:
        permission_set = tuple(permissions)
        selection = self._selector.select(
            understanding, permissions=permission_set, limit_per_goal=1
        )
        nodes: list[WorkflowNode] = []
        missing: list[MissingWorkflowInput] = []
        unmet: list[int] = []
        for index, picked in enumerate(selection.selections):
            if not picked.candidates:
                unmet.append(index)
                continue
            service = picked.candidates[0].service
            node_id = f"goal-{index}-{service.service_id}"
            goal_values = {entity.name: entity.value for entity in picked.goal.entities}
            bindings: list[WorkflowBinding] = []
            dependencies: list[str] = []
            for required in service.input_schema.get("required", []):
                if required in goal_values:
                    bindings.append(
                        WorkflowBinding(
                            target_input=required,
                            source_kind="goal_entity",
                            source=required,
                        )
                    )
                    continue
                source = self._find_output(required, nodes)
                if source:
                    source_node, field = source
                    bindings.append(
                        WorkflowBinding(
                            target_input=required,
                            source_kind="node_output",
                            source=field,
                            source_node_id=source_node.node_id,
                        )
                    )
                    dependencies.append(source_node.node_id)
                else:
                    missing.append(
                        MissingWorkflowInput(
                            node_id=node_id,
                            input_name=required,
                            reason="No stated entity or schema-compatible prior output.",
                        )
                    )
            condition = self._derive_condition(service.preconditions, nodes)
            if condition and condition.source_node_id not in dependencies:
                dependencies.append(condition.source_node_id)
            nodes.append(
                WorkflowNode(
                    node_id=node_id,
                    goal_index=index,
                    service_id=service.service_id,
                    input_bindings=tuple(bindings),
                    depends_on=tuple(dependencies),
                    condition=condition,
                )
            )
        graph = WorkflowGraph(
            nodes=tuple(nodes), missing_inputs=tuple(missing), unmet_goals=tuple(unmet)
        )
        return WorkflowSynthesisResult(
            understanding=understanding,
            selection=selection,
            workflow=graph,
            validation=self._validator.validate(
                graph, permissions=permission_set, understanding=understanding
            ),
        )

    def _find_output(
        self, target: str, nodes: list[WorkflowNode]
    ) -> tuple[WorkflowNode, str] | None:
        for node in reversed(nodes):
            service = self._catalog.get(node.service_id)
            if service and target in service.output_schema.get("properties", {}):
                return node, target
        return None

    def _derive_condition(
        self, preconditions: tuple[str, ...], nodes: list[WorkflowNode]
    ) -> WorkflowCondition | None:
        precondition_text = " ".join(preconditions).lower()
        if "eligible" not in precondition_text:
            return None
        for node in reversed(nodes):
            service = self._catalog.get(node.service_id)
            if (
                service
                and service.output_schema.get("properties", {})
                .get("eligible", {})
                .get("type")
                == "boolean"
            ):
                return WorkflowCondition(
                    source_node_id=node.node_id, output_field="eligible"
                )
        return None


class WorkflowSynthesisEngine:
    """Connects provider-backed intent analysis to local planning only."""

    def __init__(
        self, intent_engine: IntentUnderstandingEngine, synthesizer: WorkflowSynthesizer
    ) -> None:
        self._intent_engine = intent_engine
        self._synthesizer = synthesizer

    def synthesize_request(
        self, request_text: str, *, permissions: Iterable[str] = ()
    ) -> tuple[StructuredLLMResult[IntentUnderstanding], WorkflowSynthesisResult]:
        interpreted = self._intent_engine.understand(request_text)
        return interpreted, self._synthesizer.synthesize(
            interpreted.output, permissions=permissions
        )
