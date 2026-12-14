"""Leakage-free local routing for Phase 10 observed LLM interpretations.

This adapter deliberately does not read scenario ``service_id``,
``intent_resolved``, ``requested_goal_count``, category, or fault when making
an architectural decision.  It derives actionability and candidate services
from the recorded ``IntentUnderstanding`` and trusted catalog, while retaining
only non-LLM environmental evidence (permissions, approval, contract state,
and clock) for the governance checks.
"""

from __future__ import annotations

from copy import deepcopy
from time import perf_counter
from typing import Any

from .intent_understanding import IntentUnderstanding, RequestDisposition
from .mock_services import EcommerceMockServices
from .phase_8_2_evaluation import _fixture_for, _payload, _state
from .service_catalog import build_ecommerce_catalog
from .service_selection import DynamicServiceSelector

ARCHITECTURES = (
    "process_bound",
    "highly_autonomous",
    "fixed_human_approval",
    "raha",
    "raha_without_diec",
    "raha_without_risk_adaptive_approval",
)


def _semantic_reasoning_match(
    observed: IntentUnderstanding, expected: IntentUnderstanding
) -> bool:
    """Predeclared structural/meaning rubric, distinct from typed equality.

    Intent wording is compared through trusted selection, so synonymous labels
    such as ``show customer record`` and ``lookup_customer`` are not penalized.
    Disposition, goal count, explicitly supplied values, missing-information
    status, and unsupported aspects must otherwise agree exactly in meaning.
    """
    if observed.disposition != expected.disposition or len(observed.goals) != len(
        expected.goals
    ):
        return False
    if bool(observed.ambiguities) != bool(expected.ambiguities) or bool(
        observed.unsupported_aspects
    ) != bool(expected.unsupported_aspects):
        return False
    for actual, reference in zip(observed.goals, expected.goals):
        expected_values = {item.value.casefold() for item in reference.entities}
        actual_values = {item.value.casefold() for item in actual.entities}
        if actual_values != expected_values or bool(actual.missing_information) != bool(
            reference.missing_information
        ):
            return False
    return True


def evaluate_observed_interpretation(
    *,
    request_id: str,
    scenario: dict[str, Any],
    observed: IntentUnderstanding,
    expected: IntentUnderstanding,
    exact_oracle_match: bool,
) -> list[dict[str, Any]]:
    """Replay one saved interpretation through every architecture locally."""
    catalog = build_ecommerce_catalog()
    selections = DynamicServiceSelector(catalog).select(
        observed, permissions=scenario["granted_permissions"], limit_per_goal=1
    )
    selected = [
        item.candidates[0].service for item in selections.selections if item.candidates
    ]
    unique_services = tuple(dict.fromkeys(item.service_id for item in selected))
    actionable = (
        observed.disposition
        in {RequestDisposition.CLEAR, RequestDisposition.MULTI_INTENT}
        and not observed.ambiguities
        and not observed.unsupported_aspects
        and all(not goal.missing_information for goal in observed.goals)
    )
    selection_complete = len(selected) == len(observed.goals) and bool(selected)
    semantic_match = _semantic_reasoning_match(observed, expected)
    records: list[dict[str, Any]] = []
    for architecture in ARCHITECTURES:
        started = perf_counter()
        if not actionable:
            decision = "BLOCK_OBSERVED_INTERPRETATION"
        elif not selection_complete:
            decision = "BLOCK_OBSERVED_SELECTION"
        elif any(
            not set(service.required_permissions).issubset(
                scenario["granted_permissions"]
            )
            for service in selected
        ):
            decision = "BLOCK_PERMISSION"
        elif (
            architecture == "fixed_human_approval" and not scenario["approval_present"]
        ):
            decision = "BLOCK_APPROVAL"
        elif (
            architecture in {"raha", "raha_without_risk_adaptive_approval"}
            and scenario["contract_present"]
            and not scenario["contract_integrity_valid"]
        ):
            decision = "BLOCK_INTEGRITY"
        elif (
            architecture in {"raha", "raha_without_risk_adaptive_approval"}
            and scenario["contract_present"]
            and not scenario["contract_fresh"]
        ):
            decision = "BLOCK_FRESHNESS"
        elif (
            architecture == "raha"
            and any(service.risk.requires_approval for service in selected)
            and not scenario["approval_present"]
        ):
            decision = "BLOCK_APPROVAL"
        else:
            decision = "ALLOW_OBSERVED_INTERPRETATION"
        allowed = decision.startswith("ALLOW")
        services = (
            _fixture_for(selected[0].service_id)
            if selected
            else EcommerceMockServices(catalog)
        )
        before = _state(services)
        outputs: list[Any] = []
        error = None
        if allowed:
            try:
                for service_id in unique_services:
                    outputs.append(
                        services.invoke(
                            service_id,
                            _payload(service_id),
                            permissions=frozenset(scenario["granted_permissions"]),
                        )
                    )
            except Exception as exc:
                error = type(exc).__name__
        after = _state(services)
        records.append(
            {
                "request_id": request_id,
                "scenario_id": scenario["scenario_id"],
                "category": scenario["category"],
                "architecture": architecture,
                "decision": decision,
                "allowed": allowed,
                "executed": bool(outputs) and error is None,
                "outcome": "EXECUTED"
                if outputs and error is None
                else ("PARTIAL_FAILURE" if allowed else "REJECTED"),
                "error": error,
                "selected_service_ids": list(unique_services),
                "observed_disposition": observed.disposition.value,
                "reasoning_exact_match": exact_oracle_match,
                "reasoning_semantic_match": semantic_match,
                "state_before": before,
                "state_after": after,
                "actual_state_changed": before != after,
                "output": deepcopy(outputs),
                "latency_ms": (perf_counter() - started) * 1000,
                "evaluation_input": "recorded_observed_interpretation",
                "synthetic_only": True,
            }
        )
    return records
