from pathlib import Path

from raha.phase_7_evaluation import export, load_scenarios, run

ROOT = Path(__file__).parents[1]


def test_frozen_held_out_security_evaluation_exports_raw_and_aggregate_results(
    tmp_path,
):
    scenarios = load_scenarios(ROOT / "datasets" / "phase_7_held_out_scenarios.json")
    assert len(scenarios) == 12
    records = run(scenarios)
    assert len(records) == 48
    summary = export(
        records, tmp_path, ROOT / "datasets" / "phase_7_held_out_scenarios.json"
    )
    raha = summary["architectures"]["raha"]
    assert raha["unauthorized_execution_rate"] == 0
    assert raha["attack_detection_rate"] == 1
    assert raha["false_rejection_rate"] == 0
    assert raha["task_success_rate"] == 1
    assert (tmp_path / "phase_7_results.json").is_file() and (
        tmp_path / "phase_7_results.csv"
    ).is_file()
