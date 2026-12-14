"""Immutable, execution-neutral Dynamic Intent Execution Contract models."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class EvidenceRef(_Frozen):
    identifier: str = Field(min_length=1)
    version: str = Field(pattern=r"^\d+\.\d+\.\d+$")
    fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")


class ActorBinding(_Frozen):
    subject_id: str = Field(min_length=1)
    authentication_context: EvidenceRef
    permission_snapshot: EvidenceRef
    granted_permissions: tuple[str, ...] = Field(min_length=1)
    delegation_bounds: tuple[str, ...] = ()


class ServiceBinding(_Frozen):
    service_id: str = Field(min_length=1)
    descriptor: EvidenceRef
    required_permissions: tuple[str, ...] = Field(min_length=1)
    input_schema_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    expected_effects: tuple[str, ...] = Field(min_length=1)
    risk_level: Literal["low", "medium", "high"]


class InputBinding(_Frozen):
    node_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    value: Any
    value_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")


class ResolvedIntent(_Frozen):
    goals: tuple[str, ...] = Field(min_length=1)
    entities: tuple[tuple[str, str], ...] = ()
    constraints: tuple[str, ...] = ()
    assumptions: tuple[str, ...] = ()
    confirmed_choices: tuple[str, ...] = ()
    unresolved_ambiguities: tuple[str, ...] = ()
    unsupported_aspects: tuple[str, ...] = ()
    evidence: EvidenceRef


class SafetyBounds(_Frozen):
    preconditions: tuple[str, ...] = Field(min_length=1)
    expected_effects: tuple[str, ...] = Field(min_length=1)
    prohibited_effects: tuple[str, ...] = ()
    allowed_effect_scope: tuple[str, ...] = Field(min_length=1)
    max_operation_count: int = Field(ge=1, le=100)
    replay_rule: Literal["single-use"] = "single-use"
    risk_level: Literal["low", "medium", "high"]
    policy: EvidenceRef


class PolicyDecision(_Frozen):
    decision: Literal["approval_required", "approved_without_human", "rejected"]
    rationale_code: str = Field(min_length=1)
    policy: EvidenceRef


class ApprovalRecord(_Frozen):
    approver_id: str = Field(min_length=1)
    role: str = Field(min_length=1)
    approved_at: str
    approved_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")


class ContractIntegrity(_Frozen):
    canonicalization: Literal["raha-json-c14n-1"] = "raha-json-c14n-1"
    algorithm: Literal["sha256"] = "sha256"
    content_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")


class DIEC(_Frozen):
    """A descriptive contract. It is never an execution credential or authority."""

    contract_id: str = Field(min_length=1)
    schema_version: Literal["1.0.0"] = "1.0.0"
    issued_at: str
    expires_at: str
    status: Literal[
        "approved", "approval_pending", "rejected", "invalidated", "expired"
    ]
    issuer_id: str = Field(min_length=1)
    nonce: str = Field(min_length=16)
    supersedes: EvidenceRef | None = None
    intent: ResolvedIntent
    actor: ActorBinding
    catalog: EvidenceRef
    workflow: EvidenceRef
    workflow_validation: EvidenceRef
    services: tuple[ServiceBinding, ...] = Field(min_length=1)
    inputs: tuple[InputBinding, ...] = Field(min_length=1)
    safety: SafetyBounds
    policy_decision: PolicyDecision
    approvals: tuple[ApprovalRecord, ...] = ()
    integrity: ContractIntegrity

    @model_validator(mode="after")
    def _approval_matches_state(self) -> "DIEC":
        if (
            self.status == "approved"
            and self.policy_decision.decision == "approval_required"
            and not self.approvals
        ):
            raise ValueError(
                "approved contract requiring approval must include an approval record"
            )
        return self
