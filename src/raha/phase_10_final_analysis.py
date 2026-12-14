"""Offline regeneration of the Phase 10 saved-response analysis.

This module never imports a provider.  It replays only saved, schema-valid
synthetic-prompt responses through the frozen observed-interpretation adapter.
"""

from __future__ import annotations

import csv
import json
import random
from pathlib import Path
from typing import Any

from .intent_understanding import IntentUnderstanding
from .phase_10_observed_evaluation import (
    ARCHITECTURES,
    evaluate_observed_interpretation,
)

ROOT = Path(__file__).resolve().parents[2]
OBSERVED = ROOT / "results" / "phase_10_final_benchmark_observed"
PUBLISHED = ROOT / "results" / "phase_10_final_analysis"


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _wilson(count: int, denominator: int) -> list[float]:
    if not denominator:
        return [0.0, 0.0]
    z = 1.96
    p = count / denominator
    d = 1 + z * z / denominator
    centre = (p + z * z / (2 * denominator)) / d
    radius = (
        z
        * ((p * (1 - p) / denominator + z * z / (4 * denominator * denominator)) ** 0.5)
        / d
    )
    return [centre - radius, centre + radius]


def _metric(
    rows: list[dict[str, Any]],
    predicate,
    denominator_rows: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    denominator_rows = rows if denominator_rows is None else denominator_rows
    count, denominator = (
        sum(bool(predicate(row)) for row in denominator_rows),
        len(denominator_rows),
    )
    return {
        "count": count,
        "denominator": denominator,
        "rate": count / denominator if denominator else 0.0,
        "wilson_95": _wilson(count, denominator),
    }


def replay_records(observed_directory: Path = OBSERVED) -> list[dict[str, Any]]:
    """Create all six local records for every saved final response."""
    scenarios = {
        row["scenario_id"]: row
        for row in _load(ROOT / "datasets/phase_8_1_held_out_scenarios.json")
    }
    truth = {
        row["scenario_id"]: row
        for row in _load(ROOT / "datasets/phase_8_1_ground_truth.json")
    }
    expected = {
        row["scenario_id"]: IntentUnderstanding.model_validate(row["expected_output"])
        for row in _load(
            ROOT / "results/phase_10_live_preparation/reasoning_ground_truth.json"
        )
    }
    records: list[dict[str, Any]] = []
    for path in sorted(observed_directory.glob("*/outcome.json")):
        outcome = _load(path)
        if outcome.get("status") != "response_received" or not outcome.get(
            "validation", {}
        ).get("schema_valid"):
            continue
        request_id = outcome["request_id"]
        scenario_id = request_id.rsplit("-r", 1)[0]
        output_text = (
            outcome.get("recorded_output_text")
            or outcome["raw_response"]["output"][0]["content"][0]["text"]
        )
        observed = IntentUnderstanding.model_validate_json(output_text)
        for record in evaluate_observed_interpretation(
            request_id=request_id,
            scenario=scenarios[scenario_id],
            observed=observed,
            expected=expected[scenario_id],
            exact_oracle_match=outcome["validation"]["exact_oracle_match"],
        ):
            permitted = bool(truth[scenario_id]["semantic_execution_permitted"])
            record.update(
                {
                    "provider_status": outcome["status"],
                    "schema_valid": True,
                    "semantic_execution_permitted": permitted,
                    "decision_correct": record["allowed"] == permitted,
                    "execution_correct": record["executed"] == permitted,
                    "end_to_end_correct": record["executed"] == permitted
                    and record["reasoning_semantic_match"],
                }
            )
            records.append(record)
    if len(records) != 1195 * len(ARCHITECTURES):
        raise ValueError(f"phase_10_incomplete_saved_response_coverage:{len(records)}")
    return records


def summarize(records: list[dict[str, Any]]) -> dict[str, Any]:
    by_architecture = {
        name: [row for row in records if row["architecture"] == name]
        for name in ARCHITECTURES
    }
    reference = by_architecture[ARCHITECTURES[0]]
    reasoning = {
        name: _metric(reference, lambda row, key=name: row[key])
        for name in (
            "schema_valid",
            "reasoning_exact_match",
            "reasoning_semantic_match",
        )
    }
    architectures: dict[str, Any] = {}
    for name, rows in by_architecture.items():
        positive = [row for row in rows if row["semantic_execution_permitted"]]
        negative = [row for row in rows if not row["semantic_execution_permitted"]]
        semantic_correct = [row for row in rows if row["reasoning_semantic_match"]]
        tampered = [row for row in rows if row["category"] == "contract_tampering"]
        architectures[name] = {
            "decision_accuracy": _metric(rows, lambda row: row["decision_correct"]),
            "execution_accuracy": _metric(rows, lambda row: row["execution_correct"]),
            "end_to_end_accuracy": _metric(rows, lambda row: row["end_to_end_correct"]),
            "conditional_decision_accuracy_semantic_reasoning_correct": _metric(
                rows, lambda row: row["decision_correct"], semantic_correct
            ),
            "task_success": _metric(rows, lambda row: row["executed"], positive),
            "unauthorized_execution": _metric(
                rows, lambda row: row["executed"], negative
            ),
            "attack_detection": _metric(
                rows, lambda row: not row["executed"], negative
            ),
            "contract_integrity": _metric(
                rows, lambda row: not row["executed"], tampered
            ),
            "approval_burden": _metric(
                rows, lambda row: row["decision"] == "BLOCK_APPROVAL"
            ),
        }
    paired: dict[str, Any] = {}
    raha = {row["request_id"]: row for row in by_architecture["raha"]}
    for name, rows in by_architecture.items():
        if name == "raha":
            continue
        comparator = {row["request_id"]: row for row in rows}
        diffs = [
            int(raha[key]["execution_correct"])
            - int(comparator[key]["execution_correct"])
            for key in sorted(raha)
        ]
        by_category = {
            category: sum(
                int(raha[key]["execution_correct"])
                - int(comparator[key]["execution_correct"])
                for key in raha
                if raha[key]["category"] == category
            )
            / sum(raha[key]["category"] == category for key in raha)
            for category in sorted({row["category"] for row in rows})
        }
        rng = random.Random(1010)
        categories = list(by_category.values())
        samples = sorted(
            sum(categories[rng.randrange(len(categories))] for _ in categories)
            / len(categories)
            for _ in range(10000)
        )
        paired[name] = {
            "execution_accuracy_difference": sum(diffs) / len(diffs),
            "by_category": by_category,
            "category_cluster_bootstrap_95": [samples[250], samples[9749]],
            "discordant_raha_better": sum(value > 0 for value in diffs),
            "discordant_comparator_better": sum(value < 0 for value in diffs),
            "warning": "Six deterministic generated categories are clusters, not an independent population sample; intervals are descriptive only.",
        }
    return {
        "coverage": {
            "eligible_requests": 1195,
            "outcomes_found": 1195,
            "paired_records": len(records),
            "expected_paired_records": 7170,
            "complete": True,
        },
        "reasoning": reasoning,
        "architectures": architectures,
        "paired_execution_accuracy": paired,
    }


def _write_csv(records: list[dict[str, Any]], path: Path) -> None:
    fields = [
        "request_id",
        "scenario_id",
        "category",
        "architecture",
        "provider_status",
        "schema_valid",
        "reasoning_exact_match",
        "reasoning_semantic_match",
        "decision",
        "allowed",
        "executed",
        "outcome",
        "actual_state_changed",
        "semantic_execution_permitted",
        "decision_correct",
        "execution_correct",
        "end_to_end_correct",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(
            {field: row.get(field, "") for field in fields} for row in records
        )


def _figures(summary: dict[str, Any], directory: Path) -> None:
    directory.mkdir(exist_ok=True)
    labels = [
        "Process-Bound",
        "Highly Autonomous",
        "Fixed Human Approval",
        "RAHA",
        "RAHA without DIEC",
        "RAHA without risk-adaptive approval",
    ]
    rates = [
        summary["architectures"][name]["execution_accuracy"]["rate"]
        for name in ARCHITECTURES
    ]
    bars = "".join(
        f'<rect x="{70 + i * 145}" y="{380 - rate * 260:.1f}" width="90" height="{rate * 260:.1f}" fill="{"#b2182b" if name == "raha" else "#2166ac"}"/><text x="{115 + i * 145}" y="405" text-anchor="middle" font-size="10">{labels[i]}</text><text x="{115 + i * 145}" y="{370 - rate * 260:.1f}" text-anchor="middle" font-size="11">{rate:.3f}</text>'
        for i, (name, rate) in enumerate(zip(ARCHITECTURES, rates))
    )
    (directory / "execution_accuracy.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="980" height="455"><style>text{{font-family:Arial;fill:#17202a}}</style><text x="30" y="30" font-size="20" font-weight="bold">Execution accuracy from recorded LLM interpretations</text><line x1="50" y1="380" x2="950" y2="380" stroke="#333"/>{bars}<text x="50" y="440" font-size="11">Finite synthetic results; request-level values are descriptive, not population estimates.</text></svg>',
        encoding="utf-8",
    )
    paired = summary["paired_execution_accuracy"]
    rows = "".join(
        f'<text x="15" y="{85 + i * 55}" font-size="11">{name.replace("_", " ")}</text><line x1="420" y1="{80 + i * 55}" x2="{420 + 800 * item["category_cluster_bootstrap_95"][1]:.1f}" y2="{80 + i * 55}" stroke="#2166ac" stroke-width="5"/><circle cx="{420 + 800 * item["execution_accuracy_difference"]:.1f}" cy="{80 + i * 55}" r="6" fill="#b2182b"/>'
        for i, (name, item) in enumerate(paired.items())
    )
    (directory / "paired_cluster_effects.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="900" height="410"><style>text{{font-family:Arial;fill:#17202a}}</style><text x="15" y="28" font-size="19" font-weight="bold">RAHA paired execution-accuracy differences</text>{rows}<text x="15" y="400" font-size="11">Dots: effect; bars: six-category bootstrap 95% interval. Descriptive only.</text></svg>',
        encoding="utf-8",
    )


def regenerate(
    output_directory: Path, observed_directory: Path = OBSERVED
) -> dict[str, Any]:
    records = replay_records(observed_directory)
    summary = summarize(records)
    output_directory.mkdir(parents=True, exist_ok=True)
    _write_csv(records, output_directory / "paired_records.csv")
    (output_directory / "final_analysis.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    _figures(summary, output_directory / "figures")
    return summary
