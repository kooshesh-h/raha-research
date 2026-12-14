"""Prepare one approval-gated, corrected-schema live verification request.

This module is deliberately credential-free.  It prepares evidence only and
does not construct an OpenAI client or submit a request.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from .experiment_reproducibility import PreparedRequest, canonical_json
from .integrated_evaluation import load_cases
from .live_integrated_experiments import EVALUATION_CRITERIA, LIVE_MODEL, build_request

SOURCE_CASE_ID = "integrated-01"
SOURCE_FAILURE = "LLMRequestError"
SOURCE_REQUEST_FINGERPRINT = (
    "869bbe4900d29265655ddad328459c142fb25f5df681cbbf0a56ce4e87ed8bc6"
)


def _sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def inspect_strict_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """Validate the recursive strict-output rules and record non-secret evidence."""
    Draft202012Validator.check_schema(schema)
    violations: list[dict[str, str]] = []
    objects = defaults = nullable = 0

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
                    if _is_nullable(property_schema):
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


def _is_nullable(node: Any) -> bool:
    if not isinstance(node, dict):
        return False
    if node.get("type") == "null":
        return True
    node_type = node.get("type")
    if isinstance(node_type, list) and "null" in node_type:
        return True
    return any(_is_nullable(branch) for branch in node.get("anyOf", ()))


def prepare_single_verification(
    *, cases_path: Path, output_directory: Path
) -> dict[str, Any]:
    """Freeze the original failed scenario with the corrected strict schema."""
    cases = load_cases(cases_path)
    case = next(case for case in cases if case.case_id == SOURCE_CASE_ID)
    request: PreparedRequest = build_request(case)
    schema = request.payload()["text"]["format"]["schema"]
    schema_check = inspect_strict_schema(schema)
    if not schema_check["strict_compatible"]:
        raise ValueError(
            "Corrected strict schema did not pass local compatibility inspection."
        )

    output_directory.mkdir(parents=True, exist_ok=True)
    (output_directory / "outbound_request.json").write_bytes(
        request.canonical_payload + b"\n"
    )
    (output_directory / "outbound_fingerprint.txt").write_text(
        request.fingerprint_sha256 + "\n", encoding="utf-8"
    )
    (output_directory / "schema_compatibility.json").write_text(
        json.dumps(schema_check, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    manifest = {
        "experiment": "phase_2_8_single_schema_verification",
        "status": "awaiting_specific_explicit_approval_not_submitted",
        "submission_permitted": False,
        "selected_original_failed_scenario": {
            "case_id": case.case_id,
            "category": case.category,
            "synthetic_request_text": case.request_text,
            "historical_failure": SOURCE_FAILURE,
            "historical_request_fingerprint_sha256": SOURCE_REQUEST_FINGERPRINT,
        },
        "corrected_request": {
            "request_fingerprint_sha256": request.fingerprint_sha256,
            "model": LIVE_MODEL,
            "store": False,
            "max_output_tokens": request.payload()["max_output_tokens"],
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
        "evaluation_criteria_sha256": _sha256(
            canonical_json(EVALUATION_CRITERIA).encode("utf-8")
        ),
        "scenario_source_sha256": _sha256(cases_path.read_bytes()),
        "approval_instruction": "Submit only after the user explicitly approves this exact outbound fingerprint.",
    }
    (output_directory / "approval_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return manifest
