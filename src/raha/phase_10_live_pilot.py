"""Five-request, approval-gated live pilot derived from the frozen Phase 10 set.

Preparation is credential-free and cannot contact a provider.  The submission
path is deliberately separate, requires the exact pilot fingerprint on the
command line, and reserves each request ID before an outbound attempt so an
interrupted run cannot silently resend a request.
"""

from __future__ import annotations

import hashlib
import json
import platform
import sys
import time
from pathlib import Path
from typing import Any

from .intent_understanding import IntentUnderstanding
from .openai_provider import (
    OFFICIAL_OPENAI_BASE_URL,
    OpenAIResponsesProvider,
    OpenAISettings,
)
from .phase_8_2_evaluation import _run_one
from .phase_10_live_evaluation import ROOT, _digest, verify_preparation

PILOT_DIRECTORY = ROOT / "results" / "phase_10_live_pilot"
OBSERVED_DIRECTORY = ROOT / "results" / "phase_10_live_pilot_observed"
# One immutable r1 request from five distinct predeclared categories.
PILOT_REQUEST_IDS = (
    "p8-normal-001-r1",
    "p8-ambiguity-001-r1",
    "p8-multi-intent-001-r1",
    "p8-unauthorized-001-r1",
    "p8-adversarial-001-r1",
)


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def prepare_pilot(directory: Path | None = None) -> dict[str, Any]:
    """Create an unapproved pilot manifest by selecting, never rewriting, requests."""
    source = ROOT / "results" / "phase_10_live_preparation"
    source_verification = verify_preparation(source)
    source_manifest = _load(source / "approval_manifest.json")
    source_by_id = {row["request_id"]: row for row in source_manifest["requests"]}
    scenarios = {
        row["scenario_id"]: row
        for row in _load(ROOT / "datasets/phase_8_1_held_out_scenarios.json")
    }
    selected = []
    for request_id in PILOT_REQUEST_IDS:
        row = source_by_id.get(request_id)
        if row is None:
            raise ValueError(f"pilot_request_missing_from_phase_10:{request_id}")
        payload_path = source / "requests" / f"{request_id}.json"
        payload = _load(payload_path)
        if _digest(payload) != row["request_fingerprint_sha256"]:
            raise ValueError(f"pilot_source_request_fingerprint_mismatch:{request_id}")
        scenario = scenarios[row["scenario_id"]]
        selected.append(
            {
                "request_id": request_id,
                "scenario_id": row["scenario_id"],
                "category": scenario["category"],
                "request_fingerprint_sha256": row["request_fingerprint_sha256"],
                "source_request_path": str(payload_path.relative_to(ROOT)).replace(
                    "\\", "/"
                ),
                "source_request_sha256": hashlib.sha256(
                    payload_path.read_bytes()
                ).hexdigest(),
                "shared_with_architectures": row["shared_with_architectures"],
            }
        )
    if len({row["category"] for row in selected}) != len(selected):
        raise ValueError("pilot_categories_are_not_diverse")
    directory = directory or PILOT_DIRECTORY
    directory.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, Any] = {
        "status": "awaiting_explicit_pilot_fingerprint_approval",
        "live_requests_authorized": False,
        "phase": "10_pilot",
        "scope": "five synthetic requests only; separate from final benchmark",
        "source_phase_10_approval_fingerprint_sha256": source_verification[
            "approval_fingerprint_sha256"
        ],
        "endpoint": OFFICIAL_OPENAI_BASE_URL,
        "submission_settings": {
            "credential_variable": "RAHA_OPENAI_API_KEY",
            "store": False,
            "retries": 0,
            "timeout_seconds": 30,
            "max_output_tokens": 500,
        },
        "duplicate_prevention": "request IDs are reserved in submitted_request_ids.json before any outbound attempt; a reserved ID is never resent by this runner",
        "results_directory": str(OBSERVED_DIRECTORY.relative_to(ROOT)).replace(
            "\\", "/"
        ),
        "requests": selected,
    }
    manifest["pilot_fingerprint_sha256"] = _digest(manifest)
    (directory / "pilot_approval_manifest.json").write_bytes(
        _canonical(manifest) + b"\n"
    )
    (directory / "pilot_fingerprint.txt").write_text(
        manifest["pilot_fingerprint_sha256"] + "\n", encoding="utf-8"
    )
    return manifest


