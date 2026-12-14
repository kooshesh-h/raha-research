import pytest
from jsonschema import ValidationError

from raha.mock_services import (
    AuthorizationError,
    EcommerceMockServices,
    MockServiceError,
)


def test_direct_invocation_enforces_permission_and_schema():
    services = EcommerceMockServices()
    with pytest.raises(AuthorizationError):
        services.invoke("get-order", {"order_id": "ORD-001"}, permissions=set())
    with pytest.raises(ValidationError):
        services.invoke("get-order", {}, permissions={"order.read"})


def test_invocation_rejects_unknown_nested_input_and_invalid_handler_output():
    services = EcommerceMockServices()
    invalid_address = {
        "line1": "2 Test Way",
        "city": "Limassol",
        "postal_code": "3030",
        "country": "CY",
        "admin": True,
    }
    with pytest.raises(ValidationError):
        services.invoke(
            "update-shipping-address",
            {"order_id": "ORD-001", "shipping_address": invalid_address},
            permissions={"order.update_shipping"},
        )

    services._get_order = lambda _payload: {"order": []}
    with pytest.raises(ValidationError):
        services.invoke(
            "get-order", {"order_id": "ORD-001"}, permissions={"order.read"}
        )


def test_all_operations_have_valid_outputs_with_synthetic_state():
    services = EcommerceMockServices()

    def call(operation, payload, permission):
        return services.invoke(operation, payload, permissions={permission})

    assert (
        call("get-customer", {"customer_id": "CUST-001"}, "customer.read")["customer"][
            "name"
        ]
        == "Ada Synthetic"
    )
    assert (
        call("get-order", {"order_id": "ORD-001"}, "order.read")["order"]["id"]
        == "ORD-001"
    )
    assert (
        len(call("get-order-items", {"order_id": "ORD-001"}, "order.read")["items"])
        == 1
    )
    assert call("check-return-eligibility", {"order_id": "ORD-002"}, "return.evaluate")[
        "eligible"
    ]
    assert (
        call("calculate-refund", {"order_id": "ORD-002"}, "refund.calculate")[
            "refund_amount"
        ]
        == 10.0
    )
    request = call("create-return-request", {"order_id": "ORD-002"}, "return.create")[
        "return_request"
    ]
    assert (
        call("issue-refund", {"return_request_id": request["id"]}, "refund.issue")[
            "transaction"
        ]["id"]
        == "TXN-001"
    )
    assert (
        call("cancel-order", {"order_id": "ORD-001"}, "order.cancel")["order"]["status"]
        == "cancelled"
    )
    fresh = EcommerceMockServices()
    address = {
        "line1": "2 Test Way",
        "city": "Limassol",
        "postal_code": "3030",
        "country": "CY",
    }
    assert (
        fresh.invoke(
            "update-shipping-address",
            {"order_id": "ORD-001", "shipping_address": address},
            permissions={"order.update_shipping"},
        )["order"]["shipping_address"]
        == address
    )
    assert (
        fresh.invoke(
            "send-notification",
            {"customer_id": "CUST-001", "message": "Synthetic message"},
            permissions={"notification.send"},
        )["notification"]["id"]
        == "NOT-001"
    )


def test_fixtures_are_deterministic_and_resettable():
    services = EcommerceMockServices()
    services.invoke(
        "cancel-order", {"order_id": "ORD-001"}, permissions={"order.cancel"}
    )
    services.reset()
    assert (
        services.invoke(
            "get-order", {"order_id": "ORD-001"}, permissions={"order.read"}
        )["order"]["status"]
        == "paid"
    )
    assert EcommerceMockServices().orders == EcommerceMockServices().orders
    with pytest.raises(MockServiceError):
        services.invoke(
            "cancel-order", {"order_id": "ORD-002"}, permissions={"order.cancel"}
        )
