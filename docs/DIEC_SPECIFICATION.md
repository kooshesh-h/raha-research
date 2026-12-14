# Dynamic Intent Execution Contract (DIEC) Specification

## Status and scope

**Phase:** 3.1 architecture and specification only (2026-12-13). This document defines a proposed contract for future local research. A DIEC is an immutable, bounded statement of what was understood, validated, and approved; it is not a credential, service token, capability grant, request dispatcher, or authority to execute. No component introduced by this phase may invoke a service or convert a contract into execution authority.

The design follows the Phase 2 result: a workflow can be structurally valid while the interpreted goals or required entities are materially different. The measured 30-case run had 29/30 workflow-validity accuracy but only 2/30 strict typed-intent matches. Accordingly, DIEC binds a specific resolved intent rather than treating workflow validity as evidence of user intent.

## Terms and trust boundaries

- **Actor:** authenticated principal on whose behalf a request is considered.
- **Trusted catalog snapshot:** versioned, allow-listed service metadata and schemas; descriptive only.
- **Workflow:** a descriptive, independently validated DAG. It has no authority by itself.
- **Policy decision:** an independent, deterministic risk-policy evaluation.
- **Approval:** a separately recorded human decision over a rendered contract fingerprint, when policy requires it.
- **Contract issuer:** a future local component that assembles an immutable DIEC only after the required validation evidence exists. It is not an executor.

Reasoning, synthesis, policy, approval, validation, and any future executor must be separately deployable trust domains. The reasoning provider must not write approvals, choose policy outcomes, issue contracts, or access execution credentials. An executor, if ever researched, must verify the contract itself and must not trust a planner's assertion that it was checked.

## Contract shape

A DIEC is canonical UTF-8 JSON with a declared schema version. Unknown fields are rejected. Timestamps are RFC 3339 UTC instants; identifiers are opaque, non-secret strings. References contain a stable identifier, version, and SHA-256 fingerprint, not mutable pointers such as `latest`.

| Field group | Required contents |
| --- | --- |
| Identity | `contract_id`, `schema_version`, `issued_at`, `expires_at`, `status`, issuer identity, nonce, and parent/supersedes reference when applicable. |
| Resolved intent | Canonical goals, entities, constraints, explicit assumptions, user-confirmed choices, unresolved ambiguities, unsupported aspects, and interpretation/evidence references. |
| Actor and authority | Actor subject ID, authentication-context reference, authorization/permission snapshot ID, granted permissions, and delegation bounds. No raw credentials or secrets. |
| Trusted inputs | Catalog snapshot and fingerprints; selected service descriptors and schema versions; validated workflow and validation-report fingerprints; normalized input values or protected value references plus value fingerprints. |
| Safety bounds | Preconditions, expected effects, allowed effect scope, prohibited effects, idempotency/replay rule, effect/operation count bound, risk classification, and policy-version reference. |
| Decision evidence | Independent validation outcome, policy decision and rationale code, required approval records, approver identity/role, approval time, and exact approved fingerprint. |
| Integrity | Canonicalization algorithm/version, SHA-256 content fingerprint, and issuer signature or local integrity-attestation reference. |
| Audit metadata | Correlation ID, provenance references, redaction classification, and lifecycle event references. It must not contain secrets, raw tokens, or mutable runtime state. |

### Immutable content

After issuance, every field other than an append-only lifecycle/audit event reference is immutable. In particular, resolved intent, actor, permission snapshot, catalog/service schema, workflow, inputs, preconditions, expected effects, risk decision, approval evidence, validity window, and integrity metadata are content-addressed. A lifecycle event records a transition without changing the content fingerprint. Any changed material requires a new `contract_id`, fresh validation, fresh policy evaluation, and fresh approval when required; it may cite the old contract only as `supersedes`.

### Fingerprinting and integrity

