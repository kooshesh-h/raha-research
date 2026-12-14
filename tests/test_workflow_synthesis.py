from pathlib import Path

from raha.intent_understanding import IntentUnderstanding, IntentUnderstandingEngine
from raha.mock_llm_provider import DeterministicMockProvider, MockLLMResponse
from raha.models import RiskMetadata, ServiceDescriptor
from raha.service_catalog import TrustedServiceCatalog, build_ecommerce_catalog
from raha.workflow_evaluation import evaluate, load_cases, summary
from raha.workflow_synthesis import (
    WorkflowBinding,
    WorkflowGraph,
    WorkflowNode,
    WorkflowSynthesisEngine,
    WorkflowSynthesizer,
    WorkflowValidator,
)

CASE_PATH = Path(__file__).parents[1] / "datasets" / "workflow_synthesis_cases.json"


def test_twenty_synthetic_scenarios_are_deterministic():
    cases = load_cases(CASE_PATH)
    results = evaluate(WorkflowSynthesizer(build_ecommerce_catalog()), cases)
    assert [case.case_id for case in cases] == [
        f"workflow-{i:02d}" for i in range(1, 21)
    ]
    assert summary(results) == {"total": 20, "passed": 20, "failed": 0}


def test_branch_is_derived_from_precondition_and_prior_metadata():
    understanding = IntentUnderstanding.model_validate(
        {
            "disposition": "multi_intent",
            "goals": [
                {
                    "intent": "check return eligibility",
                    "entities": [{"name": "order_id", "value": "ORD"}],
                },
                {
                    "intent": "create return request",
                    "entities": [{"name": "order_id", "value": "ORD"}],
                },
            ],
        }
    )
    result = WorkflowSynthesizer(build_ecommerce_catalog()).synthesize(
        understanding, permissions={"return.evaluate", "return.create"}
    )
    assert result.workflow.nodes[1].condition is not None
    assert result.workflow.nodes[1].condition.output_field == "eligible"
    assert result.validation.valid


def test_schema_compatible_prior_output_becomes_a_dependency_binding_without_template():
    def descriptor(service_id, input_schema, output_schema):
        return ServiceDescriptor(
            service_id=service_id,
            name=service_id.title(),
            description="Synthetic schema-derived workflow test service.",
            version="1.0.0",
            endpoint=f"https://mock.local/{service_id}",
            capabilities=("Synthetic",),
            tags=("synthetic",),
            input_schema=input_schema,
            output_schema=output_schema,
            required_permissions=(f"{service_id}.use",),
            preconditions=("Synthetic precondition.",),
            business_effects=("Synthetic result.",),
            data_sensitivity="synthetic-internal",
            reversibility="reversible",
            side_effect_classification="read-only",
            risk=RiskMetadata(
                level="low",
                rationale="Synthetic local test operation.",
                requires_approval=False,
            ),
        )

    catalog = TrustedServiceCatalog(
        (
            descriptor(
                "produce-token",
                {"type": "object", "required": [], "properties": {}},
                {
                    "type": "object",
                    "required": ["token"],
                    "properties": {"token": {"type": "string"}},
                },
            ),
            descriptor(
                "consume-token",
                {
                    "type": "object",
                    "required": ["token"],
                    "properties": {"token": {"type": "string"}},
                },
                {"type": "object", "required": [], "properties": {}},
            ),
        )
    )
    understanding = IntentUnderstanding.model_validate(
        {
            "disposition": "multi_intent",
            "goals": [{"intent": "produce token"}, {"intent": "consume token"}],
        }
    )
    result = WorkflowSynthesizer(catalog).synthesize(
        understanding, permissions={"produce-token.use", "consume-token.use"}
    )
    binding = result.workflow.nodes[1].input_bindings[0]
    assert binding.source_kind == "node_output" and binding.source == "token"
    assert result.workflow.nodes[0].node_id in result.workflow.nodes[1].depends_on
    assert result.validation.valid


def test_validator_independently_rejects_unknown_permission_schema_and_cycle():
    graph = WorkflowGraph(
        nodes=(
            WorkflowNode(
                node_id="goal-0-cancel-order",
                goal_index=0,
                service_id="cancel-order",
                input_bindings=(
                    WorkflowBinding(
                        target_input="order_id",
                        source_kind="node_output",
                        source="order",
                        source_node_id="goal-1-cancel-order",
                    ),
                ),
                depends_on=("goal-1-cancel-order",),
            ),
            WorkflowNode(
                node_id="goal-1-cancel-order",
                goal_index=1,
                service_id="missing-service",
                depends_on=("goal-0-cancel-order",),
            ),
        )
    )
    codes = {
        issue.code
        for issue in WorkflowValidator(build_ecommerce_catalog()).validate(graph).issues
    }
    assert {
        "unknown_service",
        "unauthorized_service",
        "schema_incompatible",
        "cycle",
    }.issubset(codes)


def test_provider_is_used_only_by_intent_engine_and_workflow_never_executes():
    intent = IntentUnderstanding.model_validate(
        {
            "disposition": "clear",
            "goals": [
                {
                    "intent": "cancel order",
                    "entities": [{"name": "order_id", "value": "ORD"}],
                }
            ],
        }
    )
    provider = DeterministicMockProvider([MockLLMResponse(intent.model_dump_json())])
    interpreted, result = WorkflowSynthesisEngine(
        IntentUnderstandingEngine(provider),
        WorkflowSynthesizer(build_ecommerce_catalog()),
    ).synthesize_request("cancel synthetic order", permissions={"order.cancel"})
    assert interpreted.output == intent and len(provider.requests) == 1
    assert result.workflow.nodes[0].service_id == "cancel-order"
    assert build_ecommerce_catalog().get("cancel-order").execution_enabled is False
