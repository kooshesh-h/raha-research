"""Adversarial tests for the local, non-executing DIEC research prototype."""

from __future__ import annotations

import json

import pytest

from raha.diec import (
    ContractRejected,
    DIECIssuer,
    IndependentDIECValidator,
    canonical_json,
    fingerprint,
    material_change,
)
from raha.diec_models import ActorBinding, EvidenceRef
from raha.intent_understanding import (
    Entity,
    IntentGoal,
    IntentUnderstanding,
    RequestDisposition,
)
from raha.service_catalog import build_ecommerce_catalog
from raha.workflow_models import (
    WorkflowBinding,
    WorkflowGraph,
    WorkflowNode,
    WorkflowValidationResult,
)

NOW = "2026-12-13T12:00:00Z"
LATER = "2026-12-13T13:00:00Z"


def _ref(name: str) -> EvidenceRef:
    return EvidenceRef(
        identifier=name, version="1.0.0", fingerprint=fingerprint({"name": name})
    )


def _contract():
    catalog = build_ecommerce_catalog()
    actor = ActorBinding(
        subject_id="synthetic-researcher",
        authentication_context=_ref("synthetic-auth"),
        permission_snapshot=_ref("synthetic-permissions"),
        granted_permissions=("order.read",),
    )
    understanding = IntentUnderstanding(
        disposition=RequestDisposition.CLEAR,
        goals=(
            IntentGoal(
                intent="look up order",
                entities=(Entity(name="order_id", value="ORD-0001"),),
            ),
        ),
    )
    graph = WorkflowGraph(
        nodes=(
            WorkflowNode(
                node_id="goal-0-get-order",
                goal_index=0,
                service_id="get-order",
                input_bindings=(
                    WorkflowBinding(
                        target_input="order_id",
                        source_kind="goal_entity",
                        source="order_id",
                    ),
                ),
            ),
        )
    )
    contract = DIECIssuer(catalog).issue(
        contract_id="diec-synthetic-1",
        nonce="0123456789abcdef",
        issued_at=NOW,
        expires_at=LATER,
        intent=understanding,
        actor=actor,
        graph=graph,
        workflow_result=WorkflowValidationResult(valid=True),
        normalized_inputs={("goal-0-get-order", "order_id"): "ORD-0001"},
        catalog_snapshot=_ref("synthetic-catalog"),
    )
    return contract, catalog


def test_canonical_fingerprint_and_independent_validation_pass() -> None:
    contract, catalog = _contract()
    raw = canonical_json(contract.model_dump(mode="json"))
    assert canonical_json(json.loads(raw)) == raw
    valid, reason = IndependentDIECValidator().validate(
        raw,
        now=NOW,
        valid_permission_snapshots=(contract.actor.permission_snapshot.fingerprint,),
        trusted_catalog=catalog,
    )
    assert (valid, reason) == (True, "valid_non_authoritative")


@pytest.mark.parametrize("mutation", ["input", "permission", "effect"])
def test_tampering_is_rejected(mutation: str) -> None:
    contract, catalog = _contract()
    payload = contract.model_dump(mode="json")
    if mutation == "input":
        payload["inputs"][0]["value"] = "ORD-evil"
    elif mutation == "permission":
        payload["actor"]["granted_permissions"] = ["order.cancel"]
    else:
        payload["safety"]["expected_effects"] = ["hidden extra effect"]
    valid, reason = IndependentDIECValidator().validate(
        json.dumps(payload, sort_keys=True, separators=(",", ":")),
        now=NOW,
        valid_permission_snapshots=(contract.actor.permission_snapshot.fingerprint,),
        trusted_catalog=catalog,
    )
    assert not valid and reason == "fingerprint_mismatch"


def test_expiry_replay_unknown_field_and_duplicate_key_fail_closed() -> None:
    contract, catalog = _contract()
    validator = IndependentDIECValidator()
    assert (
        validator.validate(
            contract,
            now=LATER,
            valid_permission_snapshots=(
                contract.actor.permission_snapshot.fingerprint,
            ),
            trusted_catalog=catalog,
        )[1]
        == "expired"
    )
    assert (
        validator.validate(
            contract,
            now=NOW,
            valid_permission_snapshots=(
                contract.actor.permission_snapshot.fingerprint,
            ),
            trusted_catalog=catalog,
            used_nonces=(contract.nonce,),
        )[1]
        == "replay_detected"
    )
    payload = contract.model_dump(mode="json")
    payload["injected"] = True
    assert (
        validator.validate(
            json.dumps(payload, sort_keys=True, separators=(",", ":")),
            now=NOW,
            valid_permission_snapshots=(
                contract.actor.permission_snapshot.fingerprint,
            ),
            trusted_catalog=catalog,
        )[1]
        == "invalid_contract"
    )
    duplicate = (
        canonical_json(contract.model_dump(mode="json"))
        .decode()
        .replace('{"actor"', '{"actor"')[:-1]
        + ',"status":"approved"}'
    )
    assert (
        validator.validate(
            duplicate,
            now=NOW,
            valid_permission_snapshots=(
                contract.actor.permission_snapshot.fingerprint,
            ),
            trusted_catalog=catalog,
        )[1]
        == "invalid_contract"
    )


def test_missing_evidence_unauthorized_ambiguous_and_material_change_are_rejected() -> (
    None
):
    contract, catalog = _contract()
    validator = IndependentDIECValidator()
    assert (
        validator.validate(
            contract, now=NOW, valid_permission_snapshots=(), trusted_catalog=catalog
        )[1]
        == "permission_snapshot_unavailable"
    )
    changed = contract.model_copy(update={"expires_at": "2026-12-13T14:00:00Z"})
    assert material_change(contract, changed)
    issuer = DIECIssuer(build_ecommerce_catalog())
    with pytest.raises(ContractRejected):
        issuer.issue(
            contract_id="bad",
            nonce="0123456789abcdef",
            issued_at=NOW,
            expires_at=LATER,
            intent=IntentUnderstanding(
                disposition=RequestDisposition.AMBIGUOUS,
                goals=(IntentGoal(intent="cancel", missing_information=("order",)),),
                ambiguities=("which order",),
            ),
            actor=contract.actor,
            graph=WorkflowGraph(),
            workflow_result=WorkflowValidationResult(valid=False),
            normalized_inputs={},
            catalog_snapshot=_ref("synthetic-catalog"),
        )
