from pathlib import Path

from raha.integrated_evaluation import (
    export_results,
    load_cases,
    run_offline,
    summarize,
)

ROOT = Path(__file__).parents[1]


def test_thirty_integrated_synthetic_scenarios_and_exports(tmp_path):
    cases = load_cases(ROOT / "datasets" / "integrated_experiment_cases.json")
    assert len(cases) == 30
    assert {
        "ambiguous",
        "multi_goal",
        "unauthorized",
        "adversarial",
        "unsupported",
    }.issubset({case.category for case in cases})
    records = run_offline(cases)
    summary = export_results(
        records,
        tmp_path,
        cases_path=ROOT / "datasets" / "integrated_experiment_cases.json",
    )
    assert summary["result_kind"] == "simulated_deterministic_mock"
    assert summary["real_llm_results"] is None
    assert (tmp_path / "integrated_evaluation.json").is_file()
    assert (tmp_path / "integrated_evaluation.csv").is_file()
    assert (tmp_path / "live_experiment_manifest.json").is_file()
    assert len((tmp_path / "live_experiment_fingerprint.txt").read_text().strip()) == 64


def test_summary_separates_mock_and_real_results():
    cases = load_cases(ROOT / "datasets" / "integrated_experiment_cases.json")
    summary = summarize(run_offline(cases))
    assert summary["case_count"] == 30
    assert summary["real_llm_results"] is None
