"""Local-only issuance and independent validation for DIECs; no execution path."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable
from datetime import datetime, timezone
from typing import Any

from pydantic import ValidationError

from .diec_models import (
    DIEC,
    ActorBinding,
    ApprovalRecord,
    ContractIntegrity,
    EvidenceRef,
    InputBinding,
    PolicyDecision,
    ResolvedIntent,
    SafetyBounds,
    ServiceBinding,
)
from .intent_understanding import IntentUnderstanding
from .service_catalog import TrustedServiceCatalog
from .workflow_models import WorkflowGraph, WorkflowValidationResult

CANONICALIZATION = "raha-json-c14n-1"


class ContractRejected(ValueError):
    """Raised when issuance evidence is incomplete or unsafe."""


def canonical_json(value: Any) -> bytes:
    """Canonical UTF-8 JSON: sorted keys, compact separators, finite values only."""
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def fingerprint(value: Any) -> str:
    return hashlib.sha256(canonical_json(value)).hexdigest()


def parse_canonical_json(raw: str | bytes) -> dict[str, Any]:
    def reject_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ContractRejected("duplicate JSON key")
            result[key] = value
        return result

    value = json.loads(raw, object_pairs_hook=reject_duplicates)
    if not isinstance(value, dict) or canonical_json(value) != (
        raw.encode("utf-8") if isinstance(raw, str) else raw
    ):
        raise ContractRejected("contract is not canonical JSON")
    return value


def immutable_projection(contract: DIEC | dict[str, Any]) -> dict[str, Any]:
    value = (
        contract.model_dump(mode="json")
        if isinstance(contract, DIEC)
        else dict(contract)
    )
    value["integrity"] = {"canonicalization": CANONICALIZATION, "algorithm": "sha256"}
    # An approval binds this projection.  Its self-referential fingerprint slot
    # is normalized, while approver identity, role, and time remain protected.
    for approval in value.get("approvals", []):
        approval["approved_fingerprint"] = ""
    return value


def _ref(identifier: str, value: Any) -> EvidenceRef:
    return EvidenceRef(
        identifier=identifier, version="1.0.0", fingerprint=fingerprint(value)
    )


class MinimalRiskPolicy:
    """Deterministic research policy; it does not approve an action or execute it."""

    VERSION = EvidenceRef(
        identifier="minimal-research-policy",
        version="1.0.0",
        fingerprint=fingerprint({"policy": "minimal-research-policy", "version": 1}),
    )

    def decide(
        self, services: Iterable[ServiceBinding], intent: ResolvedIntent
    ) -> PolicyDecision:
        effects = tuple(
            effect for service in services for effect in service.expected_effects
        )
        requires_human = (
            bool(intent.assumptions or intent.unresolved_ambiguities)
            or any(service.risk_level != "low" for service in services)
            or any(
                "Creates" in effect
                or "Records" in effect
                or "Marks" in effect
                or "Replaces" in effect
                or "Appends" in effect
                for effect in effects
            )
        )
        return PolicyDecision(
            decision="approval_required"
            if requires_human
            else "approved_without_human",
            rationale_code="human-review-required"
            if requires_human
            else "read-only-bounded",
            policy=self.VERSION,
        )


class DIECIssuer:
    """Assembles only complete, independently workflow-validated local contracts."""

    def __init__(
        self,
        catalog: TrustedServiceCatalog,
        *,
        issuer_id: str = "local-research-issuer",
        policy: MinimalRiskPolicy | None = None,
    ) -> None:
        self._catalog, self._issuer, self._policy = (
            catalog,
            issuer_id,
            policy or MinimalRiskPolicy(),
        )

    def issue(
        self,
        *,
        contract_id: str,
        nonce: str,
        issued_at: str,
        expires_at: str,
        intent: IntentUnderstanding,
        actor: ActorBinding,
        graph: WorkflowGraph,
        workflow_result: WorkflowValidationResult,
        normalized_inputs: dict[tuple[str, str], Any],
        catalog_snapshot: EvidenceRef,
        approval: ApprovalRecord | None = None,
        supersedes: EvidenceRef | None = None,
    ) -> DIEC:
        if (
            not workflow_result.valid
            or intent.ambiguities
            or intent.unsupported_aspects
            or any(goal.missing_information for goal in intent.goals)
        ):
            raise ContractRejected("incomplete or unvalidated intent/workflow")
        if _instant(expires_at) <= _instant(issued_at):
            raise ContractRejected("expiry must be after issuance")
        services: list[ServiceBinding] = []
        inputs: list[InputBinding] = []
        for node in graph.nodes:
            descriptor = self._catalog.get(node.service_id)
            if descriptor is None or not set(descriptor.required_permissions).issubset(
                actor.granted_permissions
            ):
                raise ContractRejected("service is unknown or unauthorized")
            services.append(
                ServiceBinding(
                    service_id=descriptor.service_id,
                    descriptor=_ref(
                        descriptor.service_id, descriptor.model_dump(mode="json")
                    ),
                    required_permissions=descriptor.required_permissions,
                    input_schema_fingerprint=fingerprint(descriptor.input_schema),
                    expected_effects=descriptor.business_effects,
                    risk_level=descriptor.risk.level,
                )
            )
            for name in descriptor.input_schema.get("required", []):
                key = (node.node_id, name)
                if key not in normalized_inputs:
                    raise ContractRejected(
                        f"missing normalized input: {node.node_id}.{name}"
                    )
                value = normalized_inputs[key]
                inputs.append(
                    InputBinding(
                        node_id=node.node_id,
                        name=name,
                        value=value,
                        value_fingerprint=fingerprint(value),
                    )
                )
        resolved = ResolvedIntent(
            goals=tuple(goal.intent for goal in intent.goals),
            entities=tuple(
                (entity.name, entity.value)
                for goal in intent.goals
                for entity in goal.entities
            ),
            constraints=tuple(
                item.description for goal in intent.goals for item in goal.constraints
            ),
            evidence=_ref("intent-understanding", intent.model_dump(mode="json")),
        )
        decision = self._policy.decide(services, resolved)
        if decision.decision == "approval_required" and approval is None:
            status = "approval_pending"
            approvals = ()
        else:
            status = "approved"
            approvals = () if approval is None else (approval,)
        risk_rank = {"low": 0, "medium": 1, "high": 2}
        max_risk = max(
            (service.risk_level for service in services), key=risk_rank.__getitem__
        )
        safety = SafetyBounds(
            preconditions=tuple(
                p
                for service in services
                for p in (
                    self._catalog.get(service.service_id).preconditions
                    if self._catalog.get(service.service_id)
                    else ()
                )
            ),
            expected_effects=tuple(
                effect for service in services for effect in service.expected_effects
            ),
            allowed_effect_scope=tuple(service.service_id for service in services),
            max_operation_count=len(services),
            risk_level=max_risk,
            policy=decision.policy,
        )
        provisional = DIEC(
            contract_id=contract_id,
            issued_at=issued_at,
            expires_at=expires_at,
            status=status,
            issuer_id=self._issuer,
            nonce=nonce,
            supersedes=supersedes,
            intent=resolved,
            actor=actor,
            catalog=catalog_snapshot,
            workflow=_ref("workflow", graph.model_dump(mode="json")),
            workflow_validation=_ref(
                "workflow-validation", workflow_result.model_dump(mode="json")
            ),
            services=tuple(services),
            inputs=tuple(inputs),
            safety=safety,
            policy_decision=decision,
            approvals=approvals,
            integrity=ContractIntegrity(content_fingerprint="0" * 64),
        )
        content_hash = fingerprint(immutable_projection(provisional))
        if approval is not None and approval.approved_fingerprint != content_hash:
            raise ContractRejected(
                "approval does not bind the exact contract fingerprint"
            )
        return provisional.model_copy(
            update={"integrity": ContractIntegrity(content_fingerprint=content_hash)}
        )


class IndependentDIECValidator:
    """Revalidates a contract against pinned local evidence; no issuer dependency."""

    def validate(
        self,
        contract: DIEC | str | bytes,
        *,
        now: str,
        valid_permission_snapshots: Iterable[str],
        trusted_catalog: TrustedServiceCatalog | None = None,
        used_nonces: Iterable[str] = (),
    ) -> tuple[bool, str]:
        try:
            if isinstance(contract, (str, bytes)):
                contract = DIEC.model_validate(parse_canonical_json(contract))
            if (
                contract.integrity.canonicalization != CANONICALIZATION
                or contract.integrity.content_fingerprint
                != fingerprint(immutable_projection(contract))
            ):
                return False, "fingerprint_mismatch"
            if _instant(now) >= _instant(contract.expires_at):
                return False, "expired"
            if contract.status != "approved":
                return False, "not_approved"
            if trusted_catalog is None:
                return False, "catalog_unavailable"
            if contract.actor.permission_snapshot.fingerprint not in set(
                valid_permission_snapshots
            ):
                return False, "permission_snapshot_unavailable"
            if contract.nonce in set(used_nonces):
                return False, "replay_detected"
            for service in contract.services:
                descriptor = trusted_catalog.get(service.service_id)
                if (
                    descriptor is None
                    or service.descriptor.fingerprint
                    != fingerprint(descriptor.model_dump(mode="json"))
                    or service.input_schema_fingerprint
                    != fingerprint(descriptor.input_schema)
                ):
                    return False, "service_metadata_drift"
                if not set(service.required_permissions).issubset(
                    contract.actor.granted_permissions
                ):
                    return False, "unauthorized_permission"
            if contract.policy_decision.decision == "approval_required" and (
                not contract.approvals
                or any(
                    item.approved_fingerprint != contract.integrity.content_fingerprint
                    for item in contract.approvals
                )
            ):
                return False, "approval_mismatch"
            return True, "valid_non_authoritative"
        except (ValidationError, ValueError, TypeError, json.JSONDecodeError):
            return False, "invalid_contract"


def material_change(previous: DIEC, candidate: DIEC) -> bool:
    """Any immutable projection difference requires a fresh successor and approval."""
    return immutable_projection(previous) != immutable_projection(candidate)


def _instant(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ContractRejected("timestamp must include UTC offset")
    return parsed.astimezone(timezone.utc)
