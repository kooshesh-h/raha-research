"""Offline regression tests for Phase 5 simulated human approval."""

from __future__ import annotations

import pytest

from raha.diec import DIECIssuer, fingerprint, immutable_projection
from raha.diec_models import ActorBinding, EvidenceRef
from raha.human_approval import SimulatedApprovalEngine
from raha.intent_understanding import (
    Entity,
    IntentGoal,
    IntentUnderstanding,
    RequestDisposition,
)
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


def _contract(*service_ids: str):
    catalog = build_ecommerce_catalog()
    permissions = tuple(
        permission
        for service_id in service_ids
        for permission in catalog.get(service_id).required_permissions
    )
    actor = ActorBinding(
        subject_id="synthetic-requester",
        authentication_context=_ref("auth"),
        permission_snapshot=_ref("permissions"),
        granted_permissions=permissions,
    )
    nodes = tuple(
        WorkflowNode(
            node_id=f"goal-{index}-{service_id}",
            goal_index=0,
            service_id=service_id,
            input_bindings=tuple(
                WorkflowBinding(
                    target_input=name, source_kind="goal_entity", source=name
                )
                for name in catalog.get(service_id).input_schema["required"]
            ),
        )
        for index, service_id in enumerate(service_ids)
    )
    values = {
        "order_id": "ORD-0001",
        "customer_id": "CUS-0001",
        "return_request_id": "RET-0001",
        "message": "Synthetic",
        "shipping_address": {
            "line1": "1 Test Way",
            "city": "Testville",
            "postal_code": "00001",
            "country": "ZZ",
        },
    }
    inputs = {
        (node.node_id, name): values[name]
        for node in nodes
        for name in catalog.get(node.service_id).input_schema["required"]
    }
    contract = DIECIssuer(catalog).issue(
        contract_id="approval-contract",
        nonce="0123456789abcdef",
        issued_at="2026-12-13T12:00:00Z",
        expires_at="2026-12-13T13:00:00Z",
        intent=IntentUnderstanding(
            disposition=RequestDisposition.CLEAR,
            goals=(
                IntentGoal(
                    intent="synthetic approval test",
                    entities=(Entity(name="order_id", value="ORD-0001"),),
                ),
            ),
        ),
        actor=actor,
        graph=WorkflowGraph(nodes=nodes),
        workflow_result=WorkflowValidationResult(valid=True),
        normalized_inputs=inputs,
        catalog_snapshot=EvidenceRef(
            identifier="catalog",
            version="1.0.0",
            fingerprint=trusted_catalog_fingerprint(catalog),
        ),
    )
    return contract, catalog


def _summary():
    contract, catalog = _contract("cancel-order")
    engine = SimulatedApprovalEngine({"synthetic-reviewer": ("reviewer",)})
    return (
        engine,
        contract,
        catalog,
        engine.summarize(
            contract,
            now="2026-12-13T12:30:00Z",
            trusted_catalog=catalog,
            valid_permission_snapshots=(
                contract.actor.permission_snapshot.fingerprint,
            ),
        ),
    )


def test_summary_uses_validated_diec_content_and_approval_stays_non_authoritative() -> (
    None
):
    engine, contract, catalog, summary = _summary()
    assert summary.contract_fingerprint == contract.integrity.content_fingerprint
    assert summary.actions[0].service_id == "cancel-order"
    assert summary.inputs == contract.inputs and summary.execution_authority is False
    evidence = engine.decide(
        summary,
        evidence_id="approval-1",
        decision="APPROVE",
        approver_id="synthetic-reviewer",
        role="reviewer",
        decided_at="2026-12-13T12:31:00Z",
    )
    check = engine.verify(
        evidence,
        contract,
        now="2026-12-13T12:32:00Z",
        trusted_catalog=catalog,
        valid_permission_snapshots=(contract.actor.permission_snapshot.fingerprint,),
    )
    assert check.accepted and check.execution_authority is False
    assert (
        engine.verify(
            evidence,
            contract,
            now="2026-12-13T12:32:00Z",
            trusted_catalog=catalog,
            valid_permission_snapshots=(
                contract.actor.permission_snapshot.fingerprint,
            ),
        ).reason
        == "replayed_approval_evidence"
    )


