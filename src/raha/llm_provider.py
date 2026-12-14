"""Model-independent, execution-neutral structured LLM provider interfaces."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, Protocol, TypeVar

from pydantic import BaseModel, ConfigDict, Field

OutputModel = TypeVar("OutputModel", bound=BaseModel)


class LLMProviderError(RuntimeError):
    """A safe, non-secret-bearing provider failure."""


class LLMConfigurationError(LLMProviderError):
    """The local provider configuration is missing or invalid."""


class LLMRefusalError(LLMProviderError):
    """The model refused the request."""


class LLMIncompleteResponseError(LLMProviderError):
    """The model did not finish a response."""


class LLMInvalidResponseError(LLMProviderError):
    """The model output was not valid JSON for the requested schema."""


class LLMRequestError(LLMProviderError):
    """The provider request failed after bounded retries."""


class TokenUsage(BaseModel):
    """Observed token accounting returned by a provider."""

    model_config = ConfigDict(frozen=True)
    input_tokens: int = Field(ge=0, default=0)
    output_tokens: int = Field(ge=0, default=0)
    total_tokens: int = Field(ge=0, default=0)


@dataclass(frozen=True)
class StructuredLLMResult(Generic[OutputModel]):
    output: OutputModel
    model: str
    usage: TokenUsage
    request_id: str | None = None
    response_id: str | None = None


class LLMProvider(Protocol):
    """A provider may reason over text; it has no execution capability."""

    def generate_structured(
        self,
        *,
        instructions: str,
        input_text: str,
        response_model: type[OutputModel],
    ) -> StructuredLLMResult[OutputModel]: ...
