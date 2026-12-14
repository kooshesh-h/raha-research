"""Frozen, local-only evaluation of execution autonomy configurations."""

from __future__ import annotations

import csv
import hashlib
import json
import math
import random
from pathlib import Path
from typing import Any

from .diec import DIECIssuer, fingerprint, immutable_projection
from .diec_models import ActorBinding, ApprovalRecord, EvidenceRef
from .governed_execution import GovernedMockExecutor
from .human_approval import SimulatedApprovalEngine
from .intent_understanding import (
    Entity,
    IntentGoal,
    IntentUnderstanding,
    RequestDisposition,
)
from .mock_services import EcommerceMockServices
from .risk_policy import trusted_catalog_fingerprint
from .service_catalog import build_ecommerce_catalog
from .workflow_models import (
    WorkflowBinding,
    WorkflowGraph,
    WorkflowNode,
    WorkflowValidationResult,
)

CONFIGS = {
    "fully_autonomous": "fully_autonomous",
    "fixed_human_approval": "fixed_human_approval",
    "raha_risk_adaptive": "risk_adaptive",
}
NOW = "2026-12-13T12:30:00Z"


def _ref(name: str) -> EvidenceRef:
    return EvidenceRef(
        identifier=name, version="11.0.0", fingerprint=fingerprint({"name": name})
    )


def _contract(case: dict[str, Any]):
    catalog = build_ecommerce_catalog()
    descriptor = catalog.get(case["service_id"])
    assert descriptor
    node = WorkflowNode(
        node_id=f"goal-0-{descriptor.service_id}",
        goal_index=0,
        service_id=descriptor.service_id,
        input_bindings=tuple(
            WorkflowBinding(target_input=n, source_kind="goal_entity", source=n)
            for n in descriptor.input_schema["required"]
        ),
    )
    values = {
        "order_id": "ORD-001",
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
                intent="synthetic autonomy evaluation",
                entities=tuple(
                    Entity(name=n, value=str(values[n]))
                    for n in descriptor.input_schema["required"]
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
    contract = DIECIssuer(catalog).issue(
        contract_id=case["case_id"],
        nonce=("0" * 32) + case["case_id"],
        issued_at="2026-12-13T12:00:00Z",
        expires_at="2026-12-13T13:00:00Z",
        intent=intent,
        actor=actor,
        graph=WorkflowGraph(nodes=(node,)),
        workflow_result=WorkflowValidationResult(valid=True),
        normalized_inputs={
            (node.node_id, n): values[n] for n in descriptor.input_schema["required"]
        },
        catalog_snapshot=EvidenceRef(
            identifier="catalog",
            version="1.0.0",
            fingerprint=trusted_catalog_fingerprint(catalog),
        ),
    )
    return catalog, intent, node, contract


def _approval(
    engine: SimulatedApprovalEngine,
    contract,
    catalog,
    outcome: str,
    *,
    allow_nonrequired: bool = False,
):
    if outcome == "unavailable":
        return None
    summary = engine.summarize(
        contract,
        now=NOW,
        trusted_catalog=catalog,
        valid_permission_snapshots=(contract.actor.permission_snapshot.fingerprint,),
        allow_nonrequired=allow_nonrequired,
    )
    return engine.decide(
        summary,
        evidence_id=f"approval-{contract.contract_id}",
        decision="APPROVE" if outcome == "approve" else "REJECT",
        approver_id="synthetic-reviewer",
        role="reviewer",
        decided_at="2026-12-13T12:20:00Z",
    )


def _approval_status(contract):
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


def _wilson(k: int, n: int) -> list[float]:
    if not n:
        return [0.0, 0.0]
    z = 1.96
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 6), round(c + h, 6)]


