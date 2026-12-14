# RAHA Research Plan

## Objective

Evaluate whether Dynamic Intent Execution Contracts (DIEC) can separate autonomous reasoning from execution authority in enterprise workflows.

## Phase 1 — Research foundation

Deliver a local, synthetic e-commerce domain; a trusted, schema-validated ten-operation service catalog; permission-filtered deterministic service discovery; independent local mock-service enforcement; unit tests; and an executable discovery notebook. Execution authority is deliberately outside discovery and remains a future-phase concern.

## Planned later phases

1. Workflow synthesis
2. Dynamic Intent Execution Contracts
3. Risk assessment and independent policy validation
4. Human approval and contract-derived UI
5. Governed execution and verification
6. Security experiments, architecture comparison, and statistical analysis

## Phase 8.1 — Comparative Evaluation Preparation

Freeze a local, synthetic held-out comparative-evaluation package before any
final experiment: four architecture-specific routes under identical service,
permission, fixture, and clock conditions; an independent semantic oracle;
category-stratified metrics; and canonical artifact fingerprints. This phase
does not run the final benchmark or any live request. A future Phase 8.2 may
run only the frozen protocol, including predeclared repeated LLM trials and
DIEC/risk-adaptive-approval ablations, under separately authorized conditions.

## Phase 2.1 — LLM provider foundation

Implement an execution-neutral, model-independent structured-output provider interface. The OpenAI Responses API adapter and deterministic mock provider are validated offline with synthetic fixtures. The adapter's network path is fixed to the official endpoint and tested without network access. Live calls are excluded from this phase and require separate explicit approval.

## Phase 2.3 — Intent Understanding Engine

Implement an execution-neutral, provider-backed natural-language interpreter.
Its Pydantic output is an open-vocabulary description of goals, entities,
constraints, missing information, ambiguity, and unsupported aspects. It must
remain independent from service discovery/selection, risk, approval, and
execution. Thirty diverse researcher-authored synthetic e-commerce fixtures
serve as an offline oracle. The evaluation harness reports exact typed matches
per case and is suitable for a future separately approved live experiment; no
live request is part of Phase 2.3.

## Phase 2.4 — Dynamic Service Selection

Integrate typed intent understanding with the trusted synthetic service catalog
through a deterministic, metadata-driven selector. It ranks only catalog entries
whose required permissions are present, based on names, descriptions, schemas,
preconditions, and business effects; it contains no intent-to-service mapping.
It returns typed candidates and rationales, supports one selection per multiple
goals, reports unmatched capabilities, and independently rejects unknown or
unauthorized explicitly requested services. Workflow synthesis, risk, approval,
and execution remain out of scope.

## Phase 2.5 — Autonomous Workflow Synthesis

Construct typed, descriptive DAGs from the Phase 2.3 intent result and trusted
service metadata. Derive nodes, input/output bindings, dependencies and limited
boolean branches from schemas and preconditions rather than intent-to-workflow
templates. Independently validate catalog identity, static permissions,
dependency references, schema compatibility, missing required bindings and
cycles. Twenty researcher-authored synthetic cases are an offline oracle. The
phase is planning-only: it does not make a contract, decide risk or approval,
or invoke local mock services.

## Phase 2.6 — Independent Workflow Validation

Validate a supplied descriptive workflow independently from synthesis against
the trusted catalog, granted static permissions, schemas, graph references,
goal context, and precondition-derived boolean branches. Return typed results
and rejection reasons; reject unknown, unauthorized, incomplete, cyclic,
tampered, or schema-incompatible graphs. Adversarial tests and the notebook
use only synthetic local data. This validates planning artifacts only: it does
not create a contract, assess risk, approve, or execute anything.

## Phase 2.7 — Integrated Experiments

Connect the Phase 2.3 intent interpreter, Phase 2.4 catalog selection, Phase
2.5 workflow synthesis, and Phase 2.6 independent validation in one local,
non-executing pipeline. Evaluate 30 independent researcher-authored synthetic
scenarios spanning clear, ambiguous, multi-goal, unauthorized, adversarial,
and unsupported requests. Report intent exact-match accuracy, service-selection
precision/recall, workflow-validity accuracy, goal coverage, and rejection
accuracy. Deterministic-mock results and real-LLM measurements must remain
separate. Prepare credential-free unsubmitted live manifests and fingerprints;
each future live request requires its own explicit approval.