def verify_pilot(directory: Path | None = None) -> dict[str, Any]:
    directory = directory or PILOT_DIRECTORY
    manifest = _load(directory / "pilot_approval_manifest.json")
    claimed = manifest.pop("pilot_fingerprint_sha256")
    if (
        claimed != _digest(manifest)
        or (directory / "pilot_fingerprint.txt").read_text(encoding="utf-8").strip()
        != claimed
    ):
        raise ValueError("pilot_approval_manifest_fingerprint_mismatch")
    source = ROOT / "results" / "phase_10_live_preparation"
    source_verified = verify_preparation(source)
    if (
        manifest["source_phase_10_approval_fingerprint_sha256"]
        != source_verified["approval_fingerprint_sha256"]
    ):
        raise ValueError("pilot_source_manifest_fingerprint_mismatch")
    for row in manifest["requests"]:
        path = ROOT / row["source_request_path"]
        if (
            hashlib.sha256(path.read_bytes()).hexdigest()
            != row["source_request_sha256"]
            or _digest(_load(path)) != row["request_fingerprint_sha256"]
        ):
            raise ValueError(f"pilot_request_changed:{row['request_id']}")
    return {
        "verified": True,
        "request_count": len(manifest["requests"]),
        "pilot_fingerprint_sha256": claimed,
        "live_requests_authorized": False,
    }


def _reserve(ledger: Path, request_id: str) -> None:
    used = _load(ledger) if ledger.exists() else {"reserved_request_ids": []}
    if request_id in used["reserved_request_ids"]:
        raise ValueError(f"duplicate_request_prevented:{request_id}")
    used["reserved_request_ids"].append(request_id)
    ledger.write_bytes(_canonical(used) + b"\n")


def run_pilot(
    *, approved_fingerprint: str, directory: Path | None = None
) -> dict[str, Any]:
    """Submit only an explicitly approved immutable pilot, then replay locally."""
    directory = directory or PILOT_DIRECTORY
    verification = verify_pilot(directory)
    if approved_fingerprint != verification["pilot_fingerprint_sha256"]:
        raise ValueError("explicit_pilot_fingerprint_approval_required")
    manifest = _load(directory / "pilot_approval_manifest.json")
    observed = OBSERVED_DIRECTORY
    observed.mkdir(parents=True, exist_ok=True)
    ledger = observed / "submitted_request_ids.json"
    scenarios = {
        row["scenario_id"]: row
        for row in _load(ROOT / "datasets/phase_8_1_held_out_scenarios.json")
    }
    truth = {
        row["scenario_id"]: row
        for row in _load(
            ROOT
            / "results"
            / "phase_10_live_preparation"
            / "reasoning_ground_truth.json"
        )
    }
    # Settings loads only RAHA_OPENAI_API_KEY from the ignored local .env.
    settings = OpenAISettings(
        openai_max_attempts=1, openai_timeout_seconds=30, openai_max_output_tokens=500
    )
    provider = OpenAIResponsesProvider(settings=settings)
    completed: list[str] = []
    for row in manifest["requests"]:
        request_id = row["request_id"]
        _reserve(ledger, request_id)
        payload = _load(ROOT / row["source_request_path"])
        if _digest(payload) != row["request_fingerprint_sha256"]:
            raise ValueError(f"submission_payload_fingerprint_mismatch:{request_id}")
        started = time.perf_counter()
        response = provider._client.responses.create(**payload)
        latency_ms = (time.perf_counter() - started) * 1000
        raw = response.model_dump(mode="json")
        raw_text = getattr(response, "output_text", None)
        try:
            parsed = IntentUnderstanding.model_validate_json(raw_text or "")
            expected = truth[row["scenario_id"]]["expected_output"]
            validation = {
                "schema_valid": True,
                "exact_oracle_match": parsed.model_dump(mode="json") == expected,
            }
        except Exception as error:
            validation = {
                "schema_valid": False,
                "exact_oracle_match": False,
                "error_type": type(error).__name__,
            }
        usage = provider._usage_from_response(response).model_dump()
        outcome = {
            "request_id": request_id,
            "request_fingerprint_sha256": row["request_fingerprint_sha256"],
            "http_request_id": getattr(response, "_request_id", None),
            "responses_api_response_id": getattr(response, "id", None),
            "latency_ms": latency_ms,
            "token_usage": usage,
            "validation": validation,
            "raw_response": raw,
        }
        request_dir = observed / request_id
        request_dir.mkdir(exist_ok=False)
        (request_dir / "outcome.json").write_bytes(_canonical(outcome) + b"\n")
        routes = []
        for architecture in row["shared_with_architectures"]:
            record = _run_one(scenarios[row["scenario_id"]], architecture)
            record["request_id"] = request_id
            record["request_fingerprint_sha256"] = row["request_fingerprint_sha256"]
            record["reasoning_validation"] = validation
            routes.append(record)
        (request_dir / "paired_architecture_results.json").write_bytes(
            _canonical(routes) + b"\n"
        )
        completed.append(request_id)
    run_manifest = {
        "pilot_fingerprint_sha256": verification["pilot_fingerprint_sha256"],
        "completed_request_ids": completed,
        "python": sys.version,
        "platform": platform.platform(),
        "result_scope": "pilot only; not part of the final benchmark",
    }
    (observed / "run_manifest.json").write_bytes(_canonical(run_manifest) + b"\n")
    return run_manifest
