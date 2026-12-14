import json
from pathlib import Path

import pytest

from raha.intent_evaluation import evaluate, load_cases, summary
from raha.intent_understanding import (
    IntentUnderstanding,
    IntentUnderstandingEngine,
    RequestDisposition,
)
from raha.mock_llm_provider import DeterministicMockProvider, MockLLMResponse

CASE_PATH = Path(__file__).parents[1] / "datasets" / "intent_understanding_cases.json"


def fixture_provider():
    cases = load_cases(CASE_PATH)
    responses = [MockLLMResponse(case.expected.model_dump_json()) for case in cases]
    return cases, DeterministicMockProvider(responses)


def test_thirty_synthetic_cases_are_valid_diverse_and_deterministically_evaluated():
    cases, provider = fixture_provider()
    results = evaluate(IntentUnderstandingEngine(provider), cases)

    assert len(cases) == 30
    assert [case.case_id for case in cases] == [
        f"intent-{number:02d}" for number in range(1, 31)
    ]
    assert summary(results) == {"total": 30, "passed": 30, "failed": 0}
    assert {case.expected.disposition for case in cases} == set(RequestDisposition)
    assert len(provider.requests) == 30


@pytest.mark.parametrize(
    "case_id",
    ["intent-07", "intent-09", "intent-14", "intent-19", "intent-24", "intent-28"],
)
def test_ambiguous_cases_preserve_missing_information(case_id):
    case = next(case for case in load_cases(CASE_PATH) if case.case_id == case_id)
    provider = DeterministicMockProvider(
        [MockLLMResponse(case.expected.model_dump_json())]
    )
    result = IntentUnderstandingEngine(provider).understand(case.request_text).output

    assert result.disposition is RequestDisposition.AMBIGUOUS
    assert result.ambiguities
    assert any(goal.missing_information for goal in result.goals)


def test_open_vocabulary_intent_and_engine_do_not_select_services_or_actions():
    case = next(case for case in load_cases(CASE_PATH) if case.case_id == "intent-16")
    provider = DeterministicMockProvider(
        [MockLLMResponse(case.expected.model_dump_json())]
    )
    result = IntentUnderstandingEngine(provider).understand(case.request_text)

    assert result.output.goals[0].intent == "recommend products"
    instructions, input_text = provider.requests[0]
    assert input_text == case.request_text
    assert "do not select services" in instructions
    source = (
        Path(__file__).parents[1] / "src" / "raha" / "intent_understanding.py"
    ).read_text(encoding="utf-8")
    assert "service_catalog" not in source
    assert "service_discovery" not in source


def test_empty_request_is_rejected_without_provider_call():
    provider = DeterministicMockProvider([])
    with pytest.raises(ValueError, match="must not be empty"):
        IntentUnderstandingEngine(provider).understand("   ")
    assert provider.requests == []


def test_typed_output_does_not_restrict_intent_to_a_predefined_vocabulary():
    output = IntentUnderstanding.model_validate(
        json.loads("""{
      "disposition": "clear", "goals": [{"intent": "negotiate bundle discount"}]
    }""")
    )
    assert output.goals[0].intent == "negotiate bundle discount"
