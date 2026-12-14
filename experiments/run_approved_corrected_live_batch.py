"""Run the specifically approved Phase 2.9 frozen synthetic batch exactly once."""

from __future__ import annotations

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
    run_approved_batch,
)
from raha.openai_provider import OpenAIResponsesProvider, OpenAISettings

BATCH_DIRECTORY = ROOT / "results" / "phase_2_9" / "corrected_live_batch"
CASES_PATH = ROOT / "datasets" / "integrated_experiment_cases.json"
APPROVED_BATCH_FINGERPRINT = (
    "3d6b01b36b7db54a25781bf4ee29a8877a6d5b6ad1df4992d7b4529e66a94cd8"
)


def _observations(records: tuple[dict[str, object], ...]) -> list[dict[str, object]]:
    manifest = json.loads(
        (BATCH_DIRECTORY / "batch_manifest.json").read_text(encoding="utf-8")
    )
    fingerprints = {
        item["case_id"]: item["request_fingerprint_sha256"]
        for item in manifest["requests"]
    }
    rows: list[dict[str, object]] = []
    for record in records:
        case_id = str(record["case_id"])
        outcome_path = BATCH_DIRECTORY / "outcomes" / case_id / "outcome.json"
        outcome = (
            json.loads(outcome_path.read_text(encoding="utf-8"))
            if outcome_path.is_file()
            else {}
        )
        usage = outcome.get("token_usage", {})
        validation = outcome.get("validation", {})
        diagnostic = validation.get("error_diagnostic", {})
        rows.append(
            {
                "case_id": case_id,
                "request_fingerprint_sha256": fingerprints[case_id],
                "failure": record["failure"],
                "latency_ms": outcome.get("latency_ms"),
                "input_tokens": usage.get("input_tokens"),
                "output_tokens": usage.get("output_tokens"),
                "total_tokens": usage.get("total_tokens"),
                "validation_passed": validation.get("passed"),
                "validation_error": validation.get("error"),
                "diagnostic_exception_type": diagnostic.get("exception_type"),
                "diagnostic_http_status": diagnostic.get("http_status"),
                "diagnostic_api_error_code": diagnostic.get("api_error_code"),
                "diagnostic_sanitized_message": diagnostic.get("sanitized_message"),
                "http_request_id": outcome.get("http_request_id"),
                "responses_api_response_id": outcome.get("responses_api_response_id"),
                "outcome_recorded": outcome_path.is_file(),
            }
        )
    return rows


def _export_observations(rows: list[dict[str, object]]) -> None:
    (BATCH_DIRECTORY / "live_request_observations.json").write_text(
        json.dumps(rows, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    with (BATCH_DIRECTORY / "live_request_observations.csv").open(
        "w", newline="", encoding="utf-8"
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]) if rows else [])
        writer.writeheader()
        writer.writerows(rows)


def _export_comparison(mock: dict[str, object], live: dict[str, object]) -> None:
    metric_names = (
        "case_count",
        "intent_accuracy",
        "service_selection_precision",
        "service_selection_recall",
        "workflow_validity_accuracy",
        "goal_coverage",
        "rejection_accuracy",
        "failure_count",
    )
    metrics = [
        {
            "metric": name,
            "deterministic_mock": mock.get(name),
            "measured_live_llm": live.get(name),
        }
        for name in metric_names
    ]
    payload = {
        "deterministic_mock_summary": mock,
        "measured_live_llm_summary": live,
        "metrics": metrics,
        "note": "The deterministic mock is a simulated oracle baseline; live values are observed measurements.",
    }
    (BATCH_DIRECTORY / "live_vs_mock_comparison.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    with (BATCH_DIRECTORY / "live_vs_mock_comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as handle:
        writer = csv.DictWriter(
            handle, fieldnames=["metric", "deterministic_mock", "measured_live_llm"]
        )
        writer.writeheader()
        writer.writerows(metrics)


def main() -> None:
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
        batch_directory=BATCH_DIRECTORY,
        approval=BatchApproval(APPROVED_BATCH_FINGERPRINT),
        provider=OpenAIResponsesProvider(settings=frozen_settings),
    )
    observations = _observations(records)
    _export_observations(observations)
    _export_comparison(
        summarize(run_offline(cases)),
        json.loads(
            (BATCH_DIRECTORY / "live_evaluation_summary.json").read_text(
                encoding="utf-8"
            )
        ),
    )
    print(
        json.dumps(
            {
                "case_count": len(records),
                "failure_count": sum(
                    record["failure"] is not None for record in records
                ),
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
