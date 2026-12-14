import json
from pathlib import Path
from types import SimpleNamespace

import httpx2
import pytest
from openai import APITimeoutError
from pydantic import BaseModel, SecretStr

from raha.experiment_reproducibility import (
    ExperimentApproval,
    ExperimentFingerprintMismatchError,
    PreparedRequest,
    request_fingerprint,
)
from raha.llm_provider import (
    LLMConfigurationError,
    LLMIncompleteResponseError,
    LLMInvalidResponseError,
    LLMRefusalError,
    LLMRequestError,
)
from raha.mock_llm_provider import DeterministicMockProvider, MockLLMResponse
from raha.openai_provider import (
    OFFICIAL_OPENAI_BASE_URL,
    OpenAIResponsesProvider,
    OpenAISettings,
)


class ResearchClassification(BaseModel):
    category: str
    confidence: float


class FakeResponses:
    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


class FakeClient:
    def __init__(self, outcomes):
        self.responses = FakeResponses(outcomes)


def settings(**overrides):
    values = {
        "openai_api_key": SecretStr("synthetic-test-key"),
        "openai_model": "test-model",
        "openai_timeout_seconds": 3,
        "openai_max_output_tokens": 25,
        "openai_max_attempts": 2,
    }
    values.update(overrides)
    return OpenAISettings(**values)


def completed_response(text='{"category":"synthetic","confidence":0.9}'):
    return SimpleNamespace(
        status="completed",
        output_text=text,
        output=[],
        usage=SimpleNamespace(input_tokens=11, output_tokens=7, total_tokens=18),
        id="resp_synthetic",
        _request_id="req_synthetic",
    )


def approval_for(
    provider, tmp_path, *, instructions="Classify synthetic text.", input_text="sample"
):
    request = provider._request_payload(
        instructions=instructions,
        input_text=input_text,
        response_model=ResearchClassification,
    )
    return ExperimentApproval(
        tmp_path, PreparedRequest.from_request(request).fingerprint_sha256, 0.75, 4.50
    )


def test_openai_provider_uses_responses_api_json_schema_and_no_storage(tmp_path):
    client = FakeClient([completed_response()])
    provider = OpenAIResponsesProvider(settings(), client=client)

    result = provider.generate_structured(
        instructions="Classify synthetic text.",
        input_text="sample",
        response_model=ResearchClassification,
        experiment_approval=approval_for(provider, tmp_path),
    )

    call = client.responses.calls[0]
    assert result.output.category == "synthetic"
    assert result.usage.total_tokens == 18
    assert call["model"] == "test-model"
    assert call["store"] is False
    assert call["max_output_tokens"] == 25
    assert call["text"]["format"]["type"] == "json_schema"
    assert call["text"]["format"]["strict"] is True
    assert call["text"]["format"]["schema"]["additionalProperties"] is False
    assert call["text"]["format"]["schema"]["required"] == ["category", "confidence"]
    assert result.request_id == "req_synthetic"
    assert result.response_id == "resp_synthetic"
    assert (tmp_path / "request_manifest.json").exists()
    manifest = json.loads(
        (tmp_path / "request_manifest.json").read_text(encoding="utf-8")
    )
    assert manifest["request"] == call
    assert manifest["request_fingerprint_sha256"] == request_fingerprint(call)
    outcome = (tmp_path / "outcome.json").read_text(encoding="utf-8")
    assert '"http_request_id": "req_synthetic"' in outcome
    assert '"responses_api_response_id": "resp_synthetic"' in outcome


def test_openai_provider_retries_transient_failure_with_a_bound(tmp_path):
    timeout = APITimeoutError(
        httpx2.Request("POST", "https://example.invalid/responses")
    )
    client = FakeClient([timeout, completed_response()])
    provider = OpenAIResponsesProvider(settings(openai_max_attempts=2), client=client)
    result = provider.generate_structured(
        instructions="x",
        input_text="y",
        response_model=ResearchClassification,
        experiment_approval=approval_for(
            provider, tmp_path, instructions="x", input_text="y"
        ),
    )
    assert result.output.category == "synthetic"
    assert len(client.responses.calls) == 2
    manifest = json.loads(
        (tmp_path / "request_manifest.json").read_text(encoding="utf-8")
    )
    assert client.responses.calls == [manifest["request"], manifest["request"]]

    exhausted = FakeClient(
        [
            timeout,
            APITimeoutError(
                httpx2.Request("POST", "https://example.invalid/responses")
            ),
        ]
    )
    provider = OpenAIResponsesProvider(
        settings(openai_max_attempts=2), client=exhausted
    )
    with pytest.raises(LLMRequestError, match="bounded retries"):
        provider.generate_structured(
            instructions="x",
            input_text="y",
            response_model=ResearchClassification,
            experiment_approval=approval_for(
                provider, tmp_path / "exhausted", instructions="x", input_text="y"
            ),
        )
    assert len(exhausted.responses.calls) == 2
    assert '"error": "LLMRequestError"' in (
        tmp_path / "exhausted" / "outcome.json"
    ).read_text(encoding="utf-8")


