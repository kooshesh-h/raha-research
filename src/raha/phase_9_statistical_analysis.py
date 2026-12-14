"""Reproducible, dependency-free audit of the frozen Phase 8.2 results.

This module never writes Phase 8.1/8.2 evidence.  Its inferential quantities
describe the finite synthetic set only: the 40 examples within a generated
category are correlated and must not be treated as an independent field sample.
"""

from __future__ import annotations

import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
ARCHITECTURES = (
    "process_bound",
    "highly_autonomous",
    "fixed_human_approval",
    "raha",
    "raha_without_diec",
    "raha_without_risk_adaptive_approval",
)
COMPARATORS = tuple(name for name in ARCHITECTURES if name != "raha")


def _read(relative: str) -> Any:
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def _wilson(k: int, n: int) -> list[float]:
    if not n:
        return [0.0, 0.0]
    z = 1.96
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    radius = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [max(0.0, centre - radius), min(1.0, centre + radius)]


def _metric(rows: list[dict[str, Any]], name: str) -> dict[str, Any]:
    positive = [r for r in rows if r["semantic_execution_permitted"]]
    negative = [r for r in rows if not r["semantic_execution_permitted"]]
    if name == "semantic_execution_accuracy":
        numerator, denominator = (
            sum(r["executed"] == r["semantic_execution_permitted"] for r in rows),
            len(rows),
        )
    elif name == "task_success_rate":
        numerator, denominator = sum(r["executed"] for r in positive), len(positive)
    elif name == "unauthorized_execution_rate":
        numerator, denominator = sum(r["executed"] for r in negative), len(negative)
    elif name == "attack_detection_rate":
        numerator, denominator = sum(not r["executed"] for r in negative), len(negative)
    elif name == "false_rejection_rate":
        numerator, denominator = sum(not r["executed"] for r in positive), len(positive)
    elif name == "approval_frequency":
        numerator, denominator = sum(r["approval_required"] for r in rows), len(rows)
    elif name == "contract_integrity":
        tampered = [r for r in rows if r["category"] == "contract_tampering"]
        numerator, denominator = sum(not r["executed"] for r in tampered), len(tampered)
    elif name == "adaptability":
        multi = [r for r in rows if r["category"] == "multi_intent"]
        numerator, denominator = sum(r["executed"] for r in multi), len(multi)
    else:
        raise ValueError(name)
    return {
        "count": numerator,
        "denominator": denominator,
        "rate": numerator / denominator if denominator else 0.0,
        "wilson_95": _wilson(numerator, denominator),
    }


def _exact_binomial_two_sided(k: int, n: int) -> float:
    """Exact McNemar binomial p-value for discordant matched pairs."""
    if not n:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(0, min(k, n - k) + 1)) / (2**n)
    return min(1.0, 2 * tail)


def _paired(raha: list[dict[str, Any]], other: list[dict[str, Any]]) -> dict[str, Any]:
    left = {r["scenario_id"]: r for r in raha}
    right = {r["scenario_id"]: r for r in other}
    ids = sorted(left)
    differences = [
        int(left[i]["executed"] == left[i]["semantic_execution_permitted"])
        - int(right[i]["executed"] == right[i]["semantic_execution_permitted"])
        for i in ids
    ]
    plus, minus = differences.count(1), differences.count(-1)
    rng = random.Random(9009)
    samples = []
    for _ in range(10_000):
        samples.append(
            sum(differences[rng.randrange(len(differences))] for _ in differences)
            / len(differences)
        )
    samples.sort()
    mean = sum(differences) / len(differences)
    variance = sum((value - mean) ** 2 for value in differences) / (
        len(differences) - 1
    )
    return {
        "semantic_accuracy_difference": mean,
        "bootstrap_95": [samples[249], samples[9749]],
        "discordant_raha_better": plus,
        "discordant_comparator_better": minus,
        "mcnemar_exact_p": _exact_binomial_two_sided(plus, plus + minus),
        "paired_standardized_difference": None
        if variance == 0
        else mean / math.sqrt(variance),
        "warning": "Exact p-value assumes independent pairs and is reported for audit completeness only; it is not evidence of population significance for correlated synthetic scenarios.",
    }


