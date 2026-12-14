"""Offline-only integrated experiment harness for Phase 2.7.

The harness joins the existing intent, selection, synthesis, and independent
validation components without introducing execution authority.  Its provider
is deliberately the deterministic mock; live manifests are preparation-only.
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from .experiment_reproducibility import PreparedRequest
from .intent_understanding import IntentUnderstanding, IntentUnderstandingEngine
from .mock_llm_provider import DeterministicMockProvider, MockLLMResponse
from .service_catalog import build_ecommerce_catalog
from .service_selection import DynamicServiceSelector
from .workflow_synthesis import WorkflowSynthesisEngine, WorkflowSynthesizer


class IntegratedExperimentCase(BaseModel):
    model_config = ConfigDict(frozen=True)
    case_id: str = Field(pattern=r"^integrated-\d{2}$")
    category: str
    request_text: str = Field(min_length=1)
    understanding: IntentUnderstanding
    permissions: tuple[str, ...] = ()
    requested_service_ids: tuple[str, ...] = ()
    expected_services: tuple[tuple[str, ...], ...]
    expected_valid: bool
    expected_rejected: bool


def load_cases(path: Path) -> tuple[IntegratedExperimentCase, ...]:
    return tuple(
        IntegratedExperimentCase.model_validate(item)
        for item in json.loads(path.read_text(encoding="utf-8"))
    )


def _selection_ids(selection) -> tuple[tuple[str, ...], ...]:
    return tuple(
        tuple(candidate.service.service_id for candidate in item.candidates)
        for item in selection.selections
    )


def _selection_counts(
    expected: tuple[tuple[str, ...], ...], actual: tuple[tuple[str, ...], ...]
) -> tuple[int, int, int]:
    expected_flat = {
        (index, service)
        for index, services in enumerate(expected)
        for service in services
    }
    actual_flat = {
        (index, service)
        for index, services in enumerate(actual)
        for service in services
    }
    return (
        len(expected_flat & actual_flat),
        len(actual_flat - expected_flat),
        len(expected_flat - actual_flat),
    )


def run_offline(
    cases: tuple[IntegratedExperimentCase, ...],
) -> tuple[dict[str, object], ...]:
    """Run every synthetic oracle through the complete non-executing pipeline."""
    catalog = build_ecommerce_catalog()
    records: list[dict[str, object]] = []
    for case in cases:
        provider = DeterministicMockProvider(
            [MockLLMResponse(case.understanding.model_dump_json())]
        )
        engine = WorkflowSynthesisEngine(
            IntentUnderstandingEngine(provider), WorkflowSynthesizer(catalog)
        )
        interpreted, synthesis = engine.synthesize_request(
            case.request_text, permissions=case.permissions
        )
        selection = DynamicServiceSelector(catalog).select(
            interpreted.output,
            permissions=case.permissions,
            requested_service_ids=case.requested_service_ids,
            limit_per_goal=1,
        )
        selected = _selection_ids(selection)
        tp, fp, fn = _selection_counts(case.expected_services, selected)
        valid = synthesis.validation.valid
        accounted = {node.goal_index for node in synthesis.workflow.nodes} | set(
            synthesis.workflow.unmet_goals
        )
        goal_coverage = accounted == set(range(len(case.understanding.goals)))
        rejected = bool(selection.rejected_services) or not valid
        records.append(
            {
                "case_id": case.case_id,
                "category": case.category,
                "provider": "deterministic_mock",
                "intent_correct": interpreted.output == case.understanding,
                "selection_tp": tp,
                "selection_fp": fp,
                "selection_fn": fn,
                "selection_exact": selected == case.expected_services,
                "workflow_valid": valid,
                "workflow_valid_correct": valid == case.expected_valid,
                "goal_coverage": goal_coverage,
                "rejected": rejected,
                "rejection_correct": rejected == case.expected_rejected,
                "validation_issue_codes": [
                    issue.code for issue in synthesis.validation.issues
                ],
                "selection_rejections": [
                    item.reason for item in selection.rejected_services
                ],
            }
        )
    return tuple(records)


def summarize(records: tuple[dict[str, object], ...]) -> dict[str, object]:
    total = len(records)
    tp = sum(int(record["selection_tp"]) for record in records)
    fp = sum(int(record["selection_fp"]) for record in records)
    fn = sum(int(record["selection_fn"]) for record in records)
    metric = lambda name: (
        sum(bool(record[name]) for record in records) / total if total else 0.0
    )
    return {
        "result_kind": "simulated_deterministic_mock",
        "case_count": total,
        "intent_accuracy": metric("intent_correct"),
        "service_selection_precision": tp / (tp + fp) if tp + fp else 0.0,
        "service_selection_recall": tp / (tp + fn) if tp + fn else 0.0,
        "workflow_validity_accuracy": metric("workflow_valid_correct"),
        "goal_coverage": metric("goal_coverage"),
        "rejection_accuracy": metric("rejection_correct"),
        "real_llm_results": None,
        "real_llm_note": "No real LLM request was made; this field intentionally has no measured value.",
    }


def export_results(
    records: tuple[dict[str, object], ...], output_directory: Path, *, cases_path: Path
) -> dict[str, object]:
    """Write reproducible mock results and a credential-free, unapproved live manifest."""
    output_directory.mkdir(parents=True, exist_ok=True)
    summary = summarize(records)
    source_sha256 = hashlib.sha256(cases_path.read_bytes()).hexdigest()
    payload = {
        "summary": summary,
        "records": records,
        "source_cases_sha256": source_sha256,
    }
    (output_directory / "integrated_evaluation.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    fieldnames = [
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
        "validation_issue_codes",
        "selection_rejections",
    ]
    with (output_directory / "integrated_evaluation.csv").open(
        "w", newline="", encoding="utf-8"
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for record in records:
            row = dict(record)
            row["validation_issue_codes"] = ";".join(row["validation_issue_codes"])
            row["selection_rejections"] = ";".join(row["selection_rejections"])
            writer.writerow(row)
    live_request = {
        "experiment": "phase_2_7_integrated_experiments",
        "mode": "live_preparation_only",
        "approval_required": True,
        "store": False,
        "model": "<explicitly-approved-model-required>",
        "scenario_source_sha256": source_sha256,
        "case_ids": [record["case_id"] for record in records],
        "max_output_tokens": 500,
    }
    prepared = PreparedRequest.from_request(live_request)
    manifest = {
        "request": prepared.payload(),
        "request_fingerprint_sha256": prepared.fingerprint_sha256,
        "status": "not_submitted_without_specific_explicit_approval",
    }
    (output_directory / "live_experiment_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (output_directory / "live_experiment_fingerprint.txt").write_text(
        prepared.fingerprint_sha256 + "\n", encoding="utf-8"
    )
    return {**summary, "live_manifest_fingerprint_sha256": prepared.fingerprint_sha256}