@pytest.mark.parametrize("text", ["not json", '{"category": 7}', "[]"])
def test_openai_provider_rejects_invalid_json_or_schema(text, tmp_path):
    provider = OpenAIResponsesProvider(
        settings(), client=FakeClient([completed_response(text)])
    )
    with pytest.raises(LLMInvalidResponseError, match="JSON/schema"):
        provider.generate_structured(
            instructions="x",
            input_text="y",
            response_model=ResearchClassification,
            experiment_approval=approval_for(
                provider, tmp_path, instructions="x", input_text="y"
            ),
        )


def test_openai_provider_handles_incomplete_and_refusal_safely(tmp_path):
    incomplete = completed_response()
    incomplete.status = "incomplete"
    provider = OpenAIResponsesProvider(settings(), client=FakeClient([incomplete]))
    with pytest.raises(LLMIncompleteResponseError):
        provider.generate_structured(
            instructions="x",
            input_text="y",
            response_model=ResearchClassification,
            experiment_approval=approval_for(
                provider, tmp_path / "incomplete", instructions="x", input_text="y"
            ),
        )

    refused = completed_response()
    refused.output = [
        SimpleNamespace(content=[SimpleNamespace(type="refusal", refusal="no")])
    ]
    provider = OpenAIResponsesProvider(settings(), client=FakeClient([refused]))
    with pytest.raises(LLMRefusalError):
        provider.generate_structured(
            instructions="x",
            input_text="y",
            response_model=ResearchClassification,
            experiment_approval=approval_for(
                provider, tmp_path / "refused", instructions="x", input_text="y"
            ),
        )


def test_openai_provider_does_not_surface_sdk_exception_text(tmp_path):
    provider = OpenAIResponsesProvider(
        settings(openai_max_attempts=1),
        client=FakeClient([RuntimeError("secret value")]),
    )
    with pytest.raises(LLMRequestError) as error:
        provider.generate_structured(
            instructions="x",
            input_text="y",
            response_model=ResearchClassification,
            experiment_approval=approval_for(
                provider, tmp_path, instructions="x", input_text="y"
            ),
        )
    assert "secret value" not in str(error.value)


def test_openai_provider_records_redacted_request_failure_diagnostic(tmp_path):
    failure = RuntimeError("api_key=sk-sensitive-value invalid schema")
    failure.status_code = 400
    failure.code = "invalid_json_schema"
    provider = OpenAIResponsesProvider(
        settings(openai_max_attempts=1), client=FakeClient([failure])
    )
    with pytest.raises(LLMRequestError):
        provider.generate_structured(
            instructions="x",
            input_text="y",
            response_model=ResearchClassification,
            experiment_approval=approval_for(
                provider, tmp_path, instructions="x", input_text="y"
            ),
        )
    outcome = json.loads((tmp_path / "outcome.json").read_text(encoding="utf-8"))
    diagnostic = outcome["validation"]["error_diagnostic"]
    assert diagnostic == {
        "exception_type": "RuntimeError",
        "http_status": 400,
        "api_error_code": "invalid_json_schema",
        "sanitized_message": "api_key=[REDACTED] invalid schema",
    }