def test_rejection_modification_unauthorized_stale_and_replay_are_rejected() -> None:
    engine, contract, catalog, summary = _summary()
    rejected = engine.decide(
        summary,
        evidence_id="reject-1",
        decision="REJECT",
        approver_id="synthetic-reviewer",
        role="reviewer",
        decided_at="2026-12-13T12:31:00Z",
    )
    assert (
        engine.verify(
            rejected,
            contract,
            now="2026-12-13T12:32:00Z",
            trusted_catalog=catalog,
            valid_permission_snapshots=(
                contract.actor.permission_snapshot.fingerprint,
            ),
        ).reason
        == "simulated_reject"
    )
    modified = engine.decide(
        summary,
        evidence_id="modify-1",
        decision="MODIFY",
        approver_id="synthetic-reviewer",
        role="reviewer",
        decided_at="2026-12-13T12:31:00Z",
        modification_request="Use a different synthetic order.",
    )
    assert (
        engine.verify(
            modified,
            contract,
            now="2026-12-13T12:32:00Z",
            trusted_catalog=catalog,
            valid_permission_snapshots=(
                contract.actor.permission_snapshot.fingerprint,
            ),
        ).reason
        == "simulated_modify"
    )
    with pytest.raises(ValueError, match="unauthorized_approver"):
        engine.decide(
            summary,
            evidence_id="bad",
            decision="APPROVE",
            approver_id="other",
            role="reviewer",
            decided_at="2026-12-13T12:31:00Z",
        )
    with pytest.raises(ValueError, match="replayed"):
        engine.decide(
            summary,
            evidence_id="reject-1",
            decision="APPROVE",
            approver_id="synthetic-reviewer",
            role="reviewer",
            decided_at="2026-12-13T12:31:00Z",
        )
    with pytest.raises(ValueError, match="stale"):
        engine.decide(
            summary,
            evidence_id="late",
            decision="APPROVE",
            approver_id="synthetic-reviewer",
            role="reviewer",
            decided_at="2026-12-13T13:00:00Z",
        )


def test_material_change_and_deny_require_fresh_review_and_cannot_be_overridden() -> (
    None
):
    engine, contract, catalog, summary = _summary()
    evidence = engine.decide(
        summary,
        evidence_id="change-1",
        decision="APPROVE",
        approver_id="synthetic-reviewer",
        role="reviewer",
        decided_at="2026-12-13T12:31:00Z",
    )
    changed = contract.model_copy(
        update={
            "inputs": (
                contract.inputs[0].model_copy(
                    update={
                        "value": "ORD-9999",
                        "value_fingerprint": fingerprint("ORD-9999"),
                    }
                ),
            )
        }
    )
    changed = changed.model_copy(
        update={
            "integrity": changed.integrity.model_copy(
                update={
                    "content_fingerprint": fingerprint(immutable_projection(changed))
                }
            )
        }
    )
    assert (
        engine.verify(
            evidence,
            changed,
            now="2026-12-13T12:32:00Z",
            trusted_catalog=catalog,
            valid_permission_snapshots=(changed.actor.permission_snapshot.fingerprint,),
        ).reason
        == "approval_binding_mismatch"
    )
    denied, denied_catalog = _contract("cancel-order", "get-order")
    with pytest.raises(ValueError, match="policy_denied"):
        engine.summarize(
            denied,
            now="2026-12-13T12:30:00Z",
            trusted_catalog=denied_catalog,
            valid_permission_snapshots=(denied.actor.permission_snapshot.fingerprint,),
        )
