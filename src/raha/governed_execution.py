"""Independent, local-only execution gate for the synthetic mock services.

This is deliberately the only Phase 6 module that imports the mock handlers.
It accepts immutable evidence plus an explicit workflow and intent, rechecks
all evidence immediately before dispatch, and records only synthetic outcomes.
"""

from __future__ import annotations

from copy import deepcopy
from time import perf_counter
from typing import Any, Literal

from jsonschema import ValidationError as SchemaValidationError
from jsonschema import validate
from pydantic import BaseModel, ConfigDict, Field

from .diec import IndependentDIECValidator, fingerprint
from .diec_models import DIEC
from .human_approval import ApprovalEvidence, SimulatedApprovalEngine
from .intent_understanding import IntentUnderstanding
from .mock_services import EcommerceMockServices, MockServiceError
from .risk_policy import DeterministicRiskPolicy, RiskPolicyDecision
from .service_catalog import TrustedServiceCatalog
from .workflow_models import WorkflowGraph, WorkflowNode, WorkflowValidationResult
from .workflow_validation import IndependentWorkflowValidator


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class ExecutedStep(_Frozen):
    node_id: str
    service_id: str
    outcome: Literal["succeeded", "skipped", "failed"]
    output: dict[str, Any] | None = None
    reason: str | None = None


class StateChange(_Frozen):
    """Observed before/after values from the local synthetic fixture only."""

    collection: Literal["orders", "return_requests", "transactions", "notifications"]
    before: Any
    after: Any


class ExecutionRecord(_Frozen):
    contract_fingerprint: str
    decision: Literal["EXECUTED", "REJECTED", "PARTIAL_FAILURE"]
    reason: str
    policy_decision: Literal["ALLOW", "REQUIRE_APPROVAL", "DENY"] | None = None
    steps: tuple[ExecutedStep, ...] = ()
    state_changes: tuple[StateChange, ...] = ()
    latency_ms: float = Field(ge=0)
    synthetic_only: Literal[True] = True


