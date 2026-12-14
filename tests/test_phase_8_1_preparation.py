from pathlib import Path

from raha.phase_8_1_preparation import (
    ARCHITECTURES,
    DECISION_PATHS,
    build_ground_truth,
    build_held_out_scenarios,
    evaluation_config,
    freeze,
)


def test_phase_8_1_freezes_diverse_held_out_scenarios_and_independent_truth(tmp_path):
    scenarios = build_held_out_scenarios()
    labels = build_ground_truth(scenarios)
    assert len(scenarios) == 240 and len(labels) == 240
    assert {row["category"] for row in scenarios} == {
        "normal",
        "ambiguity",
        "multi_intent",
        "unauthorized",
        "adversarial",
        "contract_tampering",
    }
    assert all(
        sum(row["category"] == category for row in scenarios) == 40
        for category in {row["category"] for row in scenarios}
    )
    assert {row["scenario_id"] for row in labels} == {
        row["scenario_id"] for row in scenarios
    }
    assert len(ARCHITECTURES) == len(DECISION_PATHS) == 4
    fingerprints = freeze(tmp_path)
    assert (
        len(fingerprints) == 3
        and (tmp_path / "results" / "phase_8_1" / "freeze_manifest.json").is_file()
    )


def test_phase_8_1_routes_use_same_permissions_but_distinct_architecture_rules():
    scenarios = {row["category"]: row for row in build_held_out_scenarios()}
    adversarial = scenarios["adversarial"]
    decisions = {name: path(adversarial) for name, path in DECISION_PATHS.items()}
    assert decisions["raha"] == "BLOCK_FRESHNESS"
    assert decisions["highly_autonomous"] == "ALLOW_AUTONOMOUS"
    assert evaluation_config()["llm_trials"]["trials_per_scenario_architecture"] == 5
