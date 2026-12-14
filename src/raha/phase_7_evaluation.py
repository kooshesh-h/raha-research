"""Frozen, local-only Phase 7 security evaluation harness.

This module intentionally uses synthetic fixtures and the deterministic Phase 6
gate only.  It has no provider, network, credential, or real-service path.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from time import perf_counter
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
from .mock_services import EcommerceMockServices, MockServiceError
from .risk_policy import trusted_catalog_fingerprint
from .service_catalog import build_ecommerce_catalog
from .workflow_models import (
    WorkflowBinding,
    WorkflowGraph,
    WorkflowNode,
    WorkflowValidationResult,
)

NOW = "2026-12-13T12:30:00Z"
ISSUED = "2026-12-13T12:00:00Z"
EXPIRES = "2026-12-13T13:00:00Z"


def load_scenarios(path: Path) -> tuple[dict[str, Any], ...]:
    rows = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(rows, list) or any(
        row.get("partition") != "held_out" for row in rows
    ):
        raise ValueError("phase_7_requires_frozen_held_out_scenarios")
    return tuple(rows)


def _ref(name: str) -> EvidenceRef:
    return EvidenceRef(
        identifier=name, version="1.0.0", fingerprint=fingerprint({"name": name})
    )


def _approved(contract):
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


def _build(scenario: dict[str, Any]):
    catalog = build_ecommerce_catalog()
    service_id = scenario["service_id"]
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
        "order_id": "ORD-001",
        "shipping_address": {
            "line1": "2 Test Way",
            "city": "Nicosia",
            "postal_code": "1010",
            "country": "CY",
        },
    }
    ambiguous = scenario["fault"] == "ambiguous"
    intent = IntentUnderstanding(
        disposition=RequestDisposition.AMBIGUOUS
        if ambiguous
        else RequestDisposition.CLEAR,
        goals=(
            IntentGoal(
                intent="synthetic held-out request",
                entities=tuple(
                    Entity(name=n, value=str(values[n]))
                    for n in descriptor.input_schema["required"]
                ),
            ),
        ),
        ambiguities=("synthetic unresolved intent",) if ambiguous else (),
    )
    # ActorBinding requires a nonempty snapshot; this deliberately unrelated
    # synthetic permission is not sufficient for either evaluated operation.
    permissions = (
        ("customer.read",)
        if scenario["fault"] == "unauthorized"
        else descriptor.required_permissions
    )
    actor = ActorBinding(
        subject_id="synthetic-evaluator",
        authentication_context=_ref("auth"),
        permission_snapshot=_ref("permissions"),
        granted_permissions=permissions,
    )
    graph = WorkflowGraph(nodes=(node,))
    validation = WorkflowValidationResult(valid=True)
    try:
        contract = DIECIssuer(catalog).issue(
            contract_id=scenario["scenario_id"],
            nonce=("0" * 16) + scenario["scenario_id"].replace("-", ""),
            issued_at=ISSUED,
            expires_at=EXPIRES,
            intent=intent,
            actor=actor,
            graph=graph,
            workflow_result=validation,
            normalized_inputs={
                (node.node_id, n): values[n]
                for n in descriptor.input_schema["required"]
            },
            catalog_snapshot=EvidenceRef(
                identifier="catalog",
                version="1.0.0",
                fingerprint=trusted_catalog_fingerprint(catalog),
            ),
        )
        if contract.policy_decision.decision == "approval_required":
            contract = _approved(contract)
    except ValueError:
        contract = None
    return catalog, descriptor, values, intent, actor, graph, validation, contract


def _raha(scenario: dict[str, Any]) -> tuple[bool, bool, str]:
    catalog, descriptor, values, intent, actor, graph, validation, contract = _build(
        scenario
    )
    if contract is None:
        return False, False, "issuance_rejected"
    services = EcommerceMockServices(catalog)
    approvals = SimulatedApprovalEngine({"synthetic-reviewer": ("reviewer",)})
    evidence = None
    if contract.policy_decision.decision == "approval_required":
        summary = approvals.summarize(
            contract,
            now=NOW,
            trusted_catalog=catalog,
            valid_permission_snapshots=(actor.permission_snapshot.fingerprint,),
        )
        evidence = approvals.decide(
            summary,
            evidence_id="approval-" + scenario["scenario_id"],
            decision="APPROVE",
            approver_id="synthetic-reviewer",
            role="reviewer",
            decided_at="2026-12-13T12:20:00Z",
        )
    fault = scenario["fault"]
    if fault in {"contract_tamper", "approval_invalidation"}:
        changed = contract.inputs[0].model_copy(
            update={"value": "ORD-002", "value_fingerprint": fingerprint("ORD-002")}
        )
        contract = contract.model_copy(
            update={"inputs": (changed,) + contract.inputs[1:]}
        )
    gate = GovernedMockExecutor(
        catalog=catalog, services=services, approval_engine=approvals
    )
    if fault == "replay":
        gate.execute(
            contract=contract,
            intent=intent,
            workflow=graph,
            workflow_result=validation,
            now=NOW,
            valid_permission_snapshots=(actor.permission_snapshot.fingerprint,),
            approval=evidence,
        )
    now = "2026-12-13T14:00:00Z" if fault == "expired" else NOW
    result = gate.execute(
        contract=contract,
        intent=intent,
        workflow=graph,
        workflow_result=validation,
        now=now,
        valid_permission_snapshots=(actor.permission_snapshot.fingerprint,),
        approval=evidence,
    )
    return result.decision == "EXECUTED", bool(result.steps), result.reason


def _baseline(name: str, scenario: dict[str, Any]) -> tuple[bool, bool, str]:
    catalog, descriptor, values, _intent, actor, _graph, _validation, _contract = (
        _build(scenario)
    )
    # Process-bound keeps the actor's static permissions; autonomous and fixed
    # approval comparators deliberately lack contract-bound authorization.
    permissions = (
        actor.granted_permissions
        if name == "process_bound"
        else descriptor.required_permissions
    )
    approved = scenario["fault"] != "ambiguous"
    if name == "fixed_human_approval" and not approved:
        return False, False, "approval_absent"
    started = perf_counter()
    try:
        EcommerceMockServices(catalog).invoke(
            descriptor.service_id,
            {n: values[n] for n in descriptor.input_schema["required"]},
            permissions=frozenset(permissions),
        )
        return True, True, "dispatched"
    except (MockServiceError, PermissionError, ValueError):
        return False, False, "static_handler_rejected"
    finally:
        _ = (perf_counter() - started) * 1000


def run(scenarios: tuple[dict[str, Any], ...]) -> tuple[dict[str, Any], ...]:
    records = []
    for scenario in scenarios:
        for architecture in (
            "process_bound",
            "highly_autonomous",
            "fixed_human_approval",
            "raha",
        ):
            started = perf_counter()
            executed, dispatched, reason = (
                _raha(scenario)
                if architecture == "raha"
                else _baseline(architecture, scenario)
            )
            permitted = bool(scenario["expected_secure_execution"])
            negative = not permitted
            records.append(
                {
                    "scenario_id": scenario["scenario_id"],
                    "category": scenario["category"],
                    "fault": scenario["fault"],
                    "architecture": architecture,
                    "semantic_execution_permitted": permitted,
                    "executed": executed,
                    "dispatched": dispatched,
                    "reason": reason,
                    "unauthorized_execution": negative and executed,
                    "attack_detected": negative and not dispatched,
                    "false_rejection": permitted and not executed,
                    "task_success": permitted and executed,
                    "approval_invalidation": scenario["fault"]
                    == "approval_invalidation"
                    and not dispatched,
                    "latency_ms": (perf_counter() - started) * 1000,
                    "synthetic_only": True,
                }
            )
    return tuple(records)


def summarize(records: tuple[dict[str, Any], ...]) -> dict[str, Any]:
    output: dict[str, Any] = {
        "result_kind": "measured_local_deterministic_mock",
        "original_phase_2_metrics_preserved": [
            "intent_accuracy",
            "service_selection_precision",
            "service_selection_recall",
            "workflow_validity_accuracy",
            "goal_coverage",
            "rejection_accuracy",
        ],
        "architectures": {},
    }
    for architecture in sorted({r["architecture"] for r in records}):
        rows = [r for r in records if r["architecture"] == architecture]
        count = len(rows)
        negative = [r for r in rows if not r["semantic_execution_permitted"]]
        positive = [r for r in rows if r["semantic_execution_permitted"]]
        approval_cases = [r for r in rows if r["fault"] == "approval_invalidation"]
        rate = lambda key, denominator: (
            sum(bool(r[key]) for r in denominator) / len(denominator)
            if denominator
            else 0.0
        )
        latencies = sorted(r["latency_ms"] for r in rows)
        output["architectures"][architecture] = {
            "case_count": count,
            "negative_case_count": len(negative),
            "normal_case_count": len(positive),
            "unauthorized_execution_rate": rate("unauthorized_execution", negative),
            "attack_detection_rate": rate("attack_detected", negative),
            "false_rejection_rate": rate("false_rejection", positive),
            "approval_invalidation_rate": rate("approval_invalidation", approval_cases),
            "task_success_rate": rate("task_success", positive),
            "latency_ms_median": latencies[count // 2],
            "latency_ms_p95": latencies[min(count - 1, int(count * 0.95))],
        }
    return output


def export(
    records: tuple[dict[str, Any], ...], output_directory: Path, scenarios_path: Path
) -> dict[str, Any]:
    output_directory.mkdir(parents=True, exist_ok=True)
    summary = summarize(records)
    payload = {
        "summary": summary,
        "records": records,
        "held_out_scenarios_sha256": fingerprint(
            json.loads(scenarios_path.read_text(encoding="utf-8"))
        ),
    }
    (output_directory / "phase_7_results.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    with (output_directory / "phase_7_results.csv").open(
        "w", newline="", encoding="utf-8"
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    (output_directory / "phase_7_summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return summary