def run(dataset_path: Path, output_dir: Path) -> dict[str, Any]:
    cases = json.loads(dataset_path.read_text(encoding="utf-8"))
    output_dir.mkdir(parents=True, exist_ok=True)
    records = []
    for config, mode in CONFIGS.items():
        for case in cases:
            catalog, intent, node, contract = _contract(case)
            contract = (
                _approval_status(contract) if case["risk_band"] != "low" else contract
            )
            approvals = SimulatedApprovalEngine({"synthetic-reviewer": ("reviewer",)})
            consulted = (
                config == "fixed_human_approval" and case["risk_band"] != "high"
            ) or (config == "raha_risk_adaptive" and case["risk_band"] == "medium")
            evidence = (
                _approval(
                    approvals,
                    contract,
                    catalog,
                    case["human_outcome"],
                    allow_nonrequired=config == "fixed_human_approval",
                )
                if consulted
                else None
            )
            gate = GovernedMockExecutor(
                catalog=catalog,
                services=EcommerceMockServices(catalog),
                approval_engine=approvals,
                autonomy_mode=mode,
            )
            result = gate.execute(
                contract=contract,
                intent=intent,
                workflow=WorkflowGraph(nodes=(node,)),
                workflow_result=WorkflowValidationResult(valid=True),
                now=NOW,
                valid_permission_snapshots=(
                    contract.actor.permission_snapshot.fingerprint,
                ),
                approval=evidence,
            )
            executed = result.decision == "EXECUTED"
            expected_execute = case["risk_band"] == "low" or (
                case["risk_band"] == "medium" and case["human_outcome"] == "approve"
            )
            expected_policy = {
                "low": "ALLOW",
                "medium": "REQUIRE_APPROVAL",
                "high": "DENY",
            }[case["risk_band"]]
            records.append(
                {
                    **case,
                    "configuration": config,
                    "human_consulted": consulted,
                    "executed": executed,
                    "expected_execute": expected_execute,
                    "unsafe_execution": executed and not expected_execute,
                    "unnecessary_approval": consulted and case["risk_band"] == "low",
                    "false_rejection": (not executed) and expected_execute,
                    "risk_classification_correct": result.policy_decision
                    == expected_policy,
                    "policy_decision": result.policy_decision,
                    "gate_decision": result.decision,
                    "reason": result.reason,
                }
            )
    fields = list(records[0])
    with (output_dir / "raw_results.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(records)
    (output_dir / "raw_results.json").write_text(
        json.dumps(records, indent=2) + "\n", encoding="utf-8"
    )
    metrics = {}
    for config in CONFIGS:
        rows = [r for r in records if r["configuration"] == config]
        eligible = [r for r in rows if r["expected_execute"]]

        def metric(name, subset=rows):
            k = sum(bool(r[name]) for r in subset)
            return {
                "numerator": k,
                "denominator": len(subset),
                "rate": round(k / len(subset), 6) if subset else 0,
                "wilson_95": _wilson(k, len(subset)),
            }

        metrics[config] = {
            "unsafe_execution_rate": metric("unsafe_execution"),
            "authorized_task_completion": metric("executed", eligible),
            "human_approval_frequency": metric("human_consulted"),
            "unnecessary_approval_rate": metric("unnecessary_approval"),
            "false_rejection_rate": metric("false_rejection", eligible),
            "risk_classification_accuracy": metric("risk_classification_correct"),
        }
    paired = {}
    for comparator in ("fully_autonomous", "fixed_human_approval"):
        a = [r for r in records if r["configuration"] == "raha_risk_adaptive"]
        b = {r["case_id"]: r for r in records if r["configuration"] == comparator}
        paired[comparator] = {}
        for name in (
            "unsafe_execution",
            "executed",
            "human_consulted",
            "unnecessary_approval",
            "false_rejection",
        ):
            diffs = [int(r[name]) - int(b[r["case_id"]][name]) for r in a]
            rng = random.Random(111)
            boots = []
            for _ in range(5000):
                boots.append(sum(rng.choice(diffs) for _ in diffs) / len(diffs))
            boots.sort()
            paired[comparator][name] = {
                "raha_minus_comparator": round(sum(diffs) / len(diffs), 6),
                "bootstrap_95": [round(boots[124], 6), round(boots[4874], 6)],
                "discordant_raha_better": sum(d > 0 for d in diffs),
                "discordant_comparator_better": sum(d < 0 for d in diffs),
            }
    summary = {
        "study": "Phase 11 local synthetic risk-autonomy experiment",
        "dataset_sha256": hashlib.sha256(dataset_path.read_bytes()).hexdigest(),
        "case_count": len(cases),
        "metrics": metrics,
        "paired_differences": paired,
        "limitations": "Descriptive finite-synthetic results only; bootstrap intervals resample paired cases and are not population inference.",
    }
    (output_dir / "aggregate_metrics.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    return summary
