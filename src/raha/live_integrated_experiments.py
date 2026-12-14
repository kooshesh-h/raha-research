"""Approval-gated live preparation for Phase 2.7 integrated experiments.

Preparation is credential-free and does not instantiate a network client.
Expected outcomes remain in the local case oracle and are never included in an
outbound payload. Submission is deliberately a separate, batch-approved step.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import shutil
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from .experiment_reproducibility import (
    ExperimentApproval,
    ExperimentFingerprintMismatchError,
    PreparedRequest,
    canonical_json,
)
from .integrated_evaluation import (
    IntegratedExperimentCase,
    _selection_counts,
    summarize,
)
from .intent_understanding import INTENT_INSTRUCTIONS, IntentUnderstanding
from .openai_provider import OpenAIResponsesProvider
from .service_catalog import build_ecommerce_catalog
from .service_selection import DynamicServiceSelector
from .workflow_synthesis import WorkflowSynthesizer

LIVE_MODEL = "gpt-5.4-mini-2026-03-17"
MAX_OUTPUT_TOKENS = 500
EVALUATION_CRITERIA = {
    "intent_accuracy": "Exact typed equality with the hidden researcher-authored IntentUnderstanding oracle.",
    "service_selection_precision_recall": "Top-one selection per goal compared to hidden expected service IDs.",
    "workflow_validity": "Synthesized graph validation equals the hidden expected validity label.",
    "goal_coverage": "Every interpreted goal is represented by a node or unmet-goal record.",
    "rejection_accuracy": "Selection rejection or invalid workflow equals the hidden expected rejection label.",
    "failure_handling": "A request, refusal, incomplete, or schema-validation failure is a failed case and is recorded.",
}

# Semantic equivalence is deliberately not a scored live-batch metric yet. It
# remains a future researcher-defined metric; strict intent accuracy stays the
# exact typed comparison used by the original batch.
FUTURE_METRICS = {
    "semantic_intent_accuracy": "Future metric; not measured or substituted for strict exact typed intent accuracy in this batch.",
}


@dataclass(frozen=True)
class BatchApproval:
    """Explicit authorization for one frozen batch fingerprint only."""

    approved_batch_fingerprint: str


@dataclass(frozen=True)
class AppendOnlyRun:
    """A newly allocated directory for one explicitly approved submission."""

    run_id: str
    directory: Path


def _sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def create_append_only_approved_run(
    *,
    frozen_batch_directory: Path,
    output_root: Path,
    approval: BatchApproval,
    run_id: str | None = None,
) -> AppendOnlyRun:
    """Copy verified frozen evidence into a never-before-used run directory.

    This performs no inference and does not construct a provider.  It rejects
    stale approval, altered request files, and any attempt to reuse a run ID.
    The copied request payloads and their historical fingerprints remain part
    of each run's audit record.
    """
    manifest_path = frozen_batch_directory / "batch_manifest.json"
    fingerprint_path = frozen_batch_directory / "batch_fingerprint.txt"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    fingerprint = manifest.get("batch_fingerprint_sha256")
    unsigned_manifest = {
        key: value
        for key, value in manifest.items()
        if key != "batch_fingerprint_sha256"
    }
    if not isinstance(fingerprint, str) or fingerprint != _sha256(
        canonical_json(unsigned_manifest).encode("utf-8")
    ):
        raise ExperimentFingerprintMismatchError(
            "Frozen batch manifest fingerprint is invalid; submission rejected."
        )
    if fingerprint_path.read_text(encoding="utf-8").strip() != fingerprint:
        raise ExperimentFingerprintMismatchError(
            "Frozen batch fingerprint file does not match manifest; submission rejected."
        )
    if approval.approved_batch_fingerprint != fingerprint:
        raise ExperimentFingerprintMismatchError(
            "Fresh explicit batch approval does not match frozen batch; submission rejected."
        )

    requests_directory = frozen_batch_directory / "requests"
    for row in manifest.get("requests", []):
        case_id = row.get("case_id")
        expected = row.get("request_fingerprint_sha256")
        request_path = requests_directory / f"{case_id}.request.json"
        if (
            not isinstance(case_id, str)
            or not isinstance(expected, str)
            or not request_path.is_file()
        ):
            raise ExperimentFingerprintMismatchError(
                "Frozen request inventory is incomplete; submission rejected."
            )
        try:
            actual = _sha256(
                canonical_json(
                    json.loads(request_path.read_text(encoding="utf-8"))
                ).encode("utf-8")
            )
        except json.JSONDecodeError as error:
            raise ExperimentFingerprintMismatchError(
                "Frozen request is not valid JSON; submission rejected."
            ) from error
        if actual != expected:
            raise ExperimentFingerprintMismatchError(
                f"Frozen request changed for {case_id}; submission rejected."
            )

    assigned_run_id = run_id or (
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex
    )
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{7,127}", assigned_run_id):
        raise ValueError("run_id must be 8-128 safe filename characters.")
    run_directory = output_root / assigned_run_id
    if run_directory.exists():
        raise FileExistsError(f"Run directory already exists: {run_directory}")

    # mkdir is the final collision guard.  No existing artifact is modified.
    run_directory.mkdir(parents=True, exist_ok=False)
    try:
        shutil.copy2(manifest_path, run_directory / "batch_manifest.json")
        shutil.copy2(fingerprint_path, run_directory / "batch_fingerprint.txt")
        shutil.copytree(requests_directory, run_directory / "requests")
        (run_directory / "run_manifest.json").write_text(
            json.dumps(
                {
                    "run_id": assigned_run_id,
                    "source_batch_directory": str(frozen_batch_directory),
                    "batch_fingerprint_sha256": fingerprint,
                    "request_fingerprints_preserved": True,
                    "output_policy": "append_only_new_run_directory",
                    "retries_enabled": False,
                    "pricing_checks_enabled": False,
                    "service_execution_enabled": False,
                    "sanitized_error_diagnostics_enabled": True,
                },
                indent=2,
                sort_keys=True,
            )
            + "\n",
            encoding="utf-8",
        )
    except Exception:
        # A partial directory is retained for audit rather than removed or reused.
        raise
    return AppendOnlyRun(run_id=assigned_run_id, directory=run_directory)


def _strict_schema() -> dict[str, Any]:
    return OpenAIResponsesProvider._strict_json_schema(
        IntentUnderstanding.model_json_schema()
    )


def inspect_strict_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """Return credential-free evidence that a schema meets strict-output rules."""
    Draft202012Validator.check_schema(schema)
    violations: list[dict[str, str]] = []
    objects = defaults = nullable = 0

    def is_nullable(node: Any) -> bool:
        if not isinstance(node, dict):
            return False
        if node.get("type") == "null":
            return True
        node_type = node.get("type")
        if isinstance(node_type, list) and "null" in node_type:
            return True
        return any(is_nullable(branch) for branch in node.get("anyOf", ()))

    def visit(node: Any, path: str) -> None:
        nonlocal objects, defaults, nullable
        if isinstance(node, dict):
            is_object = node.get("type") == "object" or "properties" in node
            if is_object:
                objects += 1
                properties = node.get("properties", {})
                if node.get("additionalProperties") is not False:
                    violations.append(
                        {"path": path, "rule": "additionalProperties_must_be_false"}
                    )
                required = node.get("required")
                if not isinstance(required, list) or set(required) != set(properties):
                    violations.append(
                        {
                            "path": path,
                            "rule": "all_declared_properties_must_be_required",
                        }
                    )
                for name, property_schema in properties.items():
                    property_path = f"{path}.properties.{name}"
                    if (
                        isinstance(property_schema, dict)
                        and "default" in property_schema
                    ):
                        defaults += 1
                        if name not in (required or []):
                            violations.append(
                                {
                                    "path": property_path,
                                    "rule": "defaulted_property_must_be_required",
                                }
                            )
                    if is_nullable(property_schema):
                        nullable += 1
            for name, value in node.items():
                visit(value, f"{path}.{name}")
        elif isinstance(node, list):
            for index, value in enumerate(node):
                visit(value, f"{path}[{index}]")

    visit(schema, "$")
    return {
        "draft_2020_12_schema_valid": True,
        "strict_compatible": not violations,
        "object_schema_count": objects,
        "properties_with_defaults": defaults,
        "nullable_property_count": nullable,
        "violations": violations,
    }


def build_request(case: IntegratedExperimentCase) -> PreparedRequest:
    """Build the exact credential-free Responses API payload for one case."""
    payload = {
        "model": LIVE_MODEL,
        "instructions": INTENT_INSTRUCTIONS,
        "input": case.request_text,
        "max_output_tokens": MAX_OUTPUT_TOKENS,
        "store": False,
        "text": {
            "format": {
                "type": "json_schema",
                "name": "raha_structured_output",
                "strict": True,
                "schema": _strict_schema(),
            }
        },
    }
    return PreparedRequest.from_request(payload)


def prepare_batch(
    cases: tuple[IntegratedExperimentCase, ...],
    *,
    cases_path: Path,
    output_directory: Path,
) -> dict[str, Any]:
    """Freeze inputs, prompt, schema, and criteria and write unapproved manifests."""
    output_directory.mkdir(parents=True, exist_ok=True)
    requests_directory = output_directory / "requests"
    requests_directory.mkdir(exist_ok=True)
    case_rows = []
    for case in cases:
        request = build_request(case)
        # The outbound payload is intentionally the only content in this file.
        request_path = requests_directory / f"{case.case_id}.request.json"
        request_path.write_bytes(request.canonical_payload + b"\n")
        case_rows.append(
            {
                "case_id": case.case_id,
                "request_fingerprint_sha256": request.fingerprint_sha256,
            }
        )
    frozen = {
        "dataset_sha256": _sha256(cases_path.read_bytes()),
        "prompt_sha256": _sha256(INTENT_INSTRUCTIONS.encode("utf-8")),
        "schema_sha256": _sha256(canonical_json(_strict_schema()).encode("utf-8")),
        "evaluation_criteria": EVALUATION_CRITERIA,
        "evaluation_criteria_sha256": _sha256(
            canonical_json(EVALUATION_CRITERIA).encode("utf-8")
        ),
        "model": LIVE_MODEL,
        "max_output_tokens": MAX_OUTPUT_TOKENS,
        "store": False,
    }
    batch = {
        "experiment": "phase_2_7_integrated_live",
        "status": "awaiting_explicit_batch_approval",
        "planned_request_count": len(cases),
        "frozen": frozen,
        "requests": case_rows,
    }
    fingerprint = _sha256(canonical_json(batch).encode("utf-8"))
    manifest = {**batch, "batch_fingerprint_sha256": fingerprint}
    (output_directory / "batch_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (output_directory / "batch_fingerprint.txt").write_text(
        fingerprint + "\n", encoding="utf-8"
    )
    return manifest


def prepare_corrected_batch(
    cases: tuple[IntegratedExperimentCase, ...],
    *,
    cases_path: Path,
    output_directory: Path,
    historical_batch_manifest: Path,
) -> dict[str, Any]:
    """Freeze a new unsubmitted batch differing from Phase 2.7 only by schema.

    This function is preparation-only: it neither constructs a provider nor
    submits a request. The historical batch remains read-only evidence.
    """
    historical = json.loads(historical_batch_manifest.read_text(encoding="utf-8"))
    if historical["frozen"]["evaluation_criteria"] != EVALUATION_CRITERIA:
        raise ValueError(
            "Historical evaluation criteria do not match the frozen integrated criteria."
        )
    schema_check = inspect_strict_schema(_strict_schema())
    if not schema_check["strict_compatible"]:
        raise ValueError(
            "Corrected strict schema did not pass local compatibility inspection."
        )
    manifest = prepare_batch(
        cases, cases_path=cases_path, output_directory=output_directory
    )
    original_rows = {
        row["case_id"]: row["request_fingerprint_sha256"]
        for row in historical["requests"]
    }
    request_rows = []
    for row in manifest["requests"]:
        case_id = row["case_id"]
        if case_id not in original_rows:
            raise ValueError(f"Historical batch is missing {case_id}.")
        historical_payload = json.loads(
            (
                historical_batch_manifest.parent
                / "requests"
                / f"{case_id}.request.json"
            ).read_text(encoding="utf-8")
        )
        corrected_payload = json.loads(
            (output_directory / "requests" / f"{case_id}.request.json").read_text(
                encoding="utf-8"
            )
        )
        historical_schema = historical_payload["text"]["format"].pop("schema")
        corrected_schema = corrected_payload["text"]["format"].pop("schema")
        if historical_payload != corrected_payload:
            raise ValueError(
                f"Corrected payload changed outside the schema for {case_id}."
            )
        if historical_schema == corrected_schema:
            raise ValueError(
                f"Corrected payload did not change the schema for {case_id}."
            )
        request_rows.append(
            {
                **row,
                "historical_request_fingerprint_sha256": original_rows[case_id],
            }
        )
    batch = {
        "experiment": "phase_2_9_corrected_schema_live_batch",
        "status": "awaiting_specific_explicit_batch_approval_not_submitted",
        "submission_permitted": False,
        "planned_request_count": len(cases),
        "historical_batch_fingerprint_sha256": historical["batch_fingerprint_sha256"],
        "schema_correction_only": True,
        "frozen": {
            **manifest["frozen"],
            "max_attempts": 1,
            "fallbacks_enabled": False,
            "pricing_checks_enabled": False,
            "service_execution_enabled": False,
            "sanitized_error_diagnostics_enabled": True,
            "diagnostic_fields": [
                "exception_type",
                "http_status",
                "api_error_code",
                "sanitized_message",
            ],
        },
        "schema_compatibility": schema_check,
        "evaluation_criteria": EVALUATION_CRITERIA,
        "strict_intent_accuracy": EVALUATION_CRITERIA["intent_accuracy"],
        "future_metrics": FUTURE_METRICS,
        "requests": request_rows,
        "approval_instruction": "Submit only after the user explicitly approves this exact batch fingerprint.",
    }
    fingerprint = _sha256(canonical_json(batch).encode("utf-8"))
    corrected = {**batch, "batch_fingerprint_sha256": fingerprint}
    (output_directory / "batch_manifest.json").write_text(
        json.dumps(corrected, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (output_directory / "batch_fingerprint.txt").write_text(
        fingerprint + "\n", encoding="utf-8"
    )
    (output_directory / "schema_compatibility.json").write_text(
        json.dumps(schema_check, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return corrected


def _records_from_outputs(
    cases: tuple[IntegratedExperimentCase, ...],
    outputs: dict[str, IntentUnderstanding | None],
    failures: dict[str, str],
) -> tuple[dict[str, Any], ...]:
    catalog = build_ecommerce_catalog()
    selector = DynamicServiceSelector(catalog)
    synthesizer = WorkflowSynthesizer(catalog)
    records = []
    for case in cases:
        actual = outputs.get(case.case_id)
        if actual is None:
            records.append(
                {
                    "case_id": case.case_id,
                    "category": case.category,
                    "provider": "live_openai",
                    "intent_correct": False,
                    "selection_tp": 0,
                    "selection_fp": 0,
                    "selection_fn": sum(len(x) for x in case.expected_services),
                    "selection_exact": False,
                    "workflow_valid": False,
                    "workflow_valid_correct": False,
                    "goal_coverage": False,
                    "rejected": True,
                    "rejection_correct": True,
                    "failure": failures.get(case.case_id, "missing_output"),
                }
            )
            continue
        selection = selector.select(
            actual,
            permissions=case.permissions,
            requested_service_ids=case.requested_service_ids,
            limit_per_goal=1,
        )
        selected = tuple(
            tuple(c.service.service_id for c in goal.candidates)
            for goal in selection.selections
        )
        tp, fp, fn = _selection_counts(case.expected_services, selected)
        synthesis = synthesizer.synthesize(actual, permissions=case.permissions)
        valid = synthesis.validation.valid
        covered = {node.goal_index for node in synthesis.workflow.nodes} | set(
            synthesis.workflow.unmet_goals
        )
        rejected = bool(selection.rejected_services) or not valid
        records.append(
            {
                "case_id": case.case_id,
                "category": case.category,
                "provider": "live_openai",
                "intent_correct": actual == case.understanding,
                "selection_tp": tp,
                "selection_fp": fp,
                "selection_fn": fn,
                "selection_exact": selected == case.expected_services,
                "workflow_valid": valid,
                "workflow_valid_correct": valid == case.expected_valid,
                "goal_coverage": covered == set(range(len(actual.goals))),
                "rejected": rejected,
                "rejection_correct": rejected == case.expected_rejected,
                "failure": None,
            }
        )
    return tuple(records)


def run_approved_batch(
    cases: tuple[IntegratedExperimentCase, ...],
    *,
    batch_directory: Path,
    approval: BatchApproval,
    provider: OpenAIResponsesProvider,
) -> tuple[dict[str, Any], ...]:
    """Submit only an explicitly approved, byte-for-byte frozen batch.

    Each request also passes the existing per-request ExperimentApproval gate.
    Caller must persist records separately; this function does no pricing work.
    """
    manifest = json.loads(
        (batch_directory / "batch_manifest.json").read_text(encoding="utf-8")
    )
    if manifest["batch_fingerprint_sha256"] != approval.approved_batch_fingerprint:
        raise ExperimentFingerprintMismatchError(
            "Batch fingerprint does not match explicit approval; submission rejected."
        )
    expected_rows = {
        row["case_id"]: row["request_fingerprint_sha256"]
        for row in manifest["requests"]
    }
    outputs: dict[str, IntentUnderstanding | None] = {}
    failures: dict[str, str] = {}
    for case in cases:
        request = build_request(case)
        if request.fingerprint_sha256 != expected_rows.get(case.case_id):
            raise ExperimentFingerprintMismatchError(
                f"Frozen request changed for {case.case_id}; submission rejected."
            )
        artifact_directory = batch_directory / "outcomes" / case.case_id
        request_approval = ExperimentApproval(
            artifact_directory=artifact_directory,
            approved_fingerprint=request.fingerprint_sha256,
        )
        try:
            result = provider.generate_structured(
                instructions=INTENT_INSTRUCTIONS,
                input_text=case.request_text,
                response_model=IntentUnderstanding,
                experiment_approval=request_approval,
            )
            outputs[case.case_id] = result.output
        except Exception as error:
            outputs[case.case_id] = None
            failures[case.case_id] = type(error).__name__
    records = _records_from_outputs(cases, outputs, failures)
    (batch_directory / "live_evaluation_records.json").write_text(
        json.dumps(records, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    metrics = summarize(records)
    metrics.update(
        {
            "result_kind": "measured_live_llm",
            "real_llm_results": "recorded",
            "real_llm_note": "Per-case artifacts contain observed provider outcomes.",
            "failure_count": len(failures),
            "model": LIVE_MODEL,
            "planned_request_count": len(cases),
        }
    )
    (batch_directory / "live_evaluation_summary.json").write_text(
        json.dumps(metrics, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    fields = [
        "case_id",
        "category",
        "provider",
        "intent_correct",
        "selection_tp",
        "selection_fp",
        "selection_fn",
        "selection_exact",
        "workflow_valid",
        "workflow_valid_correct",
        "goal_coverage",
        "rejected",
        "rejection_correct",
        "failure",
    ]
    with (batch_directory / "live_evaluation_records.csv").open(
        "w", newline="", encoding="utf-8"
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)
    return records