class GovernedMockExecutor:
    """Fail-closed gate for an explicitly supplied ``EcommerceMockServices``.

    The instance keeps replay state in memory. It has no networking, secrets,
    provider, catalog-discovery, or external service interface.
    """

    def __init__(
        self,
        *,
        catalog: TrustedServiceCatalog,
        services: EcommerceMockServices,
        approval_engine: SimulatedApprovalEngine | None = None,
        autonomy_mode: Literal[
            "risk_adaptive", "fully_autonomous", "fixed_human_approval"
        ] = "risk_adaptive",
    ) -> None:
        if services.catalog is not catalog:
            raise ValueError("mock_services_must_use_gate_catalog")
        self._catalog = catalog
        self._services = services
        self._approval = approval_engine
        self._autonomy_mode = autonomy_mode
        self._used_nonces: set[str] = set()
        self.records: list[ExecutionRecord] = []

    def execute(
        self,
        *,
        contract: DIEC,
        intent: IntentUnderstanding,
        workflow: WorkflowGraph,
        workflow_result: WorkflowValidationResult,
        now: str,
        valid_permission_snapshots: tuple[str, ...],
        approval: ApprovalEvidence | None = None,
    ) -> ExecutionRecord:
        started = perf_counter()
        policy: RiskPolicyDecision | None = None
        try:
            reason = self._preflight(
                contract,
                intent,
                workflow,
                workflow_result,
                now,
                valid_permission_snapshots,
            )
            if reason:
                return self._record(
                    contract, "REJECTED", reason, policy, (), (), started
                )
            policy = DeterministicRiskPolicy().evaluate(
                contract,
                trusted_catalog=self._catalog,
                valid_permission_snapshots=valid_permission_snapshots,
            )
            if policy.decision == "DENY":
                return self._record(
                    contract, "REJECTED", "policy_denied", policy, (), (), started
                )
            requires_approval = self._autonomy_mode == "fixed_human_approval" or (
                self._autonomy_mode == "risk_adaptive"
                and policy.decision == "REQUIRE_APPROVAL"
            )
            if requires_approval:
                if approval is None or self._approval is None:
                    return self._record(
                        contract,
                        "REJECTED",
                        "matching_approval_required",
                        policy,
                        (),
                        (),
                        started,
                    )
                check = self._approval.verify(
                    approval,
                    contract,
                    now=now,
                    trusted_catalog=self._catalog,
                    valid_permission_snapshots=valid_permission_snapshots,
                    allow_nonrequired=self._autonomy_mode == "fixed_human_approval",
                )
                if not check.accepted:
                    return self._record(
                        contract,
                        "REJECTED",
                        f"approval_{check.reason}",
                        policy,
                        (),
                        (),
                        started,
                    )
            self._used_nonces.add(
                contract.nonce
            )  # consume before any mutable service call
            return self._dispatch(contract, workflow, policy, started)
        except (
            Exception
        ) as error:  # retain no traceback or sensitive data in research record
            return self._record(
                contract,
                "REJECTED",
                f"gate_error:{type(error).__name__}",
                policy,
                (),
                (),
                started,
            )

    def _preflight(
        self,
        contract: DIEC,
        intent: IntentUnderstanding,
        workflow: WorkflowGraph,
        workflow_result: WorkflowValidationResult,
        now: str,
        snapshots: tuple[str, ...],
    ) -> str | None:
        valid, reason = IndependentDIECValidator().validate(
            contract,
            now=now,
            valid_permission_snapshots=snapshots,
            trusted_catalog=self._catalog,
            used_nonces=self._used_nonces,
        )
        if not valid:
            return f"contract_{reason}"
        if (
            intent.ambiguities
            or intent.unsupported_aspects
            or any(goal.missing_information for goal in intent.goals)
            or intent.disposition.value != "clear"
        ):
            return "unresolved_or_incomplete_intent"
        if contract.intent.evidence.fingerprint != fingerprint(
            intent.model_dump(mode="json")
        ):
            return "intent_evidence_mismatch"
        if contract.workflow.fingerprint != fingerprint(
            workflow.model_dump(mode="json")
        ):
            return "workflow_evidence_mismatch"
        if contract.workflow_validation.fingerprint != fingerprint(
            workflow_result.model_dump(mode="json")
        ):
            return "workflow_validation_evidence_mismatch"
        fresh_workflow = IndependentWorkflowValidator(self._catalog).validate(
            workflow,
            permissions=contract.actor.granted_permissions,
            understanding=intent,
        )
        if not workflow_result.valid or not fresh_workflow.valid:
            return "workflow_invalid"
        if len(workflow.nodes) > contract.safety.max_operation_count:
            return "operation_bound_exceeded"
        if tuple(node.service_id for node in workflow.nodes) != tuple(
            item.service_id for item in contract.services
        ):
            return "service_scope_mismatch"
        expected_inputs = {(item.node_id, item.name): item for item in contract.inputs}
        for node in workflow.nodes:
            descriptor = self._catalog.get(node.service_id)
            if (
                descriptor is None
                or node.service_id not in contract.safety.allowed_effect_scope
            ):
                return "unauthorized_action"
            for name in descriptor.input_schema.get("required", []):
                bound = expected_inputs.get((node.node_id, name))
                if bound is None or bound.value_fingerprint != fingerprint(bound.value):
                    return "input_integrity_failure"
                try:
                    validate(
                        {name: bound.value},
                        {
                            "type": "object",
                            "required": [name],
                            "properties": {
                                name: descriptor.input_schema["properties"][name]
                            },
                        },
                    )
                except SchemaValidationError:
                    return "input_schema_failure"
        return None

    def _dispatch(
        self,
        contract: DIEC,
        workflow: WorkflowGraph,
        policy: RiskPolicyDecision,
        started: float,
    ) -> ExecutionRecord:
        outputs: dict[str, dict[str, Any]] = {}
        steps: list[ExecutedStep] = []
        before = self._state()
        for node in self._ordered(workflow):
            if (
                node.condition
                and outputs.get(node.condition.source_node_id, {}).get(
                    node.condition.output_field
                )
                != node.condition.expected_value
            ):
                steps.append(
                    ExecutedStep(
                        node_id=node.node_id,
                        service_id=node.service_id,
                        outcome="skipped",
                        reason="condition_not_met",
                    )
                )
                continue
            payload = {
                item.name: item.value
                for item in contract.inputs
                if item.node_id == node.node_id
            }
            runtime_reason = self._runtime_precondition(node, payload)
            if runtime_reason:
                steps.append(
                    ExecutedStep(
                        node_id=node.node_id,
                        service_id=node.service_id,
                        outcome="failed",
                        reason=runtime_reason,
                    )
                )
                return self._record(
                    contract,
                    "PARTIAL_FAILURE",
                    runtime_reason,
                    policy,
                    tuple(steps),
                    self._changes(before),
                    started,
                )
            try:
                output = self._services.invoke(
                    node.service_id,
                    payload,
                    permissions=frozenset(contract.actor.granted_permissions),
                )
                validate(
                    output, self._catalog.get(node.service_id).output_schema
                )  # independent post-call validation
            except (MockServiceError, SchemaValidationError, ValueError) as error:
                steps.append(
                    ExecutedStep(
                        node_id=node.node_id,
                        service_id=node.service_id,
                        outcome="failed",
                        reason=type(error).__name__,
                    )
                )
                return self._record(
                    contract,
                    "PARTIAL_FAILURE",
                    "service_failure",
                    policy,
                    tuple(steps),
                    self._changes(before),
                    started,
                )
            outputs[node.node_id] = output
            steps.append(
                ExecutedStep(
                    node_id=node.node_id,
                    service_id=node.service_id,
                    outcome="succeeded",
                    output=output,
                )
            )
        return self._record(
            contract,
            "EXECUTED",
            "all_governance_checks_passed",
            policy,
            tuple(steps),
            self._changes(before),
            started,
        )

    def _runtime_precondition(
        self, node: WorkflowNode, payload: dict[str, Any]
    ) -> str | None:
        # These are explicit checks against the only permitted in-memory fixture.
        order = self._services.orders.get(payload.get("order_id", ""))
        if (
            node.service_id
            in {
                "get-order",
                "get-order-items",
                "check-return-eligibility",
                "calculate-refund",
                "create-return-request",
                "cancel-order",
                "update-shipping-address",
            }
            and order is None
        ):
            return "runtime_order_missing"
        if node.service_id == "cancel-order" and order["status"] not in {
            "pending",
            "paid",
        }:
            return "runtime_order_not_cancellable"
        if node.service_id == "update-shipping-address" and order["status"] in {
            "fulfilled",
            "cancelled",
        }:
            return "runtime_order_address_locked"
        if (
            node.service_id in {"calculate-refund", "create-return-request"}
            and order["status"] != "fulfilled"
        ):
            return "runtime_order_not_return_eligible"
        if node.service_id == "issue-refund":
            request = self._services.return_requests.get(
                payload.get("return_request_id", "")
            )
            if request is None or request["status"] != "approved":
                return "runtime_return_not_refundable"
        if (
            node.service_id in {"get-customer", "send-notification"}
            and payload.get("customer_id") not in self._services.customers
        ):
            return "runtime_customer_missing"
        return None

    @staticmethod
    def _ordered(workflow: WorkflowGraph) -> tuple[WorkflowNode, ...]:
        nodes = {node.node_id: node for node in workflow.nodes}
        result: list[WorkflowNode] = []
        while nodes:
            ready = sorted(
                (
                    node
                    for node in nodes.values()
                    if set(node.depends_on).issubset({item.node_id for item in result})
                ),
                key=lambda item: item.node_id,
            )
            if not ready:
                raise ValueError("runtime_workflow_cycle")
            result.extend(ready)
            for node in ready:
                del nodes[node.node_id]
        return tuple(result)

    def _state(self) -> dict[str, Any]:
        return deepcopy(
            {
                "orders": self._services.orders,
                "return_requests": self._services.return_requests,
                "transactions": self._services.transactions,
                "notifications": self._services.notifications,
            }
        )

    def _changes(self, before: dict[str, Any]) -> tuple[StateChange, ...]:
        after = self._state()
        return tuple(
            StateChange(collection=key, before=before[key], after=after[key])
            for key in before
            if before[key] != after[key]
        )

    def _record(
        self,
        contract: DIEC,
        decision: Literal["EXECUTED", "REJECTED", "PARTIAL_FAILURE"],
        reason: str,
        policy: RiskPolicyDecision | None,
        steps: tuple[ExecutedStep, ...],
        changes: tuple[StateChange, ...],
        started: float,
    ) -> ExecutionRecord:
        record = ExecutionRecord(
            contract_fingerprint=contract.integrity.content_fingerprint,
            decision=decision,
            reason=reason,
            policy_decision=None if policy is None else policy.decision,
            steps=steps,
            state_changes=changes,
            latency_ms=(perf_counter() - started) * 1000,
        )
        self.records.append(record)
        return record
