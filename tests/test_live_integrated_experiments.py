import json
from pathlib import Path

import pytest

from raha.experiment_reproducibility import ExperimentFingerprintMismatchError
from raha.integrated_evaluation import load_cases
from raha.live_integrated_experiments import (
    LIVE_MODEL,
    BatchApproval,
    build_request,
    create_append_only_approved_run,
    prepare_batch,
    prepare_corrected_batch,
    run_approved_batch,
)

ROOT = Path(__file__).parents[1]


def test_live_batch_freezes_thirty_hidden_oracle_requests(tmp_path):
    cases_path = ROOT / "datasets" / "integrated_experiment_cases.json"
    cases = load_cases(cases_path)
    manifest = prepare_batch(cases, cases_path=cases_path, output_directory=tmp_path)
    assert manifest["planned_request_count"] == 30
    assert manifest["frozen"]["model"] == LIVE_MODEL
    assert len(manifest["batch_fingerprint_sha256"]) == 64
    assert len(manifest["requests"]) == 30
    request_text = (tmp_path / "requests" / "integrated-01.request.json").read_text(
        encoding="utf-8"
    )
    assert "expected_services" not in request_text
    assert "expected_valid" not in request_text
    payload = json.loads(request_text)
    assert payload == build_request(cases[0]).payload()
    assert payload["store"] is False


def test_batch_submission_rejects_wrong_batch_fingerprint_before_provider_use(tmp_path):
    cases_path = ROOT / "datasets" / "integrated_experiment_cases.json"
    cases = load_cases(cases_path)
    prepare_batch(cases, cases_path=cases_path, output_directory=tmp_path)
    with pytest.raises(ExperimentFingerprintMismatchError):
        run_approved_batch(
            cases,
            batch_directory=tmp_path,
            approval=BatchApproval("0" * 64),
            provider=object(),
        )


def test_append_only_run_requires_fresh_approval_and_preserves_frozen_requests(
    tmp_path,
):
    cases_path = ROOT / "datasets" / "integrated_experiment_cases.json"
    source = tmp_path / "frozen"
    manifest = prepare_batch(
        load_cases(cases_path), cases_path=cases_path, output_directory=source
    )
    approval = BatchApproval(manifest["batch_fingerprint_sha256"])
    run = create_append_only_approved_run(
        frozen_batch_directory=source,
        output_root=tmp_path / "runs",
        approval=approval,
        run_id="run-0001",
    )
    assert run.directory.name == "run-0001"
    assert (run.directory / "batch_manifest.json").read_bytes() == (
        source / "batch_manifest.json"
    ).read_bytes()
    assert (run.directory / "requests" / "integrated-01.request.json").read_bytes() == (
        source / "requests" / "integrated-01.request.json"
    ).read_bytes()
    with pytest.raises(FileExistsError):
        create_append_only_approved_run(
            frozen_batch_directory=source,
            output_root=tmp_path / "runs",
            approval=approval,
            run_id="run-0001",
        )
    with pytest.raises(ExperimentFingerprintMismatchError):
        create_append_only_approved_run(
            frozen_batch_directory=source,
            output_root=tmp_path / "other-runs",
            approval=BatchApproval("0" * 64),
            run_id="run-0002",
        )
