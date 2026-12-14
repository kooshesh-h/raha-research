"""Regression and boundary tests for the independent Phase 4 policy."""

from __future__ import annotations

from pathlib import Path

import pytest

from raha.diec import DIECIssuer, fingerprint, immutable_projection
from raha.diec_models import ActorBinding, EvidenceRef
from raha.intent_understanding import (
    Entity,
    IntentGoal,
    IntentUnderstanding,
    RequestDisposition,
)
from raha.risk_policy import (
    ALLOW_MAX_SCORE,
    REQUIRE_APPROVAL_MAX_SCORE,
    DeterministicRiskPolicy,
    trusted_catalog_fingerprint,
)
from raha.risk_policy_evaluation import evaluate_synthetic_cases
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
        subject_id="synthetic-researcher",
        authentication_context=_ref("auth"),
        permission_snapshot=_ref("permissions"),
        granted_permissions=permissions,
    )
    nodes = tuple(
        WorkflowNode(
            node_id=f"goal-{i}-{service_id}",
            goal_index=0,
            service_id=service_id,
            input_bindings=tuple(
                WorkflowBinding(
                    target_input=name, source_kind="goal_entity", source=name
                )
                for name in catalog.get(service_id).input_schema["required"]
            ),
        )
        for i, service_id in enumerate(service_ids)
    )
    inputs = {
        (node.node_id, name): _value(name)
        for node in nodes
        for name in catalog.get(node.service_id).input_schema["required"]
    }
    contract = DIECIssuer(catalog).issue(
        contract_id="synthetic-risk-contract",
        nonce="0123456789abcdef",
        issued_at="2026-12-13T12:00:00Z",
        expires_at="2026-12-13T13:00:00Z",
        intent=IntentUnderstanding(
            disposition=RequestDisposition.CLEAR,
            goals=(
                IntentGoal(
                    intent="synthetic policy test",
                    entities=(Entity(name="order_id", value="ORD-0001"),),
                ),
            ),
        ),
        actor=actor,
        graph=WorkflowGraph(nodes=nodes),
        workflow_result=WorkflowValidationResult(valid=True),
        normalized_inputs=inputs,
        catalog_snapshot=EvidenceRef(
            identifier="trusted-synthetic-catalog",
            version="1.0.0",
            fingerprint=trusted_catalog_fingerprint(catalog),
        ),
    )
    return contract, catalog


def _value(name: str):
    return {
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
    }[name]


def _evaluate(contract, catalog):
    return DeterministicRiskPolicy().evaluate(
        contract,
        trusted_catalog=catalog,
        valid_permission_snapshots=(contract.actor.permission_snapshot.fingerprint,),
    )


def test_explicit_synthetic_threshold_boundaries() -> None:
    allow, catalog = _contract("get-order")
    approval, approval_catalog = _contract("cancel-order")
    deny, deny_catalog = _contract("cancel-order", "get-order")
    assert ALLOW_MAX_SCORE == 1 and REQUIRE_APPROVAL_MAX_SCORE == 6
    assert (
        _evaluate(allow, catalog).decision,
        _evaluate(allow, catalog).total_risk_score,
    ) == ("ALLOW", 1)
    assert (
        _evaluate(approval, approval_catalog).decision,
        _evaluate(approval, approval_catalog).total_risk_score,
    ) == ("REQUIRE_APPROVAL", 6)
    assert (
        _evaluate(deny, deny_catalog).decision,
        _evaluate(deny, deny_catalog).total_risk_score,
    ) == ("DENY", 7)


def test_denies_missing_evidence_ambiguity_permissions_and_tampering() -> None:
    contract, catalog = _contract("get-order")
    policy = DeterministicRiskPolicy()
    assert (
        policy.evaluate(contract, trusted_catalog=None, valid_permission_snapshots=())
        .reasons[0]
        .code
        == "missing_trusted_catalog"
    )
    assert (
        policy.evaluate(
            contract, trusted_catalog=catalog, valid_permission_snapshots=()
        )
        .reasons[0]
        .code
        == "permission_evidence_unavailable"
    )
    ambiguous = contract.model_copy(
        update={
            "intent": contract.intent.model_copy(
                update={"unresolved_ambiguities": ("which order",)}
            )
        }
    )
    ambiguous = ambiguous.model_copy(
        update={
            "integrity": ambiguous.integrity.model_copy(
                update={
                    "content_fingerprint": fingerprint(immutable_projection(ambiguous))
                }
            )
        }
    )
    assert _evaluate(ambiguous, catalog).reasons[0].code == "unresolved_ambiguity"
    assert (
        _evaluate(
            contract.model_copy(update={"expires_at": "2026-12-13T14:00:00Z"}), catalog
        )
        .reasons[0]
        .code
        == "invalid_contract_fingerprint"
    )
    no_permission = contract.model_copy(
        update={
            "actor": contract.actor.model_copy(
                update={"granted_permissions": ("other.permission",)}
            )
        }
    )
    no_permission = no_permission.model_copy(
        update={
            "integrity": no_permission.integrity.model_copy(
                update={
                    "content_fingerprint": fingerprint(
                        immutable_projection(no_permission)
                    )
                }
            )
        }
    )
    assert (
        _evaluate(no_permission, catalog).reasons[0].code
        == "missing_required_permission"
    )


def test_decision_is_bound_and_non_authoritative() -> None:
    contract, catalog = _contract("get-order")
    decision = _evaluate(contract, catalog)
    assert decision.contract_fingerprint == contract.integrity.content_fingerprint
    assert decision.policy_version == "phase-4-risk-policy-1.0.0"
    assert decision.execution_authority is False


def test_researcher_authored_synthetic_scenarios_pass() -> None:
    results = evaluate_synthetic_cases(Path("datasets/risk_policy_cases.json"))
    assert len(results) == 5
    assert all(item["passed"] for item in results)
