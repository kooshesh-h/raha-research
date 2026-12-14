"""Validated, execution-neutral service metadata for local synthetic research."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class RiskMetadata(BaseModel):
    model_config = ConfigDict(frozen=True)
    level: Literal["low", "medium", "high"]
    rationale: str = Field(min_length=10, max_length=500)
    requires_approval: bool


class ServiceDescriptor(BaseModel):
    """A trusted catalog entry; descriptive metadata is not execution authority."""

    model_config = ConfigDict(frozen=True)
    service_id: str = Field(pattern=r"^[a-z][a-z0-9-]{2,63}$")
    name: str = Field(min_length=3, max_length=120)
    description: str = Field(min_length=10, max_length=500)
    version: str = Field(pattern=r"^\d+\.\d+\.\d+$")
    endpoint: HttpUrl
    capabilities: tuple[str, ...] = Field(min_length=1)
    tags: tuple[str, ...] = Field(min_length=1)
    input_schema: dict[str, Any]
    output_schema: dict[str, Any]
    required_permissions: tuple[str, ...] = Field(min_length=1)
    preconditions: tuple[str, ...] = Field(min_length=1)
    business_effects: tuple[str, ...] = Field(min_length=1)
    data_sensitivity: Literal[
        "synthetic-public", "synthetic-internal", "synthetic-restricted"
    ]
    reversibility: Literal["reversible", "compensatable", "irreversible"]
    side_effect_classification: Literal[
        "read-only", "state-change", "financial-simulation", "notification-simulation"
    ]
    risk: RiskMetadata
    data_classification: Literal["synthetic", "internal", "restricted"] = "synthetic"
    execution_enabled: bool = False
