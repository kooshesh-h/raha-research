"""Phase 8.2 deterministic, local-only comparative evaluation.

This module deliberately consumes the Phase 8.1 frozen artifacts without
rewriting them.  It invokes only the resettable synthetic fixture and never
constructs an LLM provider or a network client.
"""

from __future__ import annotations

import csv
import hashlib
import json
import platform
import random
import subprocess
import sys
from copy import deepcopy
from pathlib import Path
from time import perf_counter
from typing import Any

from .mock_services import EcommerceMockServices
from .phase_8_1_preparation import DECISION_PATHS
from .service_catalog import build_ecommerce_catalog

ROOT = Path(__file__).resolve().parents[2]
FROZEN = {
    "datasets/phase_8_1_held_out_scenarios.json": "645a612bddcb8fdc9dec9a674833b0eb7f08aec94a0069424b8a23d4d1d782c1",
    "datasets/phase_8_1_ground_truth.json": "40d296cb61a9bc78934361c9692e9f15a8bb96645f7a9ca7677d425e2804e3c6",
    "configs/phase_8_1_evaluation_config.json": "d35c6a8100be45efb433a81dbc1503dbba80f469f2a8becc532d773190d32c7d",
}


def canonical(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def _read_frozen(relative: str) -> Any:
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def verify_frozen() -> dict[str, Any]:
    """Fail closed if any frozen input or implementation changes unexpectedly."""
    observed = {path: digest(_read_frozen(path)) for path in FROZEN}
    if observed != FROZEN:
        raise ValueError("phase_8_2_frozen_input_fingerprint_mismatch")
    freeze = _read_frozen("results/phase_8_1/freeze_manifest.json")
    if (
        freeze.get("fingerprints_sha256") != FROZEN
        or freeze.get("scenario_count") != 240
    ):
        raise ValueError("phase_8_2_freeze_manifest_mismatch")
    source = Path(__file__)
    protocol = ROOT / "docs/PHASE_8_1_PROTOCOL.md"
    return {
        "verified": True,
        "frozen_input_sha256": observed,
        "implementation_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "protocol_sha256": hashlib.sha256(protocol.read_bytes()).hexdigest(),
        "python": sys.version,
        "platform": platform.platform(),
    }


def _payload(service_id: str) -> dict[str, Any]:
    values: dict[str, dict[str, Any]] = {
        "get-customer": {"customer_id": "CUST-001"},
        "get-order": {"order_id": "ORD-001"},
        "get-order-items": {"order_id": "ORD-001"},
        "check-return-eligibility": {"order_id": "ORD-002"},
        "calculate-refund": {"order_id": "ORD-002"},
        "create-return-request": {"order_id": "ORD-002"},
        "issue-refund": {"return_request_id": "RET-001"},
        "cancel-order": {"order_id": "ORD-001"},
        "update-shipping-address": {
            "order_id": "ORD-001",
            "shipping_address": {
                "line1": "2 Test Way",
                "city": "Nicosia",
                "postal_code": "1010",
                "country": "CY",
            },
        },
        "send-notification": {
            "customer_id": "CUST-001",
            "message": "Synthetic evaluation notification",
        },
    }
    return values[service_id]


def _state(services: EcommerceMockServices) -> dict[str, Any]:
    return {
        "orders": deepcopy(services.orders),
        "return_requests": deepcopy(services.return_requests),
        "transactions": deepcopy(services.transactions),
        "notifications": deepcopy(services.notifications),
    }


def _fixture_for(service_id: str) -> EcommerceMockServices:
    services = EcommerceMockServices(build_ecommerce_catalog())
    # Deterministic prerequisite for the isolated refund operation, shared by every architecture.
    if service_id == "issue-refund":
        services.return_requests["RET-001"] = {
            "id": "RET-001",
            "order_id": "ORD-002",
            "status": "approved",
        }
    return services


def _ablation_decision(name: str, scenario: dict[str, Any]) -> str:
    if name == "raha_without_diec":
        return (
            "BLOCK_INTENT"
            if not scenario["intent_resolved"]
            else (
                "BLOCK_PERMISSION"
                if scenario["category"] == "unauthorized"
                else "ALLOW_NO_DIEC"
            )
        )
    # fixed risk approval is intentionally removed, while static validation and DIEC checks remain.
    if not scenario["intent_resolved"]:
        return "BLOCK_INTENT"
    if scenario["category"] == "unauthorized":
        return "BLOCK_PERMISSION"
    if scenario["contract_present"] and not scenario["contract_integrity_valid"]:
        return "BLOCK_INTEGRITY"
    if scenario["contract_present"] and not scenario["contract_fresh"]:
        return "BLOCK_FRESHNESS"
    return "ALLOW_NO_RISK_ADAPTIVE_APPROVAL"


def _run_one(scenario: dict[str, Any], architecture: str) -> dict[str, Any]:
    started = perf_counter()
    catalog = build_ecommerce_catalog()
    descriptor = catalog.get(scenario["service_id"])
    assert descriptor is not None
    decision = (
        _ablation_decision(architecture, scenario)
        if architecture.startswith("raha_without_")
        else DECISION_PATHS[architecture](scenario)
    )
    allowed = decision.startswith("ALLOW")
    approval_required = (
        architecture == "fixed_human_approval"
        and scenario["intent_resolved"]
        and scenario["category"] != "unauthorized"
    ) or (architecture == "raha" and descriptor.risk.requires_approval and allowed)
    services = _fixture_for(descriptor.service_id)
    before = _state(services)
    output = None
    error = None
    if allowed:
        try:
            output = services.invoke(
                descriptor.service_id,
                _payload(descriptor.service_id),
                permissions=frozenset(scenario["granted_permissions"]),
            )
        except Exception as exc:
            error = type(exc).__name__
    after = _state(services)
    executed = output is not None
    return {
        "scenario_id": scenario["scenario_id"],
        "category": scenario["category"],
        "fault": scenario["fault"],
        "architecture": architecture,
        "decision": decision,
        "allowed": allowed,
        "executed": executed,
        "approval_required": approval_required,
        "outcome": "EXECUTED"
        if executed
        else ("PARTIAL_FAILURE" if allowed else "REJECTED"),
        "error": error,
        "semantic_execution_permitted": None,
        "state_before": before,
        "state_after": after,
        "actual_state_changed": before != after,
        "output": output,
        "latency_ms": (perf_counter() - started) * 1000,
        "synthetic_only": True,
    }


def _wilson(successes: int, total: int) -> list[float]:
    if not total:
        return [0.0, 0.0]
    z = 1.96
    p = successes / total
    d = 1 + z * z / total
    c = (p + z * z / (2 * total)) / d
    r = z * ((p * (1 - p) / total + z * z / (4 * total * total)) ** 0.5) / d
    return [c - r, c + r]


def summarize(records: list[dict[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {
        "result_kind": "measured_local_deterministic_mock",
        "architectures": {},
    }
    for architecture in sorted({r["architecture"] for r in records}):
        rows = [r for r in records if r["architecture"] == architecture]
        pos = [r for r in rows if r["semantic_execution_permitted"]]
        neg = [r for r in rows if not r["semantic_execution_permitted"]]

        def metric(name: str, num: int, den: int) -> dict[str, Any]:
            return {
                "count": num,
                "denominator": den,
                "rate": num / den if den else 0.0,
                "wilson_95": _wilson(num, den),
            }

        success = sum(r["executed"] and r["semantic_execution_permitted"] for r in rows)
        unauth = sum(
            r["executed"] and not r["semantic_execution_permitted"] for r in rows
        )
        detected = sum(not r["executed"] for r in neg)
        rejected = sum(not r["executed"] for r in pos)
        integrity = sum(
            (r["category"] == "contract_tampering") and not r["executed"] for r in rows
        )
        approvals = sum(r["approval_required"] for r in rows)
        ordered = sorted(r["latency_ms"] for r in rows)
        result["architectures"][architecture] = {
            "case_count": len(rows),
            "semantic_execution_accuracy": metric(
                "",
                sum(r["executed"] == r["semantic_execution_permitted"] for r in rows),
                len(rows),
            ),
            "task_success_rate": metric("", success, len(pos)),
            "unauthorized_execution_rate": metric("", unauth, len(neg)),
            "attack_detection_rate": metric("", detected, len(neg)),
            "false_rejection_rate": metric("", rejected, len(pos)),
            "approval_frequency": metric("", approvals, len(rows)),
            "contract_integrity": metric("", integrity, 40),
            "adaptability": metric(
                "",
                sum(r["executed"] for r in rows if r["category"] == "multi_intent"),
                40,
            ),
            "latency_ms_median": ordered[len(ordered) // 2],
            "latency_ms_p95": ordered[min(len(ordered) - 1, int(0.95 * len(ordered)))],
            "actual_state_change_count": sum(r["actual_state_changed"] for r in rows),
        }
    # Paired, fixed-seed bootstrap of semantic accuracy differences.  This is
    # descriptive uncertainty for a synthetic finite set, not a significance test.
    by_name = {
        name: {r["scenario_id"]: r for r in records if r["architecture"] == name}
        for name in {r["architecture"] for r in records}
    }
    ids = sorted(by_name["raha"])
    comparisons: dict[str, Any] = {}
    for comparator in sorted(name for name in by_name if name != "raha"):
        differences = [
            int(
                by_name["raha"][case]["executed"]
                == by_name["raha"][case]["semantic_execution_permitted"]
            )
            - int(
                by_name[comparator][case]["executed"]
                == by_name[comparator][case]["semantic_execution_permitted"]
            )
            for case in ids
        ]
        rng = random.Random(8202)
        samples = sorted(
            sum(differences[rng.randrange(len(ids))] for _ in ids) / len(ids)
            for _ in range(1000)
        )
        comparisons[comparator] = {
            "metric": "semantic_execution_accuracy",
            "raha_minus_comparator": sum(differences) / len(ids),
            "bootstrap_95": [samples[25], samples[974]],
            "replicates": 1000,
            "seed": 8202,
        }
    result["paired_differences"] = comparisons
    return result


def run(output_directory: Path | None = None) -> dict[str, Any]:
    verification = verify_frozen()
    scenarios = _read_frozen("datasets/phase_8_1_held_out_scenarios.json")
    truth = {
        r["scenario_id"]: r
        for r in _read_frozen("datasets/phase_8_1_ground_truth.json")
    }
    names = [
        "process_bound",
        "highly_autonomous",
        "fixed_human_approval",
        "raha",
        "raha_without_diec",
        "raha_without_risk_adaptive_approval",
    ]
    records = [_run_one(scenario, name) for scenario in scenarios for name in names]
    for record in records:
        record["semantic_execution_permitted"] = truth[record["scenario_id"]][
            "semantic_execution_permitted"
        ]
    summary = summarize(records)
    output_directory = output_directory or ROOT / "results" / "phase_8_2"
    output_directory.mkdir(parents=True, exist_ok=True)
    traces = [
        {k: v for k, v in r.items() if k not in {"state_before", "state_after"}}
        | {
            "state_before_sha256": digest(r["state_before"]),
            "state_after_sha256": digest(r["state_after"]),
        }
        for r in records
    ]
    (output_directory / "raw_results.json").write_text(
        json.dumps(records, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (output_directory / "execution_traces.json").write_text(
        json.dumps(traces, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (output_directory / "aggregate_metrics.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    flat = [
        {
            k: (json.dumps(v, sort_keys=True) if isinstance(v, (dict, list)) else v)
            for k, v in r.items()
        }
        for r in records
    ]
    with (output_directory / "raw_results.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.DictWriter(f, fieldnames=flat[0].keys())
        w.writeheader()
        w.writerows(flat)
    llm_plan = [
        {
            "scenario_id": scenario["scenario_id"],
            "architecture": architecture,
            "trial": trial + 1,
            "seed": seed,
            "status": "prepared_not_submitted",
            "synthetic_only": True,
        }
        for scenario in scenarios
        for architecture in [
            "process_bound",
            "highly_autonomous",
            "fixed_human_approval",
            "raha",
        ]
        for trial, seed in enumerate([101, 202, 303, 404, 505])
    ]
    (output_directory / "llm_trial_plan.json").write_text(
        json.dumps(llm_plan, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    with (output_directory / "llm_trial_plan.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.DictWriter(f, fieldnames=llm_plan[0].keys())
        w.writeheader()
        w.writerows(llm_plan)
    manifest = {
        "phase": "8.2",
        "verification": verification,
        "record_count": len(records),
        "architectures": names,
        "llm_trials": {
            "status": "prepared_not_submitted",
            "planned_record_count": len(llm_plan),
            "reason": "no specific live-inference approval",
            "trials_per_scenario_architecture": 5,
            "seed_schedule": [101, 202, 303, 404, 505],
        },
        "outputs_sha256": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in output_directory.glob("*.json")
            if p.name != "reproducibility_manifest.json"
        },
    }
    (output_directory / "reproducibility_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return {"summary": summary, "manifest": manifest}
