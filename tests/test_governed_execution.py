"""End-to-end offline tests for the Phase 6 governed mock executor."""

from __future__ import annotations

from raha.diec import DIECIssuer, fingerprint, immutable_projection
from raha.diec_models import ActorBinding, ApprovalRecord, EvidenceRef
from raha.governed_execution import GovernedMockExecutor
from raha.human_approval import SimulatedApprovalEngine
from raha.intent_understanding import (
    Entity,
    IntentGoal,
    IntentUnderstanding,
    RequestDisposition,
)
from raha.mock_services import EcommerceMockServices
from raha.risk_policy import trusted_catalog_fingerprint
from raha.service_catalog import build_ecommerce_catalog
from raha.workflow_models import (
    WorkflowBinding,
    WorkflowGraph,
    WorkflowNode,
    WorkflowValidationResult,
)


def _ref(name: str) -> EvidenceRef:
    return EvidenceRef(
        identifier=name, version="1.0.0", fingerprint=fingerprint({"name": name})
    )


def _case(service_id: str, *, order_id: str = "ORD-001"):
    catalog = build_ecommerce_catalog()
    descriptor = catalog.get(service_id)
    node = WorkflowNode(
        node_id=f"goal-0-{service_id}",
        goal_index=0,
        service_id=service_id,
        input_bindings=tuple(
            WorkflowBinding(target_input=name, source_kind="goal_entity", source=name)
            for name in descriptor.input_schema["required"]
        ),
    )
    values = {
        "order_id": order_id,
        "customer_id": "CUST-001",
        "message": "Synthetic notice",
        "return_request_id": "RET-001",
        "shipping_address": {
            "line1": "2 Test Way",
            "city": "Nicosia",
            "postal_code": "1010",
            "country": "CY",
        },
    }
    intent = IntentUnderstanding(
        disposition=RequestDisposition.CLEAR,
        goals=(
            IntentGoal(
                intent="synthetic governed test",
                entities=tuple(
                    Entity(name=name, value=str(values[name]))
                    for name in descriptor.input_schema["required"]
                ),
            ),
        ),
    )
    actor = ActorBinding(
        subject_id="synthetic-requester",
        authentication_context=_ref("auth"),
        permission_snapshot=_ref("permissions"),
        granted_permissions=descriptor.required_permissions,
    )
    graph = WorkflowGraph(nodes=(node,))
    validation = WorkflowValidationResult(valid=True)
    contract = DIECIssuer(catalog).issue(
        contract_id=f"governed-{service_id}",
        nonce=("0" * 16) + service_id,
        issued_at="2026-12-13T12:00:00Z",
        expires_at="2026-12-13T13:00:00Z",
        intent=intent,
        actor=actor,
        graph=graph,
        workflow_result=validation,
        normalized_inputs={
            (node.node_id, name): values[name]
            for name in descriptor.input_schema["required"]
        },
        catalog_snapshot=EvidenceRef(
            identifier="catalog",
            version="1.0.0",
            fingerprint=trusted_catalog_fingerprint(catalog),
        ),
    )
    return catalog, intent, graph, validation, contract


def _approved(contract):
    # The Phase 6 gate treats legacy DIEC approval records as integrity evidence;
    # simulated approval is checked separately and independently.
    record = ApprovalRecord(
        approver_id="synthetic-reviewer",
        role="reviewer",
        approved_at="2026-12-13T12:01:00Z",
        approved_fingerprint="0" * 64,
    )
    candidate = contract.model_copy(
        update={"status": "approved", "approvals": (record,)}
    )
    bound = fingerprint(immutable_projection(candidate))
    return candidate.model_copy(
        update={
            "approvals": (record.model_copy(update={"approved_fingerprint": bound}),),
            "integrity": candidate.integrity.model_copy(
                update={"content_fingerprint": bound}
            ),
        }
    )


