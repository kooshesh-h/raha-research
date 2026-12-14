import pytest

from raha.service_catalog import build_ecommerce_catalog
from raha.service_discovery import ServiceDiscovery


def test_discovery_requires_permissions_and_never_enables_execution():
    discovery = ServiceDiscovery(build_ecommerce_catalog())
    assert discovery.discover("order") == ()
    results = discovery.discover("order", permissions={"order.read"})
    assert {r.name for r in results} >= {"GetOrder", "GetOrderItems"}
    assert all(not r.execution_enabled for r in results)


def test_discovery_is_empty_for_unknown_query_and_rejects_invalid_limit():
    discovery = ServiceDiscovery(build_ecommerce_catalog())
    assert discovery.discover("medical scheduling", permissions={"order.read"}) == ()
    with pytest.raises(ValueError, match="at least"):
        discovery.discover("order", limit=0)