## Phase 2.8 — Single corrected-schema verification

Prepare one, and only one, unsubmitted replay-equivalent synthetic scenario
from the Phase 2.7 schema failure using the corrected recursive strict schema.
Keep the original model and integrated evaluation criteria frozen. Before any
future separately approved submission, locally verify Draft 2020-12 validity,
closed object schemas, required declared properties, preservation of defaults,
and nullable-field handling; freeze a new outbound fingerprint and approval
manifest. Sanitized diagnostics may retain only safe exception metadata. This
phase does not authorize a request, retry, fallback, pricing check, service
execution, or any non-local access.

## Phase 2.9 — Corrected-schema 30-scenario batch preparation

Prepare a separate, unsubmitted replacement approval package for the original
30 synthetic scenarios. Preserve their model, prompts, source data, and exact
typed intent accuracy criterion; change only the verified recursive strict
schema correction. Record new per-request and batch fingerprints, local schema
compatibility evidence, and sanitized diagnostics configuration. Semantic
intent accuracy is a future metric and is not substituted for strict exact
typed accuracy. This phase authorizes no request, retry, fallback, pricing
check, service execution, or non-local access.

### Manual execution safeguard

Any future manual submission of the frozen Phase 2.9 batch must allocate a
new unique append-only run directory. Before provider construction, it must
verify the batch fingerprint, every stored canonical request fingerprint, and
a freshly supplied explicit approval for that exact batch fingerprint. The
historical batch and all of its request evidence remain immutable. Each new
run retains sanitized diagnostics and disables retries, fallbacks, pricing
checks, and service execution.

## Phase 2 completion and Phase 3 entry criteria

The approved manual Phase 2.9 run is documented in
`docs/PHASE_2_FINAL_REPORT.md`. It establishes an auditable synthetic
measurement, not execution authority or a general-purpose quality claim.
Phase 3 planning may begin with independent policy and human-approval design,
but no execution-capable behavior is authorized. Before any such work is
evaluated, define semantic assessment alongside the strict typed metric,
acceptance thresholds, adversarial and negative controls, and independently
enforced execution boundaries. Every additional live inference remains subject
to specific explicit approval.

## Phase 3.1 — DIEC Architecture and Specification

Define the Dynamic Intent Execution Contract as a local, immutable,
non-authoritative research artifact. Bind a resolved and actor-confirmed intent
to a trusted catalog snapshot, independently validated descriptive workflow,
actor identity and permission snapshot, normalized inputs, preconditions,
expected/prohibited effects, bounded scope, risk-policy decision, required
human approval, expiry, and canonical integrity fingerprint. Define material
changes that invalidate approval, fail-closed independent validation, and
draft-only handling for ambiguity or incomplete goals. Establish adversarial
scenarios and Phase 3.2 acceptance criteria. This phase implements no
execution, credentials, or execution authority; its specification is
`docs/DIEC_SPECIFICATION.md`.

## Phase 3 — Local DIEC prototype and adversarial validation

Implemented a synthetic, non-executing DIEC prototype with frozen typed
models, canonical UTF-8 JSON, SHA-256 fingerprinting, finite expiry,
version-pinned evidence, dynamic issuance from an independently validated
workflow, and an independent fail-closed validator. It binds resolved intent,
actor/permission snapshot, catalog/service metadata, normalized inputs,
workflow evidence, preconditions, effects, bounded scope, and minimal policy
and approval evidence. It contains no credentials, dispatcher, or authority.

## Phase 4 — Risk-Adaptive Policy Engine

