"""Submit exactly one explicitly approved Phase 2.8 frozen request.

The script performs all fingerprint and configuration checks before creating a
network client.  It never retries, falls back, prices, or executes a service.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "src"))

from raha.experiment_reproducibility import ExperimentApproval, PreparedRequest
from raha.integrated_evaluation import load_cases, summarize
from raha.intent_understanding import IntentUnderstanding
from raha.live_integrated_experiments import (
    LIVE_MODEL,
    MAX_OUTPUT_TOKENS,
    _records_from_outputs,
)
from raha.openai_provider import OpenAIResponsesProvider, OpenAISettings

APPROVED_FINGERPRINT = (
    "2c078accf659d3f4c6391e49fdb50295eca1ff540dfb6b7a7af07ca499eaffcf"
)
RUN_DIRECTORY = (
    ROOT / "results" / "phase_2_8" / "single_live_verification" / "observed_run"
)
PACKAGE_DIRECTORY = ROOT / "results" / "phase_2_8" / "single_live_verification"
CASES_PATH = ROOT / "datasets" / "integrated_experiment_cases.json"


def _frozen_request() -> PreparedRequest:
    payload = json.loads(
        (PACKAGE_DIRECTORY / "outbound_request.json").read_text(encoding="utf-8")
    )
    request = PreparedRequest.from_request(payload)
    manifest = json.loads(
        (PACKAGE_DIRECTORY / "approval_manifest.json").read_text(encoding="utf-8")
    )
    if request.fingerprint_sha256 != APPROVED_FINGERPRINT:
        raise RuntimeError(
            "Frozen request fingerprint does not match the explicit approval; no request was sent."
        )
    if (
        manifest["corrected_request"]["request_fingerprint_sha256"]
        != APPROVED_FINGERPRINT
    ):
        raise RuntimeError(
            "Approval manifest fingerprint does not match the explicit approval; no request was sent."
        )
    return request


def main() -> None:
    frozen = _frozen_request()
    environment = OpenAISettings()
    if (
        not environment.openai_api_key
        or not environment.openai_api_key.get_secret_value()
    ):
        raise RuntimeError("RAHA_OPENAI_API_KEY is required; no request was sent.")
    settings = OpenAISettings(
        openai_api_key=environment.openai_api_key,
        openai_model=LIVE_MODEL,
        openai_max_output_tokens=MAX_OUTPUT_TOKENS,
        openai_max_attempts=1,
        openai_timeout_seconds=environment.openai_timeout_seconds,
    )
    provider = OpenAIResponsesProvider(settings=settings)
    reconstructed = PreparedRequest.from_request(
        provider._request_payload(
            instructions=frozen.payload()["instructions"],
            input_text=frozen.payload()["input"],
            response_model=IntentUnderstanding,
        )
    )
    if reconstructed.canonical_payload != frozen.canonical_payload:
        raise RuntimeError(
            "Provider request differs from frozen bytes; no request was sent."
        )
    case = next(
        case for case in load_cases(CASES_PATH) if case.case_id == "integrated-01"
    )
    result = provider.generate_structured(
        instructions=frozen.payload()["instructions"],
        input_text=frozen.payload()["input"],
        response_model=IntentUnderstanding,
        experiment_approval=ExperimentApproval(
            artifact_directory=RUN_DIRECTORY,
            approved_fingerprint=APPROVED_FINGERPRINT,
        ),
    )
    records = _records_from_outputs((case,), {case.case_id: result.output}, {})
    summary = summarize(records)
    summary.update(
        {
            "result_kind": "measured_live_llm",
            "model": LIVE_MODEL,
            "request_fingerprint_sha256": APPROVED_FINGERPRINT,
            "case_id": case.case_id,
            "failure_count": 0,
            "real_llm_results": "recorded",
            "real_llm_note": "Observed single-request output is recorded in outcome.json.",
            "evaluation_note": "Local post-response evaluation only; no service was executed.",
        }
    )
    RUN_DIRECTORY.mkdir(parents=True, exist_ok=True)
    (RUN_DIRECTORY / "evaluation_record.json").write_text(
        json.dumps(records[0], indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (RUN_DIRECTORY / "evaluation_summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "response": result.output.model_dump(),
                "request_id": result.request_id,
                "response_id": result.response_id,
                "usage": result.usage.model_dump(),
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
