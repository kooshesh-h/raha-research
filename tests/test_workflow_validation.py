"""Adversarial, offline tests for independent workflow validation."""

from raha.intent_understanding import IntentUnderstanding
from raha.service_catalog import build_ecommerce_catalog
from raha.workflow_models import (
    MissingWorkflowInput,
    WorkflowBinding,
    WorkflowCondition,
    WorkflowGraph,
    WorkflowNode,
)
from raha.workflow_validation import IndependentWorkflowValidator


def _understanding():
    return IntentUnderstanding.model_validate(
        {
            "disposition": "multi_intent",
            "goals": [
                {
                    "intent": "check return eligibility",
                    "entities": [{"name": "order_id", "value": "ORD-1"}],
                },
                {
                    "intent": "create return request",
                    "entities": [{"name": "order_id", "value": "ORD-1"}],
                },
            ],
        }
    )


def _valid_graph():
    return WorkflowGraph(
        nodes=(
            WorkflowNode(
                node_id="goal-0-check-return-eligibility",
                goal_index=0,
                service_id="check-return-eligibility",
                input_bindings=(
                    WorkflowBinding(
                        target_input="order_id",
                        source_kind="goal_entity",
                        source="order_id",
                    ),
                ),
            ),
            WorkflowNode(
                node_id="goal-1-create-return-request",
                goal_index=1,
                service_id="create-return-request",
                input_bindings=(
                    WorkflowBinding(
                        target_input="order_id",
                        source_kind="goal_entity",
                        source="order_id",
                    ),
                ),
                depends_on=("goal-0-check-return-eligibility",),
                condition=WorkflowCondition(
                    source_node_id="goal-0-check-return-eligibility",
                    output_field="eligible",
                ),
            ),
        )
    )


def test_independent_validator_accepts_complete_authorized_graph():
    result = IndependentWorkflowValidator(build_ecommerce_catalog()).validate(
        _valid_graph(),
        permissions={"return.evaluate", "return.create"},
        understanding=_understanding(),
    )
    assert result.valid and result.issues == ()


def test_independent_validator_rejects_tampered_bindings_and_branch():
    graph = _valid_graph().model_copy(
        update={
            "nodes": (
                _valid_graph().nodes[0],
                _valid_graph()
                .nodes[1]
                .model_copy(
                    update={
                        "input_bindings": (
                            WorkflowBinding(
                                target_input="not_an_input",
                                source_kind="goal_entity",
                                source="invented",
                            ),
                        ),
                        "condition": WorkflowCondition(
                            source_node_id="goal-0-check-return-eligibility",
                            output_field="reason",
                        ),
                    }
                ),
            )
        }
    )
    codes = {
        issue.code
        for issue in IndependentWorkflowValidator(build_ecommerce_catalog())
        .validate(
            graph,
            permissions={"return.evaluate", "return.create"},
            understanding=_understanding(),
        )
        .issues
    }
    assert {"invalid_binding", "missing_binding", "invalid_condition"}.issubset(codes)


def test_independent_validator_rejects_incomplete_unauthorized_and_goal_tampering():
    graph = WorkflowGraph(
        nodes=(
            WorkflowNode(
                node_id="goal-0-cancel-order",
                goal_index=0,
                service_id="cancel-order",
                input_bindings=(
                    WorkflowBinding(
                        target_input="order_id",
                        source_kind="goal_entity",
                        source="wrong_entity",
                    ),
                ),
            ),
        ),
        missing_inputs=(
            MissingWorkflowInput(
                node_id="goal-0-cancel-order", input_name="order_id", reason="tampered"
            ),
        ),
        unmet_goals=(1,),
    )
    codes = {
        issue.code
        for issue in IndependentWorkflowValidator(build_ecommerce_catalog())
        .validate(graph, understanding=_understanding())
        .issues
    }
    assert {"unauthorized_service", "invalid_binding", "incomplete_workflow"}.issubset(
        codes
    )


def test_independent_validator_rejects_duplicate_nodes_unknown_dependency_and_cycle():
    node = WorkflowNode(
        node_id="goal-0-get-order",
        goal_index=0,
        service_id="get-order",
        depends_on=("goal-9-missing", "goal-0-get-order"),
    )
    graph = WorkflowGraph(nodes=(node, node))
    codes = {
        issue.code
        for issue in IndependentWorkflowValidator(build_ecommerce_catalog())
        .validate(graph, permissions={"order.read"})
        .issues
    }
    assert {
        "duplicate_node",
        "missing_binding",
        "unknown_dependency",
        "cycle",
    }.issubset(codes)
