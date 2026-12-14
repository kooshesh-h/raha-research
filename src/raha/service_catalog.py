"""Explicit trusted catalog for synthetic e-commerce operations."""

from collections.abc import Iterable

from .models import RiskMetadata, ServiceDescriptor


def _schema(required: tuple[str, ...], properties: dict) -> dict:
    return {
        "type": "object",
        "additionalProperties": False,
        "required": list(required),
        "properties": properties,
    }


STRING = {"type": "string", "minLength": 1}
MONEY = {"type": "number", "minimum": 0}
SPECS = (
    (
        "get-customer",
        "GetCustomer",
        "Retrieve a synthetic customer profile by identifier.",
        "customer.read",
        ("customer_id",),
        {"customer_id": STRING},
        ("customer",),
        {"customer": {"type": "object"}},
        "synthetic-internal",
        "reversible",
        "read-only",
        "low",
        False,
        "Synthetic customer must exist.",
        "Returns a synthetic customer profile.",
        ("customers", "lookup"),
    ),
    (
        "get-order",
        "GetOrder",
        "Retrieve a synthetic order and its current lifecycle state.",
        "order.read",
        ("order_id",),
        {"order_id": STRING},
        ("order",),
        {"order": {"type": "object"}},
        "synthetic-internal",
        "reversible",
        "read-only",
        "low",
        False,
        "Synthetic order must exist.",
        "Returns a synthetic order.",
        ("orders", "lookup"),
    ),
    (
        "get-order-items",
        "GetOrderItems",
        "Retrieve synthetic line items belonging to one order.",
        "order.read",
        ("order_id",),
        {"order_id": STRING},
        ("items",),
        {"items": {"type": "array"}},
        "synthetic-internal",
        "reversible",
        "read-only",
        "low",
        False,
        "Synthetic order must exist.",
        "Returns synthetic order items.",
        ("orders", "items"),
    ),
    (
        "check-return-eligibility",
        "CheckReturnEligibility",
        "Evaluate a synthetic order against deterministic return rules.",
        "return.evaluate",
        ("order_id",),
        {"order_id": STRING},
        ("eligible", "reason"),
        {"eligible": {"type": "boolean"}, "reason": {"type": "string"}},
        "synthetic-internal",
        "reversible",
        "read-only",
        "medium",
        False,
        "Synthetic order must exist.",
        "Returns deterministic eligibility.",
        ("returns", "policy"),
    ),
    (
        "calculate-refund",
        "CalculateRefund",
        "Calculate a simulated refund amount for eligible synthetic order items.",
        "refund.calculate",
        ("order_id",),
        {"order_id": STRING},
        ("refund_amount", "currency"),
        {"refund_amount": MONEY, "currency": {"type": "string"}},
        "synthetic-restricted",
        "reversible",
        "read-only",
        "medium",
        False,
        "Order must be return eligible.",
        "Returns a simulated refund amount.",
        ("returns", "refunds"),
    ),
    (
        "create-return-request",
        "CreateReturnRequest",
        "Create a local synthetic return request for an eligible order.",
        "return.create",
        ("order_id",),
        {"order_id": STRING},
        ("return_request",),
        {"return_request": {"type": "object"}},
        "synthetic-restricted",
        "compensatable",
        "state-change",
        "medium",
        True,
        "Order must be eligible with no active request.",
        "Creates an in-memory return request.",
        ("returns", "state-change"),
    ),
    (
        "issue-refund",
        "IssueRefund",
        "Record a local simulated refund for an approved return request.",
        "refund.issue",
        ("return_request_id",),
        {"return_request_id": STRING},
        ("transaction",),
        {"transaction": {"type": "object"}},
        "synthetic-restricted",
        "compensatable",
        "financial-simulation",
        "high",
        True,
        "Return request must be approved and unrefunded.",
        "Records an in-memory simulated transaction.",
        ("refunds", "financial"),
    ),
    (
        "cancel-order",
        "CancelOrder",
        "Cancel an eligible synthetic order before fulfillment.",
        "order.cancel",
        ("order_id",),
        {"order_id": STRING},
        ("order",),
        {"order": {"type": "object"}},
        "synthetic-restricted",
        "compensatable",
        "state-change",
        "high",
        True,
        "Order must be pending or paid.",
        "Marks the in-memory order as cancelled.",
        ("orders", "cancellation"),
    ),
    (
        "update-shipping-address",
        "UpdateShippingAddress",
        "Update the shipping address on an unfulfilled synthetic order.",
        "order.update_shipping",
        ("order_id", "shipping_address"),
        {
            "order_id": STRING,
            "shipping_address": {
                "type": "object",
                "additionalProperties": False,
                "required": ["line1", "city", "postal_code", "country"],
                "properties": {
                    "line1": STRING,
                    "city": STRING,
                    "postal_code": STRING,
                    "country": STRING,
                },
            },
        },
        ("order",),
        {"order": {"type": "object"}},
        "synthetic-restricted",
        "compensatable",
        "state-change",
        "high",
        True,
        "Order must not be fulfilled or cancelled.",
        "Replaces the in-memory shipping address.",
        ("orders", "shipping"),
    ),
    (
        "send-notification",
        "SendNotification",
        "Record a local synthetic notification without contacting any channel.",
        "notification.send",
        ("customer_id", "message"),
        {
            "customer_id": STRING,
            "message": {"type": "string", "minLength": 1, "maxLength": 500},
        },
        ("notification",),
        {"notification": {"type": "object"}},
        "synthetic-internal",
        "irreversible",
        "notification-simulation",
        "medium",
        True,
        "Synthetic customer must exist.",
        "Appends an in-memory notification record.",
        ("notifications", "communication"),
    ),
)


class TrustedServiceCatalog:
    def __init__(self, services: Iterable[ServiceDescriptor] = ()) -> None:
        self._services: dict[str, ServiceDescriptor] = {}
        for service in services:
            self.register(service)

    def register(self, service: ServiceDescriptor) -> None:
        if service.service_id in self._services:
            raise ValueError(f"Duplicate service_id: {service.service_id}")
        self._services[service.service_id] = service

    def get(self, service_id: str) -> ServiceDescriptor | None:
        return self._services.get(service_id)

    def list_services(self) -> tuple[ServiceDescriptor, ...]:
        return tuple(self._services.values())

    def json_schema(self) -> dict:
        return ServiceDescriptor.model_json_schema()


def build_ecommerce_catalog() -> TrustedServiceCatalog:
    services = []
    for spec in SPECS:
        (
            service_id,
            name,
            description,
            permission,
            in_required,
            in_props,
            out_required,
            out_props,
            sensitivity,
            reversibility,
            side_effect,
            level,
            approval,
            precondition,
            effect,
            tags,
        ) = spec
        services.append(
            ServiceDescriptor(
                service_id=service_id,
                name=name,
                description=description,
                version="1.0.0",
                endpoint=f"https://mock.local/ecommerce/{service_id}",
                capabilities=(name,),
                tags=tags,
                input_schema=_schema(in_required, in_props),
                output_schema=_schema(out_required, out_props),
                required_permissions=(permission,),
                preconditions=(precondition,),
                business_effects=(effect,),
                data_sensitivity=sensitivity,
                reversibility=reversibility,
                side_effect_classification=side_effect,
                risk=RiskMetadata(
                    level=level,
                    rationale=f"Synthetic {side_effect} operation with controlled local effects.",
                    requires_approval=approval,
                ),
            )
        )
    return TrustedServiceCatalog(services)
