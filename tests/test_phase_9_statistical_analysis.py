from raha.phase_9_statistical_analysis import analyze


def test_phase_9_audits_every_retained_record_without_metric_mismatch():
    result = analyze()
    assert result["input_record_count"] == 1440
    assert result["audit"]["complete_factorial_coverage"] is True
    assert result["audit"]["independent_oracle_disagreements"] == []
    assert result["audit"]["record_label_disagreements"] == 0
    assert result["audit"]["recomputed_metric_mismatches"] == []
    assert (
        result["risk_adaptive_approval_ablation"]["semantic_accuracy_difference"] == 0.0
    )