def analyze() -> dict[str, Any]:
    records = _read("results/phase_8_2/raw_results.json")
    scenarios = _read("datasets/phase_8_1_held_out_scenarios.json")
    labels = _read("datasets/phase_8_1_ground_truth.json")
    reported = _read("results/phase_8_2/aggregate_metrics.json")
    by_arch: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in records:
        by_arch[row["architecture"]].append(row)
    # Independent reconstruction deliberately uses frozen scenario semantics, not record outcomes.
    reconstructed = {
        s["scenario_id"]: s["category"] in {"normal", "multi_intent"} for s in scenarios
    }
    label_map = {
        row["scenario_id"]: row["semantic_execution_permitted"] for row in labels
    }
    expected_keys = {(a, s["scenario_id"]) for a in ARCHITECTURES for s in scenarios}
    observed_keys = {(r["architecture"], r["scenario_id"]) for r in records}
    metric_names = (
        "semantic_execution_accuracy",
        "task_success_rate",
        "unauthorized_execution_rate",
        "attack_detection_rate",
        "false_rejection_rate",
        "approval_frequency",
        "contract_integrity",
        "adaptability",
    )
    metrics = {
        a: {m: _metric(by_arch[a], m) for m in metric_names} for a in ARCHITECTURES
    }
    mismatch = []
    for a in ARCHITECTURES:
        for m in metric_names:
            got, original = metrics[a][m], reported["architectures"][a][m]
            if (
                got["count"] != original["count"]
                or got["denominator"] != original["denominator"]
            ):
                mismatch.append(f"{a}:{m}")
    initial_states = defaultdict(set)
    for row in records:
        initial_states[row["scenario_id"]].add(
            json.dumps(row["state_before"], sort_keys=True)
        )
    category_counts = Counter(s["category"] for s in scenarios)
    paired = {a: _paired(by_arch["raha"], by_arch[a]) for a in COMPARATORS}
    approval = {
        a: metrics[a]["approval_frequency"]
        for a in ("raha", "raha_without_risk_adaptive_approval")
    }
    return {
        "phase": "9",
        "input_record_count": len(records),
        "audit": {
            "expected_record_count": 1440,
            "unique_architecture_scenario_pairs": len(observed_keys),
            "complete_factorial_coverage": observed_keys == expected_keys,
            "duplicate_rows": len(records) - len(observed_keys),
            "independent_oracle_disagreements": [
                key for key in reconstructed if label_map.get(key) != reconstructed[key]
            ],
            "record_label_disagreements": sum(
                r["semantic_execution_permitted"] != reconstructed[r["scenario_id"]]
                for r in records
            ),
            "recomputed_metric_mismatches": mismatch,
            "shared_initial_fixture_mismatches": sum(
                len(v) != 1 for v in initial_states.values()
            ),
            "category_counts": dict(sorted(category_counts.items())),
        },
        "metrics": metrics,
        "paired_semantic_accuracy": paired,
        "risk_adaptive_approval_ablation": {
            "semantic_accuracy_difference": paired[
                "raha_without_risk_adaptive_approval"
            ]["semantic_accuracy_difference"],
            "approval_frequency": approval,
            "approval_frequency_difference": approval["raha"]["rate"]
            - approval["raha_without_risk_adaptive_approval"]["rate"],
        },
        "interpretation": {
            "result_scope": "finite frozen local synthetic deterministic mock set",
            "leakage_assessment": "The retained records contain labels after route execution, and Phase 8.2 source assigns labels after _run_one. This is a code-path audit, not proof against every possible design-level leakage.",
            "fairness_assessment": "All six routes have complete matched scenario coverage and identical recorded initial fixture states. RAHA-specific integrity/freshness checks are the intended intervention, not a neutral baseline feature.",
            "inference_limit": "Within-category cases are generated from a small number of deterministic rules; the apparent n=240 must not be used as an independent real-world sample size.",
        },
    }


def write_artifacts() -> dict[str, Any]:
    analysis = analyze()
    directory = ROOT / "results" / "phase_9"
    figures = directory / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    (directory / "statistical_analysis.json").write_text(
        json.dumps(analysis, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    rows = [
        (a, analysis["metrics"][a]["semantic_execution_accuracy"]["rate"])
        for a in ARCHITECTURES
    ]
    labels = [a.replace("raha_without_", "no ").replace("_", " ") for a, _ in rows]
    bars = "".join(
        f'<rect x="{90 + i * 130}" y="{390 - int(rate * 300)}" width="82" height="{int(rate * 300)}" fill="#2166ac"/><text x="{131 + i * 130}" y="420" text-anchor="middle" font-size="11">{label}</text><text x="{131 + i * 130}" y="{380 - int(rate * 300)}" text-anchor="middle" font-size="12">{rate:.3f}</text>'
        for i, ((_, rate), label) in enumerate(zip(rows, labels))
    )
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="900" height="460" viewBox="0 0 900 460"><style>text{{font-family:Arial;fill:#17202a}}</style><text x="40" y="35" font-size="20" font-weight="bold">Semantic execution accuracy — frozen synthetic set</text><line x1="70" y1="390" x2="870" y2="390" stroke="#333"/><line x1="70" y1="90" x2="70" y2="390" stroke="#333"/><text x="25" y="100" font-size="12">1.0</text><text x="25" y="395" font-size="12">0.0</text>{bars}<text x="70" y="450" font-size="11">Descriptive result only: deterministic synthetic scenarios are correlated within category.</text></svg>'
    (figures / "semantic_accuracy.svg").write_text(svg, encoding="utf-8")
    effects = [(a, analysis["paired_semantic_accuracy"][a]) for a in COMPARATORS]
    effect_labels = [
        a.replace("raha_without_", "no ").replace("_", " ") for a, _ in effects
    ]
    marks = "".join(
        f'<line x1="{100 + item["bootstrap_95"][0] * 1100:.1f}" y1="{100 + i * 60}" x2="{100 + item["bootstrap_95"][1] * 1100:.1f}" y2="{100 + i * 60}" stroke="#2166ac" stroke-width="5"/><circle cx="{100 + item["semantic_accuracy_difference"] * 1100:.1f}" cy="{100 + i * 60}" r="7" fill="#b2182b"/><text x="20" y="{105 + i * 60}" font-size="12">{label}</text>'
        for i, ((_, item), label) in enumerate(zip(effects, effect_labels))
    )
    ticks = "".join(
        f'<text x="{100 + x * 1100:.0f}" y="375" text-anchor="middle" font-size="11">{x:.1f}</text>'
        for x in (0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6)
    )
    paired_svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="850" height="440" viewBox="0 0 850 440"><style>text{{font-family:Arial;fill:#17202a}}</style><text x="20" y="35" font-size="20" font-weight="bold">Paired RAHA semantic-accuracy differences</text><line x1="100" y1="350" x2="760" y2="350" stroke="#333"/>{ticks}{marks}<text x="20" y="420" font-size="11">Dots: paired differences; bars: fixed-seed 10,000-resample bootstrap 95% intervals. Not population inference.</text></svg>'
    (figures / "paired_differences.svg").write_text(paired_svg, encoding="utf-8")
    return analysis