Implemented a local, independent deterministic evaluator over immutable DIEC
evidence and the trusted synthetic catalog. It scores each selected service as
the sum of side-effect points (read-only 0, notification 2, state change 3,
financial simulation 5), sensitivity points (public 0, internal 1, restricted
2), and reversibility points (reversible 0, compensatable 1, irreversible 3).
The aggregate score yields `ALLOW` at 0–1, `REQUIRE_APPROVAL` at 2–6, and
`DENY` at 7 or greater. Invalid contracts, unavailable catalog or permission
evidence, descriptor/schema/effect drift, missing permissions, and unresolved
ambiguity yield `DENY` without scoring. Every result carries the exact contract
fingerprint plus the policy version and fingerprint; `ALLOW` is explicitly not
execution authority. The calibration is synthetic research scaffolding, not a
production safety claim. No service invocation, credentials, durable
authority, remote infrastructure, or execution-capable behavior was added.

## Phase 5 — Contract-Centric Human Approval

Implement a local-only simulation that derives review summaries from fresh,
validated DIEC and policy evidence. Bind each simulated decision to the exact
contract fingerprint/version, actor, policy decision/version/fingerprint, and
expiry; reject stale, mismatched, replayed, unauthorized, rejected, and
modification outcomes. Material change must require a fresh validation, policy
evaluation, and simulated decision. Approval is evidence only: it must not
override `DENY` or independently authorize execution. This phase is not a
study of actual human behavior, identity, authorization, or production audit.

## Phase 6 — Governed Mock Execution

Implement a separately deployable, local-only execution gate over the existing
in-memory synthetic e-commerce fixture. The gate must independently reject
invalid or expired/replayed DIECs, incomplete or unresolved intent, workflow
or material-evidence drift, unauthorized actions, changed/invalid inputs,
unavailable permission evidence, policy `DENY`, missing/mismatched approval,
and failed runtime preconditions. It must re-evaluate deterministic policy,
make `DENY` non-overridable, consume the nonce before dispatch, validate
synthetic outputs, and record decisions, latency, partial failures, and actual
in-memory state changes. This phase excludes all real service execution,
network access, credentials, durable audit storage, and production claims.

## Phase 7 — Scientific evaluation protocol and security experiments

Freeze hypotheses, comparator definitions, metrics, acceptance criteria, and
the development/held-out partition before execution. Evaluate Process-Bound,
Highly Autonomous, Fixed Human Approval, and RAHA only against resettable
synthetic mocks. Preserve raw per-trial JSON/CSV and aggregate metrics,
including negative results. Keep Phase 2 structural metrics separate from a
frozen independent semantic-intent adjudication rubric. No policy selection or
tuning may use held-out scenarios.

## Reproducibility

## Phase 11 — Independent risk-driven execution autonomy

Conduct one frozen, local-only synthetic evaluation that holds valid DIEC contracts, permissions, workflow, initial mock state, and deterministic reasoning constant while comparing fully autonomous, fixed-human-approval, and risk-adaptive execution routing. Use the existing deterministic policy thresholds and governed gate. Balance low/medium/high operational risk and simulated approval, rejection, and unavailable-human states; define execution expectations independently before running the policy. Retain raw records, aggregate rates, paired descriptive intervals, figures, positive and negative findings, and explicit limits on interpretation. This phase excludes LLM/API calls, real services, credentials, pricing, and deployment.

All Phase 1 and Phase 2.1 offline data is embedded synthetic metadata. Tests and notebooks run locally with Python 3.12. `requirements.lock.txt` records the fully pinned, SHA-256-hashed dependency graph generated from official PyPI artifacts; installation is verified in a separate local environment. Any future live measurement must be clearly labeled as measured, with model/version and request settings recorded separately from simulated results.

## Phase 8.2 — Final comparative experiments

Completed a local-only deterministic comparison over the frozen 240-case held-out set. The runner verifies the Phase 8.1 scenario, ground-truth, configuration, freeze-manifest, protocol, and implementation fingerprints before execution; it then evaluates all four comparators under fresh, identical synthetic fixtures and executes the two predeclared RAHA ablations. The retained artifacts are raw records, CSV, aggregate metrics, state-hash execution traces, and a reproducibility manifest in `results/phase_8_2/`. A 4,800-record five-seed LLM trial plan is preserved separately and explicitly unsubmitted because no live-inference approval was supplied. Results are descriptive synthetic mock measurements, not real-world performance or statistical-significance claims.

## Phase 9 — Scientific statistical analysis