The content fingerprint is `sha256` over the contract's immutable projection serialized as deterministic canonical JSON: UTF-8, lexicographically sorted object keys, no insignificant whitespace, explicit JSON values, and normalized timestamps. The projection excludes the fingerprint field itself and append-only lifecycle records. Arrays whose order is semantic retain their order; set-like arrays are sorted by a documented stable key before issuance. The schema/canonicalization version is part of the projection. Validators must recompute the fingerprint and reject any mismatch, duplicate-key input, unknown field, unsupported algorithm, or non-canonical representation.

A hash detects accidental or observable modification; it does not by itself authenticate an issuer. A future implementation therefore needs a scoped issuer signature/attestation and trusted key-management design before contracts can be relied upon outside local research. Neither a hash nor a signature creates execution authority.

## Lifecycle and versioning

```text
draft -> validation_pending -> validated -> policy_pending
      -> approval_pending -> approved -> expired | revoked | invalidated
                     \\-> rejected
```

`validated` means the contract projection passed independent validation; it is not approval. Policy may route a validated contract to `approval_pending`, `approved`, or `rejected`. A future execution attempt would be a separately audited consumer action and is intentionally absent from this state machine.

`expires_at` is mandatory and must be finite. A contract is unusable after expiry, revocation, invalidation, an actor/session change required by policy, or a failed revalidation. Approval is valid only for the exact content fingerprint and never transfers to a successor. `revoked` is an explicit administrative safety action; `invalidated` records discovered inconsistency or material drift. Both are terminal.

Schema versions use semantic versioning. A major version changes required meaning or canonicalization and cannot be silently interpreted across majors. A minor version may add optional fields only; a patch version clarifies without altering machine meaning. Validators accept only explicitly supported versions and fail closed otherwise. Catalog, workflow, policy, and approval formats are versioned independently and pinned in the contract.

## Required independent validation

An independent validator must be separate from workflow synthesis and contract assembly and must receive the contract projection plus trusted sources. It must at least verify:

1. Schema, canonical form, fingerprint, issuer/attestation policy, state, and validity window.
2. Actor binding, current authorization snapshot, delegation constraints, and that every selected service permission is granted.
3. Catalog snapshot identity, service/schema identity, trusted allow-list membership, workflow validation report, graph completeness, types, dependencies, and precondition bindings.
4. Exact binding of normalized inputs, constraints, assumptions, preconditions, and expected effects to the validated workflow and descriptors.
5. Policy version and risk decision applicability; required approval role, fingerprint, validity, and non-revocation.
6. Non-expiry, nonce/replay status, maximum scope/count, and no material drift since validation.

Failure, inability to retrieve trusted evidence, ambiguity, or unavailable validation evidence yields `rejected`/`invalidated`, never a permissive result.

## Risk policy and human-approval boundaries

Policy is distinct from reasoning and validation. It classifies the pinned effect set using deterministic, reviewable rules. At minimum, policy must consider effect reversibility, external side effects, data sensitivity, financial or account impact, privilege change, actor delegation, scope/count, and uncertainty. Policy must not infer approval from a low risk label.

Human approval is required when the policy says so, when a material assumption exists, when effects are irreversible/high-impact, when ambiguity remains, or when a policy rule cannot be evaluated. The approval view must show actor, goals, selected services, normalized inputs, preconditions, expected and prohibited effects, scope/count bounds, expiry, assumptions, risk rationale, and the exact fingerprint. An approver may approve, deny, or request revision; approval of a summary or a prior fingerprint is invalid.

No contract may bypass policy or approval through a caller-supplied status, model output, service metadata, or cached decision.

### Phase 4 synthetic deterministic profile

The local Phase 4 evaluator is independent of issuance and service handlers.
It verifies the DIEC fingerprint, complete trusted catalog fingerprint,
permission-snapshot availability, descriptor/schema/effect provenance, and
granted permissions before it scores anything. Missing evidence, invalid
contracts, drift, or unresolved ambiguity return structured `DENY` reasons.
For the synthetic catalog only, the service score is side effect (read-only 0,
notification 2, state change 3, financial simulation 5) plus sensitivity
(public 0, internal 1, restricted 2) plus reversibility (reversible 0,
compensatable 1, irreversible 3). Aggregate 0–1 returns `ALLOW`, 2–6 returns
`REQUIRE_APPROVAL`, and 7+ returns `DENY`. The decision binds the contract
content fingerprint and policy version/fingerprint. `ALLOW` remains a
non-authoritative classification, never a permission or execution capability.

