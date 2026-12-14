"""Deterministic discovery over explicitly trusted service metadata."""

from collections.abc import Iterable

from .models import ServiceDescriptor
from .service_catalog import TrustedServiceCatalog


class ServiceDiscovery:
    def __init__(self, catalog: TrustedServiceCatalog) -> None:
        self._catalog = catalog

    def discover(
        self, query: str, *, permissions: Iterable[str] = (), limit: int = 10
    ) -> tuple[ServiceDescriptor, ...]:
        """Discover authorized metadata only; this never invokes a service."""
        if limit < 1:
            raise ValueError("limit must be at least 1")
        terms = {term.lower() for term in query.replace("-", " ").split() if term}
        if not terms:
            return ()
        granted = frozenset(permissions)
        scored: list[tuple[int, ServiceDescriptor]] = []
        for service in self._catalog.list_services():
            if not set(service.required_permissions).issubset(granted):
                continue
            fields = (
                service.service_id,
                service.name,
                service.description,
                *service.capabilities,
                *service.tags,
            )
            score = sum(term in " ".join(fields).lower() for term in terms)
            if score:
                scored.append((score, service))
        scored.sort(key=lambda item: (-item[0], item[1].service_id))
        return tuple(service for _, service in scored[:limit])
