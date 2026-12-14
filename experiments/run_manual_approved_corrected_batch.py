"""Manually submit a freshly approved frozen Phase 2.9 batch outside Codex.

The operator must provide the exact, newly approved batch fingerprint.  This
script never reuses or overwrites the historical batch directory.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "src"))

from raha.integrated_evaluation import load_cases, run_offline, summarize
from raha.live_integrated_experiments import (
    LIVE_MODEL,
    MAX_OUTPUT_TOKENS,
    BatchApproval,
    create_append_only_approved_run,
    run_approved_batch,
)
from raha.openai_provider import OpenAIResponsesProvider, OpenAISettings

FROZEN_BATCH_DIRECTORY = ROOT / "results" / "phase_2_9" / "corrected_live_batch"
OUTPUT_ROOT = ROOT / "results" / "phase_2_9" / "manual_approved_runs"
CASES_PATH = ROOT / "datasets" / "integrated_experiment_cases.json"


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--approved-batch-fingerprint",
        required=True,
        help="Exact fingerprint explicitly approved for this new run.",
    )
    parser.add_argument(
        "--run-id", help="Optional unique audit run ID; an existing ID is rejected."
    )
    return parser.parse_args()


def _export_observations(
    run_directory: Path, records: tuple[dict[str, object], ...]
) -> None:
    manifest = json.loads(
        (run_directory / "batch_manifest.json").read_text(encoding="utf-8")
    )
    fingerprints = {
        row["case_id"]: row["request_fingerprint_sha256"]
        for row in manifest["requests"]
    }
    rows = []
    for record in records:
        case_id = str(record["case_id"])
        outcome_path = run_directory / "outcomes" / case_id / "outcome.json"
        outcome = (
            json.loads(outcome_path.read_text(encoding="utf-8"))
            if outcome_path.is_file()
            else {}
        )
        diagnostic = outcome.get("validation", {}).get("error_diagnostic", {})
        rows.append(
            {
                "case_id": case_id,
                "request_fingerprint_sha256": fingerprints[case_id],
                "failure": record["failure"],
                "latency_ms": outcome.get("latency_ms"),
                "validation_passed": outcome.get("validation", {}).get("passed"),
                "diagnostic_exception_type": diagnostic.get("exception_type"),
                "diagnostic_http_status": diagnostic.get("http_status"),
                "diagnostic_api_error_code": diagnostic.get("api_error_code"),
                "diagnostic_sanitized_message": diagnostic.get("sanitized_message"),
                "http_request_id": outcome.get("http_request_id"),
                "responses_api_response_id": outcome.get("responses_api_response_id"),
            }
        )
    (run_directory / "live_request_observations.json").write_text(
        json.dumps(rows, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    with (run_directory / "live_request_observations.csv").open(
        "w", newline="", encoding="utf-8"
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]) if rows else [])
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    args = _arguments()
    approval = BatchApproval(args.approved_batch_fingerprint)
    run = create_append_only_approved_run(
        frozen_batch_directory=FROZEN_BATCH_DIRECTORY,
        output_root=OUTPUT_ROOT,
        approval=approval,
        run_id=args.run_id,
    )
    cases = load_cases(CASES_PATH)
    settings_from_env = OpenAISettings()
    if (
        not settings_from_env.openai_api_key
        or not settings_from_env.openai_api_key.get_secret_value()
    ):
        raise RuntimeError("RAHA_OPENAI_API_KEY is required; no request was submitted.")
    frozen_settings = OpenAISettings(
        openai_api_key=settings_from_env.openai_api_key,
        openai_model=LIVE_MODEL,
        openai_max_output_tokens=MAX_OUTPUT_TOKENS,
        openai_max_attempts=1,
        openai_timeout_seconds=settings_from_env.openai_timeout_seconds,
    )
    records = run_approved_batch(
        cases,
        batch_directory=run.directory,
        approval=approval,
        provider=OpenAIResponsesProvider(settings=frozen_settings),
    )
    _export_observations(run.directory, records)
    summary = json.loads(
        (run.directory / "live_evaluation_summary.json").read_text(encoding="utf-8")
    )
    (run.directory / "offline_mock_summary.json").write_text(
        json.dumps(summarize(run_offline(cases)), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "run_id": run.run_id,
                "run_directory": str(run.directory),
                "case_count": len(records),
                "failure_count": summary["failure_count"],
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
