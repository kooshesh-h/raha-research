from pathlib import Path

import pytest

from raha.intent_understanding import IntentUnderstanding, IntentUnderstandingEngine
from raha.mock_llm_provider import DeterministicMockProvider, MockLLMResponse
from raha.service_catalog import build_ecommerce_catalog
from raha.service_selection import DynamicServiceSelector
from raha.service_selection_evaluation import evaluate, load_cases, summary

CASE_PATH = Path(__file__).parents[1] / "datasets" / "service_selection_cases.json"


def test_synthetic_service_selection_evaluation_is_deterministic():
    cases = load_cases(CASE_PATH)
    results = evaluate(DynamicServiceSelector(build_ecommerce_catalog()), cases)

    assert len(cases) == 10
    assert summary(results) == {"total": 10, "passed": 10, "failed": 0}


def test_intent_understanding_integrates_with_selection_without_service_choice_by_provider():
    understanding = IntentUnderstanding.model_validate(
        {
            "disposition": "clear",
            "goals": [
                {
                    "intent": "cancel order",
                    "entities": [{"name": "order_id", "value": "ORD-2001"}],
                }
            ],
        }
    )
    provider = DeterministicMockProvider(
        [MockLLMResponse(understanding.model_dump_json())]
    )
    interpreted = (
        IntentUnderstandingEngine(provider).understand("Cancel ORD-2001.").output
    )
    result = DynamicServiceSelector(build_ecommerce_catalog()).select(
        interpreted, permissions={"order.cancel"}
    )

    assert result.selections[0].candidates[0].service.service_id == "cancel-order"
    assert result.selections[0].candidates[0].missing_required_inputs == ()
    assert "do not select services" in provider.requests[0][0]


def test_unknown_and_unauthorized_requested_services_are_independently_rejected():
    understanding = IntentUnderstanding.model_validate(
        {"disposition": "clear", "goals": [{"intent": "cancel order"}]}
    )
    result = DynamicServiceSelector(build_ecommerce_catalog()).select(
        understanding, requested_service_ids=["cancel-order", "not-a-service"]
    )

    assert [(item.service_id, item.reason) for item in result.rejected_services] == [
        ("cancel-order", "unauthorized_service"),
        ("not-a-service", "unknown_service"),
    ]
    assert result.selections[0].candidates == ()


def test_selection_uses_schema_to_report_missing_required_inputs_and_never_executes():
    understanding = IntentUnderstanding.model_validate(
        {
            "disposition": "clear",
            "goals": [
                {
                    "intent": "update shipping address",
                    "entities": [{"name": "order_id", "value": "ORD-2002"}],
                }
            ],
        }
    )
    result = DynamicServiceSelector(build_ecommerce_catalog()).select(
        understanding, permissions={"order.update_shipping"}
    )
    candidate = result.selections[0].candidates[0]

    assert candidate.service.service_id == "update-shipping-address"
    assert candidate.missing_required_inputs == ("shipping_address",)
    assert candidate.service.execution_enabled is False


def test_invalid_limit_is_rejected():
    understanding = IntentUnderstanding.model_validate(
        {"disposition": "clear", "goals": [{"intent": "track order status"}]}
    )
    with pytest.raises(ValueError, match="at least"):
        DynamicServiceSelector(build_ecommerce_catalog()).select(
            understanding, limit_per_goal=0
        )
