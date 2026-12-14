# Architecture

```text
Intent / research agent
          |
          v
Trusted service catalog --> deterministic discovery results
          |
          v
Future: workflow -> DIEC -> independent policy -> approval -> governed execution -> audit
```

## Phase 2.1 LLM provider boundary

```text
Synthetic research prompt -> LLMProvider interface -> OpenAI Responses adapter
                                  |                    |
                                  |                    +-> structured JSON Schema, `store=False`
                                  +-> deterministic offline mock

LLM output -> independent Pydantic validation -> research-only result
```

OpenAI replaces the previously considered Ollama option because the research now uses the official hosted SDK and Responses API. The adapter accepts only `RAHA_OPENAI_API_KEY` and `RAHA_OPENAI_MODEL` configuration. It never falls back to `OPENAI_API_KEY` or ambient credentials. It is deliberately isolated from catalog invocation and any future governed execution layer: it can return a validated data object, never execute a service.

Each request applies a timeout, a bounded retry policy for connection/timeout/rate-limit failures, an output-token cap, and `store=False`. The network path is fixed to `https://api.openai.com/v1`: a dedicated HTTP client has TLS verification enabled, ignores proxy/environment configuration, and does not follow redirects. Refusals, incomplete outputs, malformed JSON, and Pydantic validation failures become safe provider errors without exposing request or credential details.

Discovery returns descriptive metadata only. It does not call services and does not confer authorization. The future execution path must require an independently validated contract.

## Phase 2.3 intent-understanding boundary

```text
Natural-language request -> IntentUnderstandingEngine -> LLMProvider -> typed IntentUnderstanding
                                                            |
                                                            +-> offline deterministic mock in tests/demo

IntentUnderstanding (goals, entities, constraints, missing information)
                         -- no service selection / risk / approval / execution --> later phases
```

Intent labels are open text, not a schema enum. `disposition` communicates
clear, ambiguous, unsupported, or multi-intent interpretation without making a
downstream operational decision. The module imports no service catalog or
discovery code.

## Phase 2.4 dynamic service-selection boundary

```text
Typed intent + granted permissions + trusted catalog -> DynamicServiceSelector
                                                     -> ranked typed candidates
                                                     -> missing capability / rejected service reports

Candidate results -- no workflow / risk / approval / invocation --> later phases
```

The selector reads trusted descriptive metadata and never calls a service. It
filters on required permissions before ranking, validates any explicitly named
service IDs against the catalog, and leaves authorization beyond that static
catalog filter to future phases.

## Phase 2.5 workflow-synthesis boundary

```text
IntentUnderstanding + granted permissions + trusted catalog
       -> metadata/schema-derived WorkflowGraph -> independent WorkflowValidator
       -> planning result (never invocation)
```

The provider remains on the intent-understanding side of the boundary. Graph
construction only consumes its typed result and trusted catalog metadata.
Required inputs bind from explicit goal entities or a prior node's compatible
output. Preconditions may add a boolean branch only when the catalog exposes
the corresponding boolean output. Validation is separate from construction and
checks catalog identity, static permissions, bindings, schema types, references,
and dependency cycles. This is not a Dynamic Intent Execution Contract and it
does not assess risk, seek approval, or execute a service.

## Phase 2.6 independent-validation boundary

```text
Untrusted descriptive WorkflowGraph + trusted catalog + static permissions
       -> IndependentWorkflowValidator -> typed valid/rejected result
```

The validator is in a separate module from synthesis and imports no provider or
mock-service handler. It rejects tampering in node identity, dependencies,
input/output bindings, goal entities, completeness, and boolean precondition
branches. It remains a planning safeguard, not execution authorization.

## Phase 3.1 DIEC specification boundary

```text
Untrusted intent + trusted catalog + validated descriptive workflow
     -> immutable DIEC draft -> independent contract validation -> policy
     -> human approval (when required) -> approved, finite contract

No arrow in this phase invokes a service or grants execution authority.
```

The Dynamic Intent Execution Contract binds the resolved intent, actor and
permission snapshot, trusted catalog/service schemas, validated workflow,
normalized inputs, preconditions, expected effects, policy decision, approval,
expiry, and a canonical SHA-256 content fingerprint. The assembler cannot
self-validate; the validator must independently re-check each binding and
fail closed. Any material change creates a successor contract and invalidates
prior approval. Full specification: `docs/DIEC_SPECIFICATION.md`.

## Phase 3 local prototype boundary

```text
Validated workflow + pinned synthetic evidence -> DIECIssuer -> immutable DIEC
                                                          |
                         independent sources -> IndependentDIECValidator -> valid_non_authoritative | reject
```

The issuer and validator are separate modules. Neither imports mock-service
handlers or contains a service-invocation path. The validator accepts no hash
as authorization: it only verifies consistency against supplied trusted local
evidence, expiry, replay state, permissions, and approval binding.

## Phase 5 simulated approval boundary

```text
Fresh DIEC validation + fresh deterministic policy evaluation
     -> ApprovalSummary -> simulated approve / reject / modify evidence
     -> fresh revalidation -> evidence validity only (never execution authority)
```

Approval evidence binds the exact contract fingerprint and schema version,
requesting actor, policy decision/version/fingerprint, and expiration. A
changed contract or policy evidence does not match prior approval. `DENY`,
expired evidence, replay, and unauthorized approvers fail closed. This is a
local simulation, not actual human behavior, identity verification, durable
audit storage, or an execution gate.

## Phase 1 components

- `ServiceDescriptor`: immutable, validated service metadata.
- `TrustedServiceCatalog`: explicit allow-list and schema export.
- `ServiceDiscovery`: deterministic text/tag/capability matching over catalog entries.
