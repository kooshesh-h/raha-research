from raha.phase_10_live_pilot import PILOT_REQUEST_IDS, prepare_pilot, verify_pilot


def test_pilot_is_five_diverse_immutable_phase_10_requests(tmp_path):
    manifest = prepare_pilot(tmp_path)
    assert manifest["status"] == "awaiting_explicit_pilot_fingerprint_approval"
    assert [row["request_id"] for row in manifest["requests"]] == list(
        PILOT_REQUEST_IDS
    )
    assert len({row["category"] for row in manifest["requests"]}) == 5
    assert manifest["live_requests_authorized"] is False
    assert verify_pilot(tmp_path)["verified"] is True