Audit the retained Phase 8.2 records without changing them. Recompute all binary
metrics from raw outcomes and the frozen independent oracle; check coverage,
denominators, fixtures, comparator conditions, and label-flow leakage; and
report paired effect sizes and descriptive bootstrap intervals. Because the
scenarios are deterministic, synthetic, and structurally correlated within six
generated categories, inferential tests are audit quantities only and cannot
support population-significance claims. Assess the frozen hypotheses, both
ablations, limitations, reproducibility, and whether unsubmitted LLM trials are
needed for stronger claims.

## Phase 10 — Final live LLM scientific evaluation (completed analysis)

Phase 10 retains the Phase 8.1 held-out scenarios, ground truth, and all
Phase 8.2/9 results unchanged. It will make five repeated reasoning requests
for each of the 240 independent synthetic scenarios (1,200 requests), then
replay each exact observed structured output through Process-Bound, Highly
Autonomous, Fixed Human Approval, RAHA, and both RAHA ablations. This replaces
the old 4,800-row architecture-by-request plan: outputs are shared across
architectures when the prompt and reasoning task are identical, eliminating
architecture-specific sampling noise and 75% of outbound requests.

The study scores (1) LLM reasoning accuracy against a hidden frozen typed
oracle before routing, (2) local architecture decision accuracy conditional on
correct reasoning and against an oracle counterfactual, (3) local mock
execution/state-transition accuracy, and (4) their conjunction as end-to-end
accuracy. DIEC is RAHA minus `raha_without_diec`; risk-adaptive approval is
RAHA minus `raha_without_risk_adaptive_approval`, with approval burden reported
separately. Scenario category is the clustering unit: results will include
category-stratified paired effects, cluster-aware bootstrap/wild-sign
sensitivity intervals, and raw paired tables. Six generated, deterministic
clusters cannot justify real-world population-significance claims.

`experiments/prepare_phase_10_live_evaluation.py` creates only credential-free
canonical request files, hidden reasoning ground truth, and an unapproved
approval manifest. `experiments/verify_phase_10_live_evaluation.py` checks all
request and manifest fingerprints locally. A future submission requires fresh,
explicit user approval of the exact approval fingerprint; it must use the
dedicated RAHA credential, the frozen model/settings, no price lookup, no real
services, and no retries. The final approved collection subsequently completed; its saved outcomes are evaluated under the frozen observed-interpretation amendment in the final report.

### Five-request live pilot (prepared; not submitted)

`experiments/prepare_phase_10_live_pilot.py` derives a separate pilot approval
manifest from five unchanged, predefined Phase 10 `r1` requests (normal,
ambiguity, multi-intent, unauthorized, and adversarial). It preserves the
source Phase 10 manifest fingerprint and every selected request's canonical
payload fingerprint. `experiments/run_phase_10_live_pilot.py` requires the
exact pilot fingerprint as a command-line approval token, reserves a request
ID before an outbound attempt, and refuses any duplicate. It uses only the
RAHA-prefixed credential through the pinned official Responses API endpoint,
with `store=false`, 30-second timeout, and no retries. Observations—including
the raw API response, request IDs, token usage, latency, validation, and six
paired local architecture/ablation records—are written only to
`results/phase_10_live_pilot_observed/`, never to final-benchmark results.

### Protocol amendment: observed-interpretation routing

The pilot audit found that the legacy local route replay used oracle scenario fields rather than the saved model interpretation. Those legacy records remain preserved but are inadmissible as outcome-conditioned results. Before any final result is observed, `docs/PHASE_10_PROTOCOL_AMENDMENT.md` freezes a replacement adapter: routing consumes the parsed observed interpretation and trusted selection, plus non-LLM environmental evidence only. Final reporting separately states exact typed and semantic reasoning accuracy. The five pilot request IDs remain excluded from the new final collection, leaving 1,195 requests.

## Public release v1.0.0

The v1.0.0 public release contains only the synthetic datasets, sanitized saved-response package, local mock implementation, offline analyses, and reproducibility artifacts needed to support the documented research record. Raw provider captures, approval-run material, private backup material, and internal release-planning records are excluded. Public attribution and release metadata are recorded in `CITATION.cff`; the repository is licensed under Apache-2.0.
