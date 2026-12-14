import pytest

from raha.service_catalog import build_ecommerce_catalog

EXPECTED = {
    "GetCustomer",
    "GetOrder",
    "GetOrderItems",
    "CheckReturnEligibility",
    "CalculateRefund",
    "CreateReturnRequest",
    "IssueRefund",
    "CancelOrder",
    "UpdateShippingAddress",
    "SendNotification",
}


def test_catalog_contains_exactly_ten_complete_synthetic_descriptors():
    services = build_ecommerce_catalog().list_services()
    assert {service.name for service in services} == EXPECTED
    assert len(services) == 10
    assert len({service.service_id for service in services}) == 10
    for service in services:
        assert (
            service.input_schema
            and service.output_schema
            and service.required_permissions
        )
        assert (
            service.preconditions
            and service.business_effects
            and service.risk.rationale
        )
        assert service.execution_enabled is False
        assert service.data_classification == "synthetic"


def test_catalog_rejects_duplicate_service_ids():
    catalog = build_ecommerce_catalog()
    with pytest.raises(ValueError, match="Duplicate"):
        catalog.register(catalog.list_services()[0])


def test_catalog_exports_pydantic_json_schema():
    assert "input_schema" in build_ecommerce_catalog().json_schema()["properties"]
