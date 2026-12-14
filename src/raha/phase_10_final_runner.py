"""Approval-gated, resumable collection runner for the Phase 10 final set.

The five observed pilot requests are excluded from new final submissions. This
does not alter the frozen 1,200-request protocol: the manifest records both
that inventory and the 1,195 requests eligible for new submission.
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
from .openai_provider import OpenAIResponsesProvider, OpenAISettings
from .phase_10_live_evaluation import ROOT, _digest, verify_preparation
from .phase_10_live_pilot import PILOT_REQUEST_IDS

FINAL_DIRECTORY = ROOT / "results" / "phase_10_final_benchmark"
OBSERVED_DIRECTORY = ROOT / "results" / "phase_10_final_benchmark_observed"


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _atomic_write(path: Path, value: Any) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_bytes(_canonical(value) + b"\n")
    temporary.replace(path)


def prepare_final_runner(directory: Path | None = None) -> dict[str, Any]:
    """Freeze the final collection plan without constructing a provider."""
    source = ROOT / "results" / "phase_10_live_preparation"
    verified = verify_preparation(source)
    source_manifest = _load(source / "approval_manifest.json")
    source_ids = {row["request_id"] for row in source_manifest["requests"]}
    if not set(PILOT_REQUEST_IDS) <= source_ids:
        raise ValueError("pilot_exclusion_ids_missing_from_frozen_inventory")
    eligible = [
        row
        for row in source_manifest["requests"]
        if row["request_id"] not in PILOT_REQUEST_IDS
    ]
    amendment = ROOT / "docs" / "PHASE_10_PROTOCOL_AMENDMENT.md"
    observed_evaluator = ROOT / "src" / "raha" / "phase_10_observed_evaluation.py"
    directory = directory or FINAL_DIRECTORY
    directory.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, Any] = {
        "status": "awaiting_explicit_final_fingerprint_approval",
        "live_requests_authorized": False,
        "phase": "10_final_collection",
        "source_approval_fingerprint_sha256": verified["approval_fingerprint_sha256"],
        "counts": {
            "frozen_protocol_requests": len(source_manifest["requests"]),
            "pilot_excluded_requests": len(PILOT_REQUEST_IDS),
            "eligible_new_requests": len(eligible),
            "architectures_per_request": 6,
            "eligible_paired_evaluation_records": len(eligible) * 6,
        },
        "pilot_exclusion": {
            "request_ids": list(PILOT_REQUEST_IDS),
            "reason": "pilot artifacts are explicitly outside the final benchmark",
        },
        "submission_settings": {
            "credential_variable": "RAHA_OPENAI_API_KEY",
            "store": False,
            "retries": 0,
            "timeout_seconds": 30,
            "max_output_tokens": 500,
        },
        "duplicate_prevention": "IDs are atomically reserved before every outbound attempt; a reserved ID is never resent, including after failure or interruption.",
        "failure_preservation": "Every caught provider exception is saved as a per-request outcome with a redacted diagnostic; reservation remains permanent.",
        "evaluation_guard": "No paired architecture record is emitted by this collector. Final local evaluation must call phase_10_observed_evaluation.evaluate_observed_interpretation with the schema-valid parsed response; it must not supply scenario service_id, intent_resolved, requested_goal_count, category, or fault to an architecture decision.",
        "revised_protocol_sha256": {
            "amendment": hashlib.sha256(amendment.read_bytes()).hexdigest(),
            "observed_evaluation_implementation": hashlib.sha256(
                observed_evaluator.read_bytes()
            ).hexdigest(),
        },
        "requests": eligible,
    }
    manifest["final_approval_fingerprint_sha256"] = _digest(manifest)
    _atomic_write(directory / "final_approval_manifest.json", manifest)
    (directory / "final_approval_fingerprint.txt").write_text(
        manifest["final_approval_fingerprint_sha256"] + "\n", encoding="utf-8"
    )
    return manifest


def verify_final_runner(directory: Path | None = None) -> dict[str, Any]:
    directory = directory or FINAL_DIRECTORY
    manifest = _load(directory / "final_approval_manifest.json")
    truth = {
        row["scenario_id"]: row
        for row in _load(
            ROOT
            / "results"
            / "phase_10_live_preparation"
            / "reasoning_ground_truth.json"
        )
    }
    claimed = manifest.pop("final_approval_fingerprint_sha256")
    if (
        claimed != _digest(manifest)
        or (directory / "final_approval_fingerprint.txt")
        .read_text(encoding="utf-8")
        .strip()
        != claimed
    ):
        raise ValueError("final_approval_manifest_fingerprint_mismatch")
    source = verify_preparation()
    if (
        manifest["source_approval_fingerprint_sha256"]
        != source["approval_fingerprint_sha256"]
    ):
        raise ValueError("final_source_approval_fingerprint_mismatch")
    ids = [row["request_id"] for row in manifest["requests"]]
    if len(ids) != len(set(ids)) or set(ids) & set(PILOT_REQUEST_IDS):
        raise ValueError("final_request_inventory_invalid")
    if (
        manifest["counts"]["eligible_new_requests"] != len(ids)
        or manifest["counts"]["eligible_paired_evaluation_records"] != len(ids) * 6
    ):
        raise ValueError("final_request_count_inconsistent")
    for row in manifest["requests"]:
        payload = _load(
            ROOT
            / "results"
            / "phase_10_live_preparation"
            / "requests"
            / f"{row['request_id']}.json"
        )
        if _digest(payload) != row["request_fingerprint_sha256"]:
            raise ValueError(f"final_request_fingerprint_mismatch:{row['request_id']}")
    return {
        "verified": True,
        "final_approval_fingerprint_sha256": claimed,
        **manifest["counts"],
        "live_requests_authorized": False,
    }


def _reserve(ledger: Path, request_id: str) -> None:
    used = _load(ledger) if ledger.exists() else {"reserved_request_ids": []}
    if request_id in used["reserved_request_ids"]:
        raise ValueError(f"duplicate_request_prevented:{request_id}")
    used["reserved_request_ids"].append(request_id)
    _atomic_write(ledger, used)


def _reserved_ids(ledger: Path) -> set[str]:
    return set(_load(ledger)["reserved_request_ids"]) if ledger.exists() else set()


def run_final_collection(
    *, approved_fingerprint: str, directory: Path | None = None
) -> dict[str, Any]:
    """Collect only approved, unreserved requests; no retries are attempted."""
    directory = directory or FINAL_DIRECTORY
    verification = verify_final_runner(directory)
    if approved_fingerprint != verification["final_approval_fingerprint_sha256"]:
        raise ValueError("explicit_final_fingerprint_approval_required")
    manifest = _load(directory / "final_approval_manifest.json")
    truth = {
        row["scenario_id"]: row
        for row in _load(
            ROOT
            / "results"
            / "phase_10_live_preparation"
            / "reasoning_ground_truth.json"
        )
    }
    OBSERVED_DIRECTORY.mkdir(parents=True, exist_ok=True)
    ledger = OBSERVED_DIRECTORY / "submitted_request_ids.json"
    provider = OpenAIResponsesProvider(
        settings=OpenAISettings(
            openai_max_attempts=1,
            openai_timeout_seconds=30,
            openai_max_output_tokens=500,
        )
    )
    completed: list[str] = []
    for row in manifest["requests"]:
        request_id = row["request_id"]
        request_directory = OBSERVED_DIRECTORY / request_id
        if (request_directory / "outcome.json").exists():
            completed.append(request_id)
            continue
        # A reservation without an outcome is intentionally not resent: an
        # interruption after reservation leaves an auditable, manual-review
        # checkpoint instead of risking a duplicate provider request.
        if request_id in _reserved_ids(ledger):
            raise ValueError(
                f"reserved_request_missing_outcome_manual_reconciliation_required:{request_id}"
            )
        _reserve(ledger, request_id)
        started = time.perf_counter()
        try:
            payload = _load(
                ROOT
                / "results"
                / "phase_10_live_preparation"
                / "requests"
                / f"{request_id}.json"
            )
            response = provider._client.responses.create(**payload)
            try:
                parsed = IntentUnderstanding.model_validate_json(
                    getattr(response, "output_text", None) or ""
                )
                validation = {
                    "schema_valid": True,
                    "exact_oracle_match": parsed.model_dump(mode="json")
                    == truth[row["scenario_id"]]["expected_output"],
                }
            except Exception as error:
                validation = {
                    "schema_valid": False,
                    "exact_oracle_match": False,
                    "error_type": type(error).__name__,
                }
            outcome = {
                "request_id": request_id,
                "request_fingerprint_sha256": row["request_fingerprint_sha256"],
                "status": "response_received",
                "http_request_id": getattr(response, "_request_id", None),
                "responses_api_response_id": getattr(response, "id", None),
                "latency_ms": (time.perf_counter() - started) * 1000,
                "token_usage": provider._usage_from_response(response).model_dump(),
                "validation": validation,
                "raw_response": response.model_dump(mode="json"),
            }
        except Exception as error:
            outcome = {
                "request_id": request_id,
                "request_fingerprint_sha256": row["request_fingerprint_sha256"],
                "status": "provider_failure",
                "latency_ms": (time.perf_counter() - started) * 1000,
                "failure": OpenAIResponsesProvider._safe_error_diagnostic(error),
            }
        request_directory.mkdir(exist_ok=False)
        _atomic_write(request_directory / "outcome.json", outcome)
        completed.append(request_id)
        _atomic_write(
            OBSERVED_DIRECTORY / "checkpoint.json",
            {
                "final_approval_fingerprint_sha256": verification[
                    "final_approval_fingerprint_sha256"
                ],
                "completed_request_ids": completed,
            },
        )
    result = {
        "final_approval_fingerprint_sha256": verification[
            "final_approval_fingerprint_sha256"
        ],
        "completed_request_ids": completed,
        "python": sys.version,
        "platform": platform.platform(),
        "result_scope": "final collection only; local evaluation is separately guarded against leakage",
    }
    _atomic_write(OBSERVED_DIRECTORY / "run_manifest.json", result)
    return result
