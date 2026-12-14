# Synthetic E-commerce Mock Services

Phase 1 provides local in-memory Python handlers in `raha.mock_services.EcommerceMockServices`.
They operate only on deterministic synthetic fixtures, validate JSON-schema inputs and outputs,
enforce each operation's permission at invocation time, and support `reset()`. Catalog discovery
remains descriptive and never invokes a handler or grants execution authority.