def test_openai_provider_records_bounded_redacted_exception_cause_chain(tmp_path):
    cause = OSError("TLS failure for bearer sk-sensitive-value")
    failure = RuntimeError("Connection error.")
    failure.__cause__ = cause
    provider = OpenAIResponsesProvider(
        settings(openai_max_attempts=1), client=FakeClient([failure])
    )

    with pytest.raises(LLMRequestError):
        provider.generate_structured(
            instructions="x",
            input_text="y",
            response_model=ResearchClassification,
            experiment_approval=approval_for(
                provider, tmp_path, instructions="x", input_text="y"
            ),
        )

    diagnostic = json.loads((tmp_path / "outcome.json").read_text(encoding="utf-8"))[
        "validation"
    ]["error_diagnostic"]
    assert diagnostic["cause_chain"] == [
        {
            "exception_type": "OSError",
            "http_status": None,
            "api_error_code": None,
            "sanitized_message": "TLS failure for bearer [REDACTED]",
        }
    ]


def test_strict_schema_requires_pydantic_defaulted_properties():
    from raha.intent_understanding import IntentUnderstanding

    schema = OpenAIResponsesProvider._strict_json_schema(
        IntentUnderstanding.model_json_schema()
    )
    assert schema["required"] == [
        "disposition",
        "goals",
        "ambiguities",
        "unsupported_aspects",
    ]
    assert schema["$defs"]["IntentGoal"]["required"] == [
        "intent",
        "entities",
        "constraints",
        "missing_information",
    ]


def test_only_raha_api_key_is_accepted(monkeypatch):
    monkeypatch.delenv("RAHA_OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "must-not-be-used")
    with pytest.raises(LLMConfigurationError, match="RAHA_OPENAI_API_KEY"):
        OpenAIResponsesProvider(OpenAISettings(_env_file=None), client=FakeClient([]))


def test_openai_transport_is_pinned_and_ignores_environment_overrides(monkeypatch):
    monkeypatch.setenv("RAHA_OPENAI_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("HTTPS_PROXY", "http://127.0.0.1:9")
    monkeypatch.setenv("HTTP_PROXY", "http://127.0.0.1:9")

    provider = OpenAIResponsesProvider(settings())
    transport = provider._http_client

    assert str(provider._client.base_url).rstrip("/") == OFFICIAL_OPENAI_BASE_URL
    assert str(transport.base_url).rstrip("/") == OFFICIAL_OPENAI_BASE_URL
    assert transport._trust_env is False
    assert transport.follow_redirects is False
    assert transport._transport._pool._ssl_context.verify_mode == 2  # ssl.CERT_REQUIRED
    transport.close()


def test_mock_provider_is_deterministic_and_validates_output():
    provider = DeterministicMockProvider(
        [MockLLMResponse('{"category":"offline","confidence":1.0}')]
    )
    result = provider.generate_structured(
        instructions="synthetic only",
        input_text="fixture",
        response_model=ResearchClassification,
    )
    assert result.output.category == "offline"
    assert provider.requests == [("synthetic only", "fixture")]

    invalid = DeterministicMockProvider([MockLLMResponse("not-json")])
    with pytest.raises(LLMInvalidResponseError):
        invalid.generate_structured(
            instructions="x", input_text="y", response_model=ResearchClassification
        )


def test_openai_provider_rejects_tampered_request_before_submission(tmp_path):
    client = FakeClient([completed_response()])
    provider = OpenAIResponsesProvider(settings(), client=client)
    approval = approval_for(
        provider, tmp_path, instructions="approved", input_text="fixture"
    )

    with pytest.raises(ExperimentFingerprintMismatchError):
        provider.generate_structured(
            instructions="tampered",
            input_text="fixture",
            response_model=ResearchClassification,
            experiment_approval=approval,
        )
    assert client.responses.calls == []
    assert (tmp_path / "request_manifest.json").exists()


def test_openai_provider_requires_preapproved_experiment(tmp_path):
    provider = OpenAIResponsesProvider(
        settings(), client=FakeClient([completed_response()])
    )
    with pytest.raises(LLMConfigurationError, match="ExperimentApproval"):
        provider.generate_structured(
            instructions="x", input_text="y", response_model=ResearchClassification
        )


def test_approved_six_field_inventory_experiment_is_stable():
    fixture = json.loads(
        (
            Path(__file__).parents[1]
            / "experiments"
            / "approved_inventory_read_six_field.json"
        ).read_text(encoding="utf-8")
    )
    assert tuple(fixture) == (
        "experiment_id",
        "synthetic_input",
        "instructions",
        "model_id",
        "parameters",
        "json_schema",
    )
    reordered = {key: fixture[key] for key in reversed(tuple(fixture))}
    assert request_fingerprint(fixture) == request_fingerprint(reordered)