## Intent ambiguity and incomplete goals

An unresolved ambiguity, unsupported aspect, missing required entity, or conflicting goal blocks issuance of an approvable DIEC. The issuer may retain a non-authoritative `draft` describing questions and alternative interpretations, but it must not select a default action merely because one workflow validates.

Resolution requires an actor-confirmed choice or a deterministic, documented rule that is explicitly within the actor's stated constraint. Each resolved assumption is rendered and bound into the fingerprint. Multi-goal requests may be split only when goals and effects are independently bounded; otherwise the request remains incomplete. Phase 2's open-vocabulary intent output is input evidence, not a sufficient resolution protocol; Phase 3.2 must add semantic assessment and entity normalization before relying on it.

## Material changes and invalidation

The following changes invalidate prior approval and require a successor contract: actor or delegation identity; permission or authentication context; goal meaning, entity, constraint, assumption, ambiguity resolution, or missing information; catalog/service ID, descriptor, schema, endpoint identity, or workflow graph/binding; any normalized input; precondition; expected or prohibited effect; scope, count, idempotency/replay rule; risk classification or policy version/decision; approval role or expiry; integrity/canonicalization algorithm; or any trusted evidence fingerprint.

Purely presentational changes may be non-material only if they cannot alter the canonical immutable projection and validators prove this under the same schema version. Clock passage that crosses expiry, revocation, loss of a permission, or a changed trusted snapshot invalidates use even when JSON bytes are intact.

## Security invariants

1. No DIEC, planner output, catalog entry, hash, or approval alone grants execution authority.
2. Every authoritative decision is pinned to immutable, independently revalidated evidence and fails closed on mismatch or absence.
3. Contracts have least privilege, finite scope, bounded count, finite expiry, actor binding, and replay/idempotency controls.
4. Only trusted, version-pinned catalog metadata may define a service; untrusted text cannot add services, permissions, effects, or policy rules.
5. Approval is informed, role-bound, fingerprint-bound, revocable, and cannot be copied to a changed contract.
6. Audit evidence is append-only and redacted; contracts and logs contain no secrets or execution credentials.
7. Reasoning output is treated as untrusted descriptive input and cannot directly control policy, approval, or a future executor.

## Acceptance criteria for a Phase 3.2 prototype

A specification-conformant local prototype must demonstrate, with synthetic fixtures only: deterministic canonicalization/fingerprint recomputation; rejection of tampering, unsupported versions, unknown fields, expiry, replay, missing evidence, unauthorized permissions, and stale approval; independent validator/issuer module separation; material-change successor generation; clear human-approval renderings; and auditable lifecycle transitions. It must add semantic intent assessment with blinded adjudication alongside the Phase 2 strict metric, explicit acceptance thresholds, and negative controls. It must not invoke a service, mint credentials, or grant execution authority.

## Adversarial scenarios

Required test scenarios include: planner alters an input after approval; prompt injection adds a goal/service; a valid workflow is paired with a different actor or permission snapshot; service metadata/schema drifts; approval is replayed after expiry or against a changed fingerprint; a contract is canonicalized differently or has duplicate/unknown fields; a validator is bypassed or receives unavailable evidence; a low-risk label is forged; a multi-goal request hides an extra effect; an entity alias changes the target; and a revoked permission is used with a cached contract. Every scenario must reject, invalidate, or remain a non-authoritative draft, with an auditable reason.

## Limitations and Phase 3.2 readiness

This specification does not solve authentication, key management, secure clock sources, durable append-only storage, confidential-value handling, semantic equivalence, policy calibration, or human-factor quality. Phase 2's one synthetic measurement is neither production evidence nor execution authority. Phase 3.2 is ready only for a local, synthetic, non-executing contract model and adversarial-validation research prototype, after acceptance thresholds and the independent semantic adjudication protocol are approved.
