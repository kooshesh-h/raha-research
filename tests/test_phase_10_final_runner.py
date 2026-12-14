from raha.phase_10_final_runner import prepare_final_runner, verify_final_runner
from raha.phase_10_live_pilot import PILOT_REQUEST_IDS


def test_final_runner_excludes_pilot_without_rewriting_frozen_protocol(tmp_path):
    manifest = prepare_final_runner(tmp_path)
    assert manifest["counts"] == {
        "frozen_protocol_requests": 1200,
        "pilot_excluded_requests": 5,
        "eligible_new_requests": 1195,
        "architectures_per_request": 6,
        "eligible_paired_evaluation_records": 7170,
    }
    assert not {row["request_id"] for row in manifest["requests"]} & set(
        PILOT_REQUEST_IDS
    )
    assert verify_final_runner(tmp_path)["verified"] is True