def test_allow_executes_only_synthetic_mock_and_records_actual_change() -> None:
    catalog, intent, graph, validation, contract = _case("get-order")
    services = EcommerceMockServices(catalog)
    gate = GovernedMockExecutor(catalog=catalog, services=services)
    result = gate.execute(
        contract=contract,
        intent=intent,
        workflow=graph,
        workflow_result=validation,
        now="2026-12-13T12:30:00Z",
        valid_permission_snapshots=(contract.actor.permission_snapshot.fingerprint,),
    )
    assert result.decision == "EXECUTED" and result.policy_decision == "ALLOW"
    assert (
        result.steps[0].output["order"]["id"] == "ORD-001"
        and result.state_changes == ()
    )
    replay = gate.execute(
        contract=contract,
        intent=intent,
        workflow=graph,
        workflow_result=validation,
        now="2026-12-13T12:31:00Z",
        valid_permission_snapshots=(contract.actor.permission_snapshot.fingerprint,),
    )
    assert replay.reason == "contract_replay_detected"


def test_approval_is_required_and_state_change_is_recorded() -> None:
    catalog, intent, graph, validation, pending = _case("cancel-order")
    contract = _approved(pending)
    services = EcommerceMockServices(catalog)
    approvals = SimulatedApprovalEngine({"synthetic-reviewer": ("reviewer",)})
    summary = approvals.summarize(
        contract,
        now="2026-12-13T12:20:00Z",
        trusted_catalog=catalog,
        valid_permission_snapshots=(contract.actor.permission_snapshot.fingerprint,),
    )
    evidence = approvals.decide(
        summary,
        evidence_id="governed-approval",
        decision="APPROVE",
        approver_id="synthetic-reviewer",
        role="reviewer",
        decided_at="2026-12-13T12:21:00Z",
    )
    gate = GovernedMockExecutor(
        catalog=catalog, services=services, approval_engine=approvals
    )
    missing = gate.execute(
        contract=contract,
        intent=intent,
        workflow=graph,
        workflow_result=validation,
        now="2026-12-13T12:30:00Z",
        valid_permission_snapshots=(contract.actor.permission_snapshot.fingerprint,),
    )
    assert missing.reason == "matching_approval_required"
    result = gate.execute(
        contract=contract,
        intent=intent,
        workflow=graph,
        workflow_result=validation,
        now="2026-12-13T12:30:00Z",
        valid_permission_snapshots=(contract.actor.permission_snapshot.fingerprint,),
        approval=evidence,
    )
    assert (
        result.decision == "EXECUTED"
        and result.state_changes[0].collection == "orders"
        and result.state_changes[0].before["ORD-001"]["status"] == "paid"
        and services.orders["ORD-001"]["status"] == "cancelled"
    )


def test_deny_unresolved_material_change_and_runtime_failure_are_fail_closed() -> None:
    catalog, intent, graph, validation, pending = _case("issue-refund")
    contract = _approved(pending)
    services = EcommerceMockServices(catalog)
    gate = GovernedMockExecutor(catalog=catalog, services=services)
    denied = gate.execute(
        contract=contract,
        intent=intent,
        workflow=graph,
        workflow_result=validation,
        now="2026-12-13T12:30:00Z",
        valid_permission_snapshots=(contract.actor.permission_snapshot.fingerprint,),
    )
    assert denied.reason == "policy_denied" and not services.transactions
    catalog, intent, graph, validation, contract = _case(
        "get-order", order_id="ORD-404"
    )
    runtime = GovernedMockExecutor(
        catalog=catalog, services=EcommerceMockServices(catalog)
    ).execute(
        contract=contract,
        intent=intent,
        workflow=graph,
        workflow_result=validation,
        now="2026-12-13T12:30:00Z",
        valid_permission_snapshots=(contract.actor.permission_snapshot.fingerprint,),
    )
    assert (
        runtime.decision == "PARTIAL_FAILURE"
        and runtime.reason == "runtime_order_missing"
    )
    changed = contract.model_copy(
        update={
            "inputs": (
                contract.inputs[0].model_copy(
                    update={
                        "value": "ORD-001",
                        "value_fingerprint": fingerprint("ORD-001"),
                    }
                ),
            )
        }
    )
    assert (
        GovernedMockExecutor(catalog=catalog, services=EcommerceMockServices(catalog))
        .execute(
            contract=changed,
            intent=intent,
            workflow=graph,
            workflow_result=validation,
            now="2026-12-13T12:30:00Z",
            valid_permission_snapshots=(
                contract.actor.permission_snapshot.fingerprint,
            ),
        )
        .reason
        == "contract_fingerprint_mismatch"
    )
