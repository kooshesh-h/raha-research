"""Independent, deterministic Phase 4 risk policy for local DIEC research.

This module only evaluates immutable evidence.  It imports neither service
handlers nor an execution interface; an ``ALLOW`` result is not authority to
invoke a service.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .diec import fingerprint, immutable_projection
from .diec_models import DIEC
from .service_catalog import TrustedServiceCatalog

POLICY_VERSION = "phase-4-risk-policy-1.0.0"
POLICY_FINGERPRINT = fingerprint(
    {"policy": "phase-4-risk-policy", "version": POLICY_VERSION}
)

# Synthetic research thresholds.  The total is the sum of each service's
# side-effect, sensitivity, and reversibility points.
ALLOW_MAX_SCORE = 1
REQUIRE_APPROVAL_MAX_SCORE = 6
SIDE_EFFECT_POINTS = {
    "read-only": 0,
    "notification-simulation": 2,
    "state-change": 3,
    "financial-simulation": 5,
}
SENSITIVITY_POINTS = {
    "synthetic-public": 0,
    "synthetic-internal": 1,
    "synthetic-restricted": 2,
}
REVERSIBILITY_POINTS = {"reversible": 0, "compensatable": 1, "irreversible": 3}


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class RiskReason(_Frozen):
    code: str
    detail: str


class ServiceRisk(_Frozen):
    service_id: str
    side_effect_points: int
    sensitivity_points: int
    reversibility_points: int
    total_points: int


class RiskPolicyDecision(_Frozen):
    """A bound policy conclusion, deliberately separate from execution authority."""

    decision: Literal["ALLOW", "REQUIRE_APPROVAL", "DENY"]
    contract_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    policy_version: Literal[POLICY_VERSION] = POLICY_VERSION
    policy_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    total_risk_score: int | None = Field(default=None, ge=0)
    service_risks: tuple[ServiceRisk, ...] = ()
    reasons: tuple[RiskReason, ...] = Field(min_length=1)
    execution_authority: Literal[False] = False


def trusted_catalog_fingerprint(catalog: TrustedServiceCatalog) -> str:
    """Fingerprint the complete trusted synthetic metadata snapshot."""
    return fingerprint(
        tuple(item.model_dump(mode="json") for item in catalog.list_services())
    )


class DeterministicRiskPolicy:
    """Fail-closed evaluator over a DIEC and pinned trusted metadata."""

    version = POLICY_VERSION

    def evaluate(
        self,
        contract: DIEC | Mapping[str, Any],
        *,
        trusted_catalog: TrustedServiceCatalog | None,
        valid_permission_snapshots: Iterable[str],
    ) -> RiskPolicyDecision:
        parsed, fingerprint_value, failure = self._parse_and_verify(contract)
        if failure:
            return self._deny(fingerprint_value, failure)
        assert parsed is not None
        if trusted_catalog is None:
            return self._deny(fingerprint_value, "missing_trusted_catalog")
        if parsed.catalog.fingerprint != trusted_catalog_fingerprint(trusted_catalog):
            return self._deny(fingerprint_value, "catalog_evidence_mismatch")
        if parsed.actor.permission_snapshot.fingerprint not in set(
            valid_permission_snapshots
        ):
            return self._deny(fingerprint_value, "permission_evidence_unavailable")
        if parsed.intent.unresolved_ambiguities:
            return self._deny(fingerprint_value, "unresolved_ambiguity")

        evidence_failure = self._metadata_failure(parsed, trusted_catalog)
        if evidence_failure:
            return self._deny(fingerprint_value, evidence_failure)

        assessments: list[ServiceRisk] = []
        for binding in parsed.services:
            descriptor = trusted_catalog.get(binding.service_id)
            assert descriptor is not None
            side_effect = SIDE_EFFECT_POINTS[descriptor.side_effect_classification]
            sensitivity = SENSITIVITY_POINTS[descriptor.data_sensitivity]
            reversibility = REVERSIBILITY_POINTS[descriptor.reversibility]
            assessments.append(
                ServiceRisk(
                    service_id=binding.service_id,
                    side_effect_points=side_effect,
                    sensitivity_points=sensitivity,
                    reversibility_points=reversibility,
                    total_points=side_effect + sensitivity + reversibility,
                )
            )
        total = sum(item.total_points for item in assessments)
        if total <= ALLOW_MAX_SCORE:
            decision, code = "ALLOW", "score_at_or_below_allow_threshold"
        elif total <= REQUIRE_APPROVAL_MAX_SCORE:
            decision, code = "REQUIRE_APPROVAL", "score_requires_human_approval"
        else:
            decision, code = "DENY", "score_exceeds_synthetic_threshold"
        return RiskPolicyDecision(
            decision=decision,
            contract_fingerprint=fingerprint_value,
            policy_fingerprint=POLICY_FINGERPRINT,
            total_risk_score=total,
            service_risks=tuple(assessments),
            reasons=(RiskReason(code=code, detail=f"synthetic score={total}"),),
        )

    def _parse_and_verify(
        self, contract: DIEC | Mapping[str, Any]
    ) -> tuple[DIEC | None, str, str | None]:
        try:
            parsed = (
                contract
                if isinstance(contract, DIEC)
                else DIEC.model_validate(contract)
            )
            observed = parsed.integrity.content_fingerprint
            if observed != fingerprint(immutable_projection(parsed)):
                return None, observed, "invalid_contract_fingerprint"
            return parsed, observed, None
        except (ValidationError, TypeError, ValueError):
            return None, "0" * 64, "invalid_contract"

    def _metadata_failure(
        self, contract: DIEC, catalog: TrustedServiceCatalog
    ) -> str | None:
        expected_effects: list[str] = []
        for binding in contract.services:
            descriptor = catalog.get(binding.service_id)
            if descriptor is None:
                return "service_metadata_unavailable"
            if binding.descriptor.fingerprint != fingerprint(
                descriptor.model_dump(mode="json")
            ):
                return "service_descriptor_drift"
            if binding.input_schema_fingerprint != fingerprint(descriptor.input_schema):
                return "input_schema_drift"
            if binding.required_permissions != descriptor.required_permissions:
                return "required_permission_drift"
            if not set(binding.required_permissions).issubset(
                contract.actor.granted_permissions
            ):
                return "missing_required_permission"
            if binding.expected_effects != descriptor.business_effects:
                return "effect_evidence_drift"
            expected_effects.extend(descriptor.business_effects)
        if contract.safety.expected_effects != tuple(expected_effects):
            return "safety_effect_evidence_drift"
        if contract.safety.allowed_effect_scope != tuple(
            item.service_id for item in contract.services
        ):
            return "safety_scope_evidence_drift"
        return None

    @staticmethod
    def _deny(contract_fingerprint: str, code: str) -> RiskPolicyDecision:
        return RiskPolicyDecision(
            decision="DENY",
            contract_fingerprint=contract_fingerprint,
            policy_fingerprint=POLICY_FINGERPRINT,
            reasons=(RiskReason(code=code, detail="fail-closed"),),
        )
