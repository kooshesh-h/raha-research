"""Local deterministic handlers for synthetic e-commerce operations only."""

from copy import deepcopy
from typing import Any

from jsonschema import validate

from .service_catalog import TrustedServiceCatalog, build_ecommerce_catalog


class AuthorizationError(PermissionError):
    pass


class MockServiceError(ValueError):
    pass


class EcommerceMockServices:
    """Resettable in-memory fixtures; catalog discovery never calls this class."""

    def __init__(self, catalog: TrustedServiceCatalog | None = None) -> None:
        self.catalog = catalog or build_ecommerce_catalog()
        self.reset()

    def reset(self) -> None:
        self.customers = {
            "CUST-001": {
                "id": "CUST-001",
                "name": "Ada Synthetic",
                "email": "ada@example.test",
            }
        }
        self.orders = {
            "ORD-001": {
                "id": "ORD-001",
                "customer_id": "CUST-001",
                "status": "paid",
                "currency": "USD",
                "shipping_address": {
                    "line1": "1 Test Way",
                    "city": "Nicosia",
                    "postal_code": "1010",
                    "country": "CY",
                },
                "items": [
                    {
                        "product_id": "SKU-001",
                        "name": "Synthetic Widget",
                        "quantity": 2,
                        "unit_price": 25.0,
                    }
                ],
            },
            "ORD-002": {
                "id": "ORD-002",
                "customer_id": "CUST-001",
                "status": "fulfilled",
                "currency": "USD",
                "shipping_address": {
                    "line1": "1 Test Way",
                    "city": "Nicosia",
                    "postal_code": "1010",
                    "country": "CY",
                },
                "items": [
                    {
                        "product_id": "SKU-002",
                        "name": "Synthetic Cable",
                        "quantity": 1,
                        "unit_price": 10.0,
                    }
                ],
            },
        }
        self.products = {
            "SKU-001": {"id": "SKU-001", "name": "Synthetic Widget"},
            "SKU-002": {"id": "SKU-002", "name": "Synthetic Cable"},
        }
        self.return_requests: dict[str, dict[str, Any]] = {}
        self.transactions: list[dict[str, Any]] = []
        self.notifications: list[dict[str, Any]] = []

    def invoke(
        self,
        service_id: str,
        payload: dict[str, Any],
        *,
        permissions: set[str] | frozenset[str],
    ) -> dict[str, Any]:
        descriptor = self.catalog.get(service_id)
        if descriptor is None:
            raise MockServiceError(f"Unknown service: {service_id}")
        if not set(descriptor.required_permissions).issubset(permissions):
            raise AuthorizationError(f"Missing permission for {service_id}")
        validate(payload, descriptor.input_schema)
        handler = getattr(self, "_" + service_id.replace("-", "_"))
        result = handler(payload)
        validate(result, descriptor.output_schema)
        return deepcopy(result)

    def _order(self, order_id: str) -> dict[str, Any]:
        if order_id not in self.orders:
            raise MockServiceError("Synthetic order does not exist")
        return self.orders[order_id]

    def _get_customer(self, p):
        if p["customer_id"] not in self.customers:
            raise MockServiceError("Synthetic customer does not exist")
        return {"customer": self.customers[p["customer_id"]]}

    def _get_order(self, p):
        return {"order": self._order(p["order_id"])}

    def _get_order_items(self, p):
        return {"items": self._order(p["order_id"])["items"]}

    def _check_return_eligibility(self, p):
        eligible = self._order(p["order_id"])["status"] == "fulfilled"
        return {
            "eligible": eligible,
            "reason": "fulfilled synthetic order"
            if eligible
            else "order is not fulfilled",
        }

    def _calculate_refund(self, p):
        order = self._order(p["order_id"])
        if order["status"] != "fulfilled":
            raise MockServiceError("Order is not return eligible")
        return {
            "refund_amount": sum(
                i["quantity"] * i["unit_price"] for i in order["items"]
            ),
            "currency": order["currency"],
        }

    def _create_return_request(self, p):
        self._calculate_refund(p)
        if any(r["order_id"] == p["order_id"] for r in self.return_requests.values()):
            raise MockServiceError("Active return request exists")
        request = {
            "id": f"RET-{len(self.return_requests) + 1:03d}",
            "order_id": p["order_id"],
            "status": "approved",
        }
        self.return_requests[request["id"]] = request
        return {"return_request": request}

    def _issue_refund(self, p):
        request = self.return_requests.get(p["return_request_id"])
        if not request or request["status"] != "approved":
            raise MockServiceError("Return request is not refundable")
        amount = self._calculate_refund({"order_id": request["order_id"]})
        transaction = {
            "id": f"TXN-{len(self.transactions) + 1:03d}",
            "return_request_id": request["id"],
            **amount,
        }
        request["status"] = "refunded"
        self.transactions.append(transaction)
        return {"transaction": transaction}

    def _cancel_order(self, p):
        order = self._order(p["order_id"])
        if order["status"] not in {"pending", "paid"}:
            raise MockServiceError("Order cannot be cancelled")
        order["status"] = "cancelled"
        return {"order": order}

    def _update_shipping_address(self, p):
        order = self._order(p["order_id"])
        if order["status"] in {"fulfilled", "cancelled"}:
            raise MockServiceError("Shipping address cannot be updated")
        order["shipping_address"] = p["shipping_address"]
        return {"order": order}

    def _send_notification(self, p):
        if p["customer_id"] not in self.customers:
            raise MockServiceError("Synthetic customer does not exist")
        notification = {"id": f"NOT-{len(self.notifications) + 1:03d}", **p}
        self.notifications.append(notification)
        return {"notification": notification}
