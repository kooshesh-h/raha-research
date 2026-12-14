"""OpenAI Responses API adapter for local RAHA research.

This module sends no request at import time.  It has no service-catalog or
mock-service dependency and cannot invoke enterprise or local service actions.
"""

from __future__ import annotations

import json
import re
import time
from typing import Any

import httpx2
from openai import APIConnectionError, APITimeoutError, OpenAI, RateLimitError
from pydantic import BaseModel, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

from .experiment_reproducibility import (
    ExperimentApproval,
    PreparedRequest,
    persist_outcome,
    persist_request_and_verify,
)
from .llm_provider import (
    LLMConfigurationError,
    LLMIncompleteResponseError,
    LLMInvalidResponseError,
    LLMProvider,
    LLMProviderError,
    LLMRefusalError,
    LLMRequestError,
    OutputModel,
    StructuredLLMResult,
    TokenUsage,
)

OFFICIAL_OPENAI_BASE_URL = "https://api.openai.com/v1"


class OpenAISettings(BaseSettings):
    """Only RAHA-prefixed local settings are accepted for this adapter."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", env_prefix="RAHA_", extra="ignore"
    )

    openai_api_key: SecretStr | None = None
    openai_model: str = "gpt-4.1-mini"
    openai_timeout_seconds: float = 30.0
    openai_max_output_tokens: int = 500
    openai_max_attempts: int = 2


class OpenAIResponsesProvider(LLMProvider):
    """A bounded, schema-validated OpenAI Responses API provider."""

    def __init__(
        self, settings: OpenAISettings | None = None, client: Any | None = None
    ) -> None:
        self._settings = settings or OpenAISettings()
        if (
            not self._settings.openai_api_key
            or not self._settings.openai_api_key.get_secret_value()
        ):
            raise LLMConfigurationError(
                "RAHA_OPENAI_API_KEY is required for OpenAI inference."
            )
        if self._settings.openai_timeout_seconds <= 0:
            raise LLMConfigurationError("RAHA_OPENAI_TIMEOUT_SECONDS must be positive.")
        if self._settings.openai_max_output_tokens < 1:
            raise LLMConfigurationError(
                "RAHA_OPENAI_MAX_OUTPUT_TOKENS must be at least 1."
            )
        if self._settings.openai_max_attempts < 1:
            raise LLMConfigurationError("RAHA_OPENAI_MAX_ATTEMPTS must be at least 1.")
        # Explicit transport configuration prevents SDK and HTTP environment
        # configuration from selecting a proxy or alternate endpoint.
        self._http_client: httpx2.Client | None = None
        if client is None:
            self._http_client = httpx2.Client(
                base_url=OFFICIAL_OPENAI_BASE_URL,
                verify=True,
                trust_env=False,
                follow_redirects=False,
                timeout=self._settings.openai_timeout_seconds,
            )
            self._client = OpenAI(
                api_key=self._settings.openai_api_key.get_secret_value(),
                base_url=OFFICIAL_OPENAI_BASE_URL,
                timeout=self._settings.openai_timeout_seconds,
                max_retries=0,
                http_client=self._http_client,
            )
        else:
            # Test-only dependency injection permits fully offline response fixtures.
            self._client = client

    def generate_structured(
        self,
        *,
        instructions: str,
        input_text: str,
        response_model: type[OutputModel],
        experiment_approval: ExperimentApproval | None = None,
    ) -> StructuredLLMResult[OutputModel]:
        prepared_request = PreparedRequest.from_request(
            self._request_payload(
                instructions=instructions,
                input_text=input_text,
                response_model=response_model,
            )
        )
        if experiment_approval is None:
            raise LLMConfigurationError(
                "ExperimentApproval is required before OpenAI submission."
            )
        persist_request_and_verify(
            approval=experiment_approval, request=prepared_request
        )
        started = time.perf_counter()
        try:
            response = self._create_with_retries(request=prepared_request)
        except LLMRequestError as error:
            persist_outcome(
                approval=experiment_approval,
                response_text=None,
                latency_ms=(time.perf_counter() - started) * 1_000,
                http_request_id=None,
                response_id=None,
                usage=TokenUsage().model_dump(),
                validation={
                    "passed": False,
                    "error": "LLMRequestError",
                    "error_diagnostic": error.diagnostic,
                },
            )
            raise
        latency_ms = (time.perf_counter() - started) * 1_000
        http_request_id = getattr(response, "_request_id", None)
        response_id = getattr(response, "id", None)
        usage = self._usage_from_response(response)
        try:
            self._ensure_complete_and_not_refused(response)
            raw_output = getattr(response, "output_text", None)
            if not raw_output:
                raise LLMInvalidResponseError(
                    "Provider returned no structured JSON output."
                )
            try:
                parsed = json.loads(raw_output)
                validated = response_model.model_validate(parsed)
            except (json.JSONDecodeError, ValidationError):
                raise LLMInvalidResponseError(
                    "Provider output failed JSON/schema validation."
                ) from None
        except (
            LLMIncompleteResponseError,
            LLMRefusalError,
            LLMInvalidResponseError,
        ) as error:
            persist_outcome(
                approval=experiment_approval,
                response_text=getattr(response, "output_text", None),
                latency_ms=latency_ms,
                http_request_id=http_request_id,
                response_id=response_id,
                usage=usage.model_dump(),
                validation={"passed": False, "error": type(error).__name__},
            )
            raise
        persist_outcome(
            approval=experiment_approval,
            response_text=raw_output,
            latency_ms=latency_ms,
            http_request_id=http_request_id,
            response_id=response_id,
            usage=usage.model_dump(),
            validation={"passed": True},
        )
        return StructuredLLMResult(
            output=validated,
            model=self._settings.openai_model,
            usage=usage,
            request_id=http_request_id,
            response_id=response_id,
        )

    def _create_with_retries(self, *, request: PreparedRequest) -> Any:
        transient_errors = (APIConnectionError, APITimeoutError, RateLimitError)
        for attempt in range(self._settings.openai_max_attempts):
            try:
                return self._client.responses.create(**request.payload())
            except transient_errors as error:
                if attempt + 1 == self._settings.openai_max_attempts:
                    raise self._request_error(
                        error, message="OpenAI request failed after bounded retries."
                    ) from None
                time.sleep(0.1 * (2**attempt))
            except Exception as error:
                # Do not surface raw SDK/server exception text: it can contain request details.
                raise self._request_error(error) from None
        raise LLMRequestError("OpenAI request failed after bounded retries.")

    @staticmethod
    def _request_error(
        error: Exception, *, message: str = "OpenAI request failed."
    ) -> LLMRequestError:
        """Wrap an SDK error with bounded, credential-free observability."""
        wrapped = LLMRequestError(message)
        wrapped.diagnostic = OpenAIResponsesProvider._safe_error_diagnostic(error)
        return wrapped

    @staticmethod
    def _safe_error_diagnostic(error: Exception) -> dict[str, Any]:
        """Return only safe, bounded error fields suitable for a local artifact."""
        diagnostic = OpenAIResponsesProvider._safe_exception_summary(error)
        # The OpenAI SDK commonly wraps an httpx/httpcore exception as
        # ``__cause__``. Preserve a bounded, redacted type/message chain so a
        # connection failure can be distinguished offline (DNS, TLS, connect,
        # or policy denial) without saving request bodies or credentials.
        chain: list[dict[str, Any]] = []
        seen = {id(error)}
        current = error.__cause__ or error.__context__
        while (
            isinstance(current, BaseException)
            and id(current) not in seen
            and len(chain) < 3
        ):
            seen.add(id(current))
            chain.append(OpenAIResponsesProvider._safe_exception_summary(current))
            current = current.__cause__ or current.__context__
        if chain:
            diagnostic["cause_chain"] = chain
        return diagnostic

    @staticmethod
    def _safe_exception_summary(error: BaseException) -> dict[str, Any]:
        """Summarize one exception without retaining request or credential data."""
        status = getattr(error, "status_code", None)
        if not isinstance(status, int) or not 100 <= status <= 599:
            status = None
        code = getattr(error, "code", None)
        if not isinstance(code, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", code):
            code = None
        message = str(error).replace("\r", " ").replace("\n", " ")
        # API and proxy errors can echo authorization values or arbitrary request text.
        message = re.sub(
            r"(?i)(authorization|api[_ -]?key|bearer)\\s*[:=]?\\s*\\S+",
            r"\1=[REDACTED]",
            message,
        )
        message = re.sub(r"\b(?:sk|sess)-[A-Za-z0-9_-]+\b", "[REDACTED]", message)
        message = message[:240] or "No provider message was available."
        return {
            "exception_type": type(error).__name__,
            "http_status": status,
            "api_error_code": code,
            "sanitized_message": message,
        }

    def _request_payload(
        self, *, instructions: str, input_text: str, response_model: type[BaseModel]
    ) -> dict[str, Any]:
        return {
            "model": self._settings.openai_model,
            "instructions": instructions,
            "input": input_text,
            "max_output_tokens": self._settings.openai_max_output_tokens,
            "store": False,
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": "raha_structured_output",
                    "strict": True,
                    "schema": self._strict_json_schema(
                        response_model.model_json_schema()
                    ),
                }
            },
        }

    @staticmethod
    def _ensure_complete_and_not_refused(response: Any) -> None:
        if getattr(response, "status", "completed") == "incomplete":
            raise LLMIncompleteResponseError("Provider response was incomplete.")
        for item in getattr(response, "output", ()) or ():
            for content in getattr(item, "content", ()) or ():
                if getattr(content, "type", None) == "refusal" or getattr(
                    content, "refusal", None
                ):
                    raise LLMRefusalError("Provider refused the request.")

    @staticmethod
    def _usage_from_response(response: Any) -> TokenUsage:
        usage = getattr(response, "usage", None)
        return TokenUsage(
            input_tokens=getattr(usage, "input_tokens", 0) or 0,
            output_tokens=getattr(usage, "output_tokens", 0) or 0,
            total_tokens=getattr(usage, "total_tokens", 0) or 0,
        )

    @staticmethod
    def _strict_json_schema(schema: dict[str, Any]) -> dict[str, Any]:
        """Make Pydantic object schemas compatible with strict JSON Schema output."""
        normalized = json.loads(json.dumps(schema))

        def visit(node: Any) -> None:
            if isinstance(node, dict):
                if node.get("type") == "object" and "properties" in node:
                    node.setdefault("additionalProperties", False)
                    # Strict Structured Outputs requires every declared property
                    # to be required. Pydantic defaults remain useful after parsing,
                    # but they must not make the outbound strict schema optional.
                    node["required"] = list(node["properties"])
                for value in node.values():
                    visit(value)
            elif isinstance(node, list):
                for value in node:
                    visit(value)

        visit(normalized)
        return normalized
