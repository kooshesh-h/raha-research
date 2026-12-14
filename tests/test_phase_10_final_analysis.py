import json

from raha.phase_10_final_analysis import PUBLISHED, regenerate


def test_phase_10_saved_response_replay_matches_published_core_metrics(tmp_path):
    reproduced = regenerate(tmp_path)
    published = json.loads(
        (PUBLISHED / "final_analysis.json").read_text(encoding="utf-8")
    )
    assert reproduced["coverage"] == published["coverage"]
    assert reproduced["reasoning"] == published["reasoning"]
    assert reproduced["architectures"] == published["architectures"]
    assert (
        reproduced["paired_execution_accuracy"]["process_bound"][
            "execution_accuracy_difference"
        ]
        == published["paired_execution_accuracy"]["process_bound"][
            "execution_accuracy_difference"
        ]
    )
