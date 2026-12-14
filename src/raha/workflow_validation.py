"""Independent, local-only validation of descriptive workflow graphs.

This module deliberately imports graph data and trusted metadata, but never the
synthesizer, provider, or mock-service handlers.
"""

from __future__ import annotations

from collections.abc import Iterable

from .intent_understanding import IntentUnderstanding
from .service_catalog import TrustedServiceCatalog
from .workflow_models import (
    WorkflowGraph,
    WorkflowNode,
    WorkflowValidationIssue,
    WorkflowValidationResult,
)


class IndependentWorkflowValidator:
    """Reject tampered, incomplete, unauthorized, or invalid planning graphs."""

    def __init__(self, catalog: TrustedServiceCatalog) -> None:
        self._catalog = catalog

    def validate(
        self,
        graph: WorkflowGraph,
        *,
        permissions: Iterable[str] = (),
        understanding: IntentUnderstanding | None = None,
    ) -> WorkflowValidationResult:
        granted = frozenset(permissions)
        issues: list[WorkflowValidationIssue] = []
        node_ids = [node.node_id for node in graph.nodes]
        nodes = {node.node_id: node for node in graph.nodes}
        for node_id in sorted({item for item in node_ids if node_ids.count(item) > 1}):
            self._issue(issues, "duplicate_node", node_id, "Node IDs must be unique.")
        if graph.missing_inputs:
            for item in graph.missing_inputs:
                self._issue(
                    issues,
                    "incomplete_workflow",
                    item.node_id,
                    f"Missing input: {item.input_name}",
                )
        if graph.unmet_goals:
            for goal_index in graph.unmet_goals:
                self._issue(
                    issues, "incomplete_workflow", "graph", f"Unmet goal: {goal_index}"
                )
        for node in graph.nodes:
            self._validate_node(node, nodes, granted, understanding, issues)
        if self._has_cycle(nodes):
            self._issue(
                issues, "cycle", "graph", "Workflow dependencies contain a cycle."
            )
        if understanding is not None:
            self._validate_goal_coverage(graph, understanding, issues)
        return WorkflowValidationResult(valid=not issues, issues=tuple(issues))

    def _validate_node(
        self,
        node: WorkflowNode,
        nodes: dict[str, WorkflowNode],
        granted: frozenset[str],
        understanding: IntentUnderstanding | None,
        issues: list[WorkflowValidationIssue],
    ) -> None:
        service = self._catalog.get(node.service_id)
        if service is None:
            self._issue(issues, "unknown_service", node.node_id, node.service_id)
            return
        if not set(service.required_permissions).issubset(granted):
            self._issue(issues, "unauthorized_service", node.node_id, node.service_id)
        properties = service.input_schema.get("properties", {})
        bindings_by_target: dict[str, object] = {}
        for binding in node.input_bindings:
            if (
                binding.target_input not in properties
                or binding.target_input in bindings_by_target
            ):
                self._issue(
                    issues, "invalid_binding", node.node_id, binding.target_input
                )
            bindings_by_target[binding.target_input] = binding
            if binding.source_kind == "goal_entity":
                if binding.source_node_id is not None:
                    self._issue(
                        issues,
                        "invalid_binding",
                        node.node_id,
                        "goal_entity cannot name a source node",
                    )
                elif understanding is not None and not self._has_goal_entity(
                    understanding, node.goal_index, binding.source
                ):
                    self._issue(
                        issues,
                        "invalid_binding",
                        node.node_id,
                        f"Unknown goal entity: {binding.source}",
                    )
            else:
                source = nodes.get(binding.source_node_id or "")
                if source is None or binding.source_node_id not in node.depends_on:
                    self._issue(
                        issues,
                        "unknown_dependency",
                        node.node_id,
                        binding.source_node_id or "",
                    )
                else:
                    source_service = self._catalog.get(source.service_id)
                    source_schema = (
                        None
                        if source_service is None
                        else source_service.output_schema.get("properties", {}).get(
                            binding.source
                        )
                    )
                    if source_schema is None or not self._compatible(
                        source_schema, properties.get(binding.target_input)
                    ):
                        self._issue(
                            issues,
                            "schema_incompatible",
                            node.node_id,
                            f"{binding.source}->{binding.target_input}",
                        )
        for name in service.input_schema.get("required", []):
            if name not in bindings_by_target:
                self._issue(issues, "missing_binding", node.node_id, name)
        for dependency in node.depends_on:
            if dependency not in nodes:
                self._issue(issues, "unknown_dependency", node.node_id, dependency)
        self._validate_condition(node, nodes, service.preconditions, issues)

    def _validate_condition(
        self,
        node: WorkflowNode,
        nodes: dict[str, WorkflowNode],
        preconditions: tuple[str, ...],
        issues: list[WorkflowValidationIssue],
    ) -> None:
        requires_eligibility = "eligible" in " ".join(preconditions).lower()
        condition = node.condition
        if requires_eligibility and condition is None:
            self._issue(
                issues,
                "missing_condition",
                node.node_id,
                "Catalog precondition requires eligibility branch.",
            )
        if condition is None:
            return
        source = nodes.get(condition.source_node_id)
        if source is None or condition.source_node_id not in node.depends_on:
            self._issue(
                issues, "invalid_condition", node.node_id, condition.source_node_id
            )
            return
        source_service = self._catalog.get(source.service_id)
        field = (
            None
            if source_service is None
            else source_service.output_schema.get("properties", {}).get(
                condition.output_field
            )
        )
        if field is None or field.get("type") != "boolean":
            self._issue(
                issues, "invalid_condition", node.node_id, condition.output_field
            )

    @staticmethod
    def _has_goal_entity(
        understanding: IntentUnderstanding, goal_index: int, name: str
    ) -> bool:
        return 0 <= goal_index < len(understanding.goals) and any(
            entity.name == name for entity in understanding.goals[goal_index].entities
        )

    def _validate_goal_coverage(
        self,
        graph: WorkflowGraph,
        understanding: IntentUnderstanding,
        issues: list[WorkflowValidationIssue],
    ) -> None:
        covered = {node.goal_index for node in graph.nodes}
        accounted = covered | set(graph.unmet_goals)
        expected = set(range(len(understanding.goals)))
        if accounted != expected or len(covered) != len(graph.nodes):
            self._issue(
                issues,
                "goal_coverage",
                "graph",
                f"Expected goals {sorted(expected)}, accounted goals {sorted(accounted)}.",
            )

    @staticmethod
    def _compatible(source: dict | None, target: dict | None) -> bool:
        return (
            source is not None
            and target is not None
            and source.get("type") == target.get("type")
        )

    @staticmethod
    def _has_cycle(nodes: dict[str, WorkflowNode]) -> bool:
        seen: set[str] = set()
        active: set[str] = set()

        def visit(node_id: str) -> bool:
            if node_id in active:
                return True
            if node_id in seen:
                return False
            seen.add(node_id)
            active.add(node_id)
            cyclic = any(
                visit(dep) for dep in nodes[node_id].depends_on if dep in nodes
            )
            active.remove(node_id)
            return cyclic

        return any(visit(node_id) for node_id in nodes)

    @staticmethod
    def _issue(
        issues: list[WorkflowValidationIssue], code: str, node_id: str, detail: str
    ) -> None:
        issues.append(
            WorkflowValidationIssue(code=code, node_id=node_id, detail=detail)
        )


# Compatibility name retained for Phase 2.5 callers.
WorkflowValidator = IndependentWorkflowValidator
