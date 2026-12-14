import json
from pathlib import Path

from pydantic import BaseModel

from raha.openai_provider import OpenAIResponsesProvider
from raha.single_live_verification import (
    inspect_strict_schema,
    prepare_single_verification,
)

ROOT = Path(__file__).parents[1]


def test_schema_inspection_handles_recursive_defaults_nullable_and_closed_objects():
    class NullableChild(BaseModel):
        note: str | None = None

    class Parent(BaseModel):
        child: NullableChild
        label: str = "synthetic"

    report = inspect_strict_schema(
        OpenAIResponsesProvider._strict_json_schema(Parent.model_json_schema())
    )
    assert report["strict_compatible"] is True
    assert report["properties_with_defaults"] == 2
    assert report["nullable_property_count"] == 1
    assert report["object_schema_count"] == 2


def test_prepared_single_request_is_unsubmitted_and_preserves_scenario_model_and_criteria(
    tmp_path,
):
    manifest = prepare_single_verification(
        cases_path=ROOT / "datasets" / "integrated_experiment_cases.json",
        output_directory=tmp_path,
    )
    request = json.loads(
        (tmp_path / "outbound_request.json").read_text(encoding="utf-8")
    )
    assert manifest["submission_permitted"] is False
    assert manifest["selected_original_failed_scenario"]["case_id"] == "integrated-01"
    assert request["input"] == "Track order ORD-2701."
    assert request["model"] == "gpt-5.4-mini-2026-03-17"
    assert request["store"] is False
    assert manifest["corrected_request"]["max_attempts"] == 1
    assert manifest["corrected_request"]["sanitized_error_diagnostics_enabled"] is True
    assert manifest["schema_compatibility"]["strict_compatible"] is True
