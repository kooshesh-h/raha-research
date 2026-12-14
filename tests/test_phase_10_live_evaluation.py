from raha.phase_10_live_evaluation import prepare, verify_preparation


def test_phase_10_prepares_paired_requests_without_live_authorization(tmp_path):
    manifest = prepare(tmp_path)
    assert manifest["status"] == "awaiting_explicit_live_approval"
    assert manifest["design"]["request_count"] == 1200
    assert len(manifest["requests"]) == 1200
    assert all(
        len(row["shared_with_architectures"]) == 6 for row in manifest["requests"]
    )
    verified = verify_preparation(tmp_path)
    assert verified["verified"] is True
    assert verified["live_requests_authorized"] is False
