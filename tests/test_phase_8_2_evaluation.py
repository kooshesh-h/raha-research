from raha.phase_8_2_evaluation import run, verify_frozen


def test_phase_8_2_verifies_and_preserves_every_outcome(tmp_path):
    assert verify_frozen()["verified"] is True
    result = run(tmp_path)
    assert result["manifest"]["record_count"] == 1440
    assert result["manifest"]["llm_trials"]["planned_record_count"] == 4800
    assert result["manifest"]["llm_trials"]["status"] == "prepared_not_submitted"
    assert (tmp_path / "raw_results.csv").is_file()
    assert set(result["summary"]["architectures"]) == {
        "process_bound",
        "highly_autonomous",
        "fixed_human_approval",
        "raha",
        "raha_without_diec",
        "raha_without_risk_adaptive_approval",
    }
