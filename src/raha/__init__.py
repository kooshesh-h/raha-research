"""Local-only research primitives for RAHA."""

from .diec import DIECIssuer, IndependentDIECValidator, MinimalRiskPolicy
from .diec_models import DIEC
from .governed_execution import ExecutionRecord, GovernedMockExecutor, StateChange
from .human_approval import ApprovalEvidence, ApprovalSummary, SimulatedApprovalEngine
from .intent_understanding import IntentUnderstanding, IntentUnderstandingEngine
from .models import ServiceDescriptor
from .risk_policy import DeterministicRiskPolicy, RiskPolicyDecision
from .service_catalog import TrustedServiceCatalog, build_ecommerce_catalog
from .service_discovery import ServiceDiscovery
from .service_selection import DynamicServiceSelector, ServiceSelectionResult
from .workflow_synthesis import (
    WorkflowSynthesisEngine,
    WorkflowSynthesizer,
    WorkflowValidator,
)
from .workflow_validation import IndependentWorkflowValidator

__all__ = [
    "ServiceDescriptor",
    "TrustedServiceCatalog",
    "ServiceDiscovery",
    "build_ecommerce_catalog",
    "IntentUnderstanding",
    "IntentUnderstandingEngine",
    "DynamicServiceSelector",
    "ServiceSelectionResult",
    "WorkflowSynthesizer",
    "WorkflowSynthesisEngine",
    "WorkflowValidator",
    "IndependentWorkflowValidator",
    "DIEC",
    "DIECIssuer",
    "IndependentDIECValidator",
    "MinimalRiskPolicy",
    "DeterministicRiskPolicy",
    "RiskPolicyDecision",
    "ApprovalEvidence",
    "ApprovalSummary",
    "SimulatedApprovalEngine",
    "ExecutionRecord",
    "GovernedMockExecutor",
]
"""RAHA local research package."""
