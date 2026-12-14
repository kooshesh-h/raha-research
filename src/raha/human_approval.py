"""Local simulated human-approval evidence for Phase 5.

This module records research decisions; it cannot invoke a service and never
turns an approval into execution authority.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .diec import _instant
from .diec_models import DIEC, InputBinding
from .risk_policy import DeterministicRiskPolicy, RiskPolicyDecision
from .service_catalog import TrustedServiceCatalog


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class ApprovalAction(_Frozen):
    service_id: str
    expected_effects: tuple[str, ...]
    risk_level: Literal["low", "medium", "high"]


class ApprovalSummary(_Frozen):
    """Human-readable fields generated only from freshly evaluated DIEC data."""

    contract_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    contract_version: str
    actor_id: str
    actions: tuple[ApprovalAction, ...]
    inputs: tuple[InputBinding, ...]
    expected_effects: tuple[str, ...]
    risk_decision: Literal["ALLOW", "REQUIRE_APPROVAL"]
    policy_version: str
    policy_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    expires_at: str
    execution_authority: Literal[False] = False


class ApprovalEvidence(_Frozen):
    """A simulated decision bound to one summary; not an execution credential."""

    evidence_id: str = Field(min_length=1)
    decision: Literal["APPROVE", "REJECT", "MODIFY"]
    approver_id: str = Field(min_length=1)
    role: str = Field(min_length=1)
    decided_at: str
    contract_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    contract_version: str
    actor_id: str
    policy_decision: Literal["ALLOW", "REQUIRE_APPROVAL"]
    policy_version: str
    policy_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    expires_at: str
    modification_request: str | None = None
    execution_authority: Literal[False] = False


class ApprovalCheck(_Frozen):
    accepted: bool
    reason: str
    execution_authority: Literal[False] = False


class SimulatedApprovalEngine:
    """Fail-closed, in-memory research simulation of an approval workflow."""

    def __init__(self, authorized_approvers: Mapping[str, Iterable[str]]) -> None:
        self._authorized = {
            person: frozenset(roles) for person, roles in authorized_approvers.items()
        }
        self._issued_evidence_ids: set[str] = set()
        self._accepted_evidence_ids: set[str] = set()

    def summarize(
        self,
        contract: DIEC,
        *,
        now: str,
        trusted_catalog: TrustedServiceCatalog | None,
        valid_permission_snapshots: Iterable[str],
        allow_nonrequired: bool = False,
    ) -> ApprovalSummary:
        decision = self._fresh_decision(
            contract, now, trusted_catalog, valid_permission_snapshots
        )
        if decision.decision != "REQUIRE_APPROVAL" and not (
            allow_nonrequired and decision.decision == "ALLOW"
        ):
            raise ValueError("approval is unavailable unless fresh policy requires it")
        return ApprovalSummary(
            contract_fingerprint=contract.integrity.content_fingerprint,
            contract_version=contract.schema_version,
            actor_id=contract.actor.subject_id,
            actions=tuple(
                ApprovalAction(
                    service_id=item.service_id,
                    expected_effects=item.expected_effects,
                    risk_level=item.risk_level,
                )
                for item in contract.services
            ),
            inputs=contract.inputs,
            expected_effects=contract.safety.expected_effects,
            risk_decision=decision.decision,
            policy_version=decision.policy_version,
            policy_fingerprint=decision.policy_fingerprint,
            expires_at=contract.expires_at,
        )

    def decide(
        self,
        summary: ApprovalSummary,
        *,
        evidence_id: str,
        decision: Literal["APPROVE", "REJECT", "MODIFY"],
        approver_id: str,
        role: str,
        decided_at: str,
        modification_request: str | None = None,
    ) -> ApprovalEvidence:
        if evidence_id in self._issued_evidence_ids:
            raise ValueError("replayed_approval_evidence")
        if role not in self._authorized.get(approver_id, frozenset()):
            raise ValueError("unauthorized_approver")
        if decision == "MODIFY" and not modification_request:
            raise ValueError("modification_request_required")
        if decision != "MODIFY" and modification_request is not None:
            raise ValueError("modification_request_not_applicable")
        if _instant(decided_at) >= _instant(summary.expires_at):
            raise ValueError("stale_approval")
        self._issued_evidence_ids.add(evidence_id)
        return ApprovalEvidence(
            evidence_id=evidence_id,
            decision=decision,
            approver_id=approver_id,
            role=role,
            decided_at=decided_at,
            contract_fingerprint=summary.contract_fingerprint,
            contract_version=summary.contract_version,
            actor_id=summary.actor_id,
            policy_decision=summary.risk_decision,
            policy_version=summary.policy_version,
            policy_fingerprint=summary.policy_fingerprint,
            expires_at=summary.expires_at,
            modification_request=modification_request,
        )

    def verify(
        self,
        evidence: ApprovalEvidence,
        contract: DIEC,
        *,
        now: str,
        trusted_catalog: TrustedServiceCatalog | None,
        valid_permission_snapshots: Iterable[str],
        used_evidence_ids: Iterable[str] = (),
        allow_nonrequired: bool = False,
    ) -> ApprovalCheck:
        if (
            evidence.evidence_id in self._accepted_evidence_ids
            or evidence.evidence_id in set(used_evidence_ids)
        ):
            return ApprovalCheck(accepted=False, reason="replayed_approval_evidence")
        if evidence.role not in self._authorized.get(evidence.approver_id, frozenset()):
            return ApprovalCheck(accepted=False, reason="unauthorized_approver")
        try:
            fresh = self._fresh_decision(
                contract, now, trusted_catalog, valid_permission_snapshots
            )
        except ValueError as error:
            return ApprovalCheck(accepted=False, reason=str(error))
        if fresh.decision == "DENY":
            return ApprovalCheck(accepted=False, reason="policy_denied")
        if fresh.decision != "REQUIRE_APPROVAL" and not (
            allow_nonrequired and fresh.decision == "ALLOW"
        ):
            return ApprovalCheck(accepted=False, reason="approval_not_required")
        bound = (
            evidence.contract_fingerprint == contract.integrity.content_fingerprint
            and evidence.contract_version == contract.schema_version
            and evidence.actor_id == contract.actor.subject_id
            and evidence.policy_decision == fresh.decision
            and evidence.policy_version == fresh.policy_version
            and evidence.policy_fingerprint == fresh.policy_fingerprint
            and evidence.expires_at == contract.expires_at
        )
        if not bound:
            return ApprovalCheck(accepted=False, reason="approval_binding_mismatch")
        if evidence.decision != "APPROVE":
            return ApprovalCheck(
                accepted=False, reason=f"simulated_{evidence.decision.lower()}"
            )
        self._accepted_evidence_ids.add(evidence.evidence_id)
        return ApprovalCheck(accepted=True, reason="simulated_approval_valid")

    @staticmethod
    def _fresh_decision(
        contract: DIEC,
        now: str,
        trusted_catalog: TrustedServiceCatalog | None,
        valid_permission_snapshots: Iterable[str],
    ) -> RiskPolicyDecision:
        if _instant(now) >= _instant(contract.expires_at):
            raise ValueError("stale_contract")
        policy = DeterministicRiskPolicy().evaluate(
            contract,
            trusted_catalog=trusted_catalog,
            valid_permission_snapshots=valid_permission_snapshots,
        )
        if policy.decision == "DENY":
            raise ValueError("policy_denied")
        return policy
