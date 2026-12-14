"""Synthetic evaluation harness for the Phase 4 deterministic policy."""

from __future__ import annotations

import json
from pathlib import Path

from .diec import DIECIssuer, fingerprint, immutable_projection
from .diec_models import ActorBinding, EvidenceRef
from .intent_understanding import (
    Entity,
    IntentGoal,
    IntentUnderstanding,
    RequestDisposition,
)
from .risk_policy import DeterministicRiskPolicy, trusted_catalog_fingerprint
from .service_catalog import build_ecommerce_catalog
from .workflow_models import (
    WorkflowBinding,
    WorkflowGraph,
    WorkflowNode,
    WorkflowValidationResult,
)


def evaluate_synthetic_cases(path: Path) -> tuple[dict[str, object], ...]:
    """Run researcher-authored synthetic cases; this never calls a service."""
    cases = json.loads(path.read_text(encoding="utf-8"))
    results = []
    for case in cases:
        catalog = build_ecommerce_catalog()
        permissions = tuple(case["permissions"])
        actor = ActorBinding(
            subject_id="synthetic-researcher",
            authentication_context=_ref("synthetic-auth"),
            permission_snapshot=_ref("synthetic-permissions"),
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
            for i, service_id in enumerate(case["services"])
        )
        inputs = {
            (node.node_id, name): _value_for(name)
            for node in nodes
            for name in catalog.get(node.service_id).input_schema["required"]
        }
        intent = IntentUnderstanding(
            disposition=RequestDisposition.CLEAR,
            goals=(
                IntentGoal(
                    intent="synthetic policy evaluation",
                    entities=(Entity(name="order_id", value="ORD-0001"),),
                ),
            ),
        )
        contract = DIECIssuer(catalog).issue(
            contract_id=case["case_id"],
            nonce=("0" * 16) + case["case_id"],
            issued_at="2026-12-13T12:00:00Z",
            expires_at="2026-12-13T13:00:00Z",
            intent=intent,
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
        if case.get("unresolved_ambiguity"):
            contract = contract.model_copy(
                update={
                    "intent": contract.intent.model_copy(
                        update={"unresolved_ambiguities": ("synthetic ambiguity",)}
                    )
                }
            )
            contract = contract.model_copy(
                update={
                    "integrity": contract.integrity.model_copy(
                        update={
                            "content_fingerprint": fingerprint(
                                immutable_projection(contract)
                            )
                        }
                    )
                }
            )
        outcome = DeterministicRiskPolicy().evaluate(
            contract,
            trusted_catalog=catalog,
            valid_permission_snapshots=(actor.permission_snapshot.fingerprint,),
        )
        results.append(
            {
                "case_id": case["case_id"],
                "expected": case["expected"],
                "actual": outcome.decision,
                "passed": outcome.decision == case["expected"],
                "score": outcome.total_risk_score,
            }
        )
    return tuple(results)


def _ref(name: str) -> EvidenceRef:
    return EvidenceRef(
        identifier=name, version="1.0.0", fingerprint=fingerprint({"name": name})
    )


def _value_for(name: str) -> object:
    return {
        "order_id": "ORD-0001",
        "customer_id": "CUS-0001",
        "return_request_id": "RET-0001",
        "message": "Synthetic notification",
        "shipping_address": {
            "line1": "1 Test Way",
            "city": "Testville",
            "postal_code": "00001",
            "country": "ZZ",
        },
    }[name]
