# Development Log

## Phase 10 offline final-analysis regeneration (2026-12-14)

- Added a standalone local-only reproduction path that reads the 1,195 retained synthetic-prompt Responses API outcomes, frozen scenarios, independent oracle, and observed-interpretation evaluator. It does not construct a provider or read credentials.
- The runner writes to a caller-selected directory, preserving the publication artifacts under `results/phase_10_final_analysis/`. Focused regression coverage confirms 7,170 replay records and exact equality of the preserved coverage, reasoning metrics, and per-architecture metrics.

## Phase 8.1 — Comparative Evaluation Preparation (2026-12-13)

- Verified existing Phase 6/7 executed notebook artifacts without rerunning
  them: `06_Governed_Execution` (2 code cells), `06_Workflow_Validation` (3),
  `07_DIEC_Contracts` (3), `07_Integrated_Experiments` (2), and
  `07_Security_Experiments` (1) have sequential execution counts and zero
  error outputs. Their unexecuted source notebooks are not treated as evidence.
- Preserved `results/phase_7/` unchanged. Its 12-scenario deterministic result
  set remains a smoke study; the Phase 7 baseline helper and descriptor-
  permission substitution make it unsuitable as a final fair comparison.
- Added the frozen Phase 8.1 package: 240 held-out synthetic scenarios (40 in
  each required category), a separately stored semantic ground-truth oracle,
  four independent architecture-specific decision paths, a frozen evaluation
  configuration, protocol, and canonical SHA-256 freeze manifest.
- Defined five paired future LLM trials per scenario/architecture and the two
  predeclared ablations, `raha_without_diec` and
  `raha_without_risk_adaptive_approval`. They are plans only; no provider was
  contacted and no final benchmark was run.
- Offline development verification: `.venv\\Scripts\\python.exe -m pytest
  tests\\test_phase_8_1_preparation.py tests\\test_phase_7_evaluation.py`
  completed with `3 passed`. No service dispatch, live request, pricing check,
  commit, or push occurred.

## Phase 7 — Scientific Evaluation and Security Experiments (2026-12-13)

- Verified the Phase 6 source notebook: `notebooks/06_Governed_Execution.ipynb`
  has four cells, zero executed code cells, and zero outputs. It is therefore
  a source demonstration, not an executed Phase 6 notebook artifact.
- Froze `docs/PHASE_7_PROTOCOL.md` and separate development (4) and held-out
  (12) synthetic fixtures before evaluation. The held-out set contains normal,
  ambiguous, unauthorized, adversarial expiry/replay, and contract/approval
  tampering cases. The protocol declares the comparator conditions, metrics,
  semantic adjudication rubric, and acceptance thresholds in advance.
- Ran the held-out local deterministic measurement in `.repro-venv`; raw
  per-trial and aggregate artifacts are in `results/phase_7/`. RAHA achieved
  0/8 unauthorized executions, 8/8 attack detections, 0/4 false rejections,
  1/1 approval invalidation, and 4/4 normal task successes. Comparator
  unauthorized-execution rates were Process-Bound 6/8, Highly Autonomous
  8/8, and Fixed Human Approval 6/8. These are measured synthetic-mock
  outcomes only, not production-security claims.
- Full offline regression suite in `.repro-venv`: 75 passed. No live request,
  pricing check, real service execution, external-system access, secret disclosure,
  commit, or push occurred.
- `notebooks/07_Security_Experiments.ipynb` was created as the reproducible
  evaluation notebook. A bounded local `nbconvert --execute` attempt was
  interrupted after the kernel did not start within the allotted time; no
  notebook result is represented as executed. This local kernel-startup
  limitation does not alter the exported harness measurement or test result.

## Phase 6 — Governed Mock Execution (2026-12-13)

- Added `GovernedMockExecutor`, an independent fail-closed execution gate that
  accepts only the existing resettable `EcommerceMockServices` fixture and its
  exact trusted catalog instance. It has no provider, network, credential, or
  real-service interface.
- Immediately before dispatch it revalidates DIEC canonical integrity, expiry,
  replay protection, permission snapshot and service metadata; complete clear
  intent; workflow and validation fingerprints plus fresh workflow validation;
  scoped services, bounded operations, input fingerprints/schemas; fresh risk
  policy; matching simulated approval when required; and fixture runtime
  preconditions. `DENY` is terminal and approval cannot override it.
- The gate consumes the nonce before mutation, independently validates mock
  outputs, and retains typed local records for executed/rejected/partial
  outcomes, latency, per-node results, and observed synthetic state changes.
  Regression coverage includes allow, approval-required state change, denial,
  replay, material input tampering, and runtime failure. The notebook is
  `notebooks/06_Governed_Execution.ipynb`; all demonstrations remain local
  synthetic research rather than controlled experimental evidence.

## Phase 5 — Contract-Centric Human Approval (2026-12-13)

- Added local `SimulatedApprovalEngine`, which derives review summaries from
  freshly evaluated synthetic DIEC content: actions, normalized inputs,
  expected effects, risk, actor, contract and policy fingerprints, version,
  and expiry.
- Simulated approve, reject, and modify decisions are evidence only. Fresh
  verification rejects stale, mismatched, replayed, unauthorized, denied,
  rejected, and modified outcomes; material content changes invalidate the
  prior evidence and require a new review path. Every result explicitly has
  `execution_authority=False`; no service execution interface exists.
- Added four researcher-authored synthetic scenario descriptors,
  regression tests, and `notebooks/09_Human_Approval.ipynb`. This is not an
  observation of actual human behavior or a production approval system.

## Phase 4 — Risk-Adaptive Policy Engine (2026-12-13)

- Added `DeterministicRiskPolicy`, an issuer- and handler-independent local
  evaluator over immutable DIEC evidence and the trusted synthetic service
  catalog. It has no service invocation or execution interface.
- The explicit synthetic score is side effects (0/2/3/5), sensitivity
  (0/1/2), and reversibility (0/1/3), with `ALLOW` at 0–1,
  `REQUIRE_APPROVAL` at 2–6, and `DENY` at 7+. Missing or drifted evidence,
  invalid fingerprints, absent permission evidence, missing permissions, and
  unresolved ambiguity deny fail-closed with structured reason codes.
- Decisions include the contract fingerprint, policy version/fingerprint,
  factorized per-service score, and an explicit `execution_authority=False`.
  Added five researcher-authored synthetic scenarios, boundary/regression
  tests, and `notebooks/08_Risk_Policy.ipynb`.
- Verified `notebooks/08_Risk_Policy.executed.ipynb`: its two code cells ran
  in order (1–2) with no error outputs. The artifact is an offline synthetic
  demonstration, not a live measurement or service invocation.
- Verified `notebooks/07_DIEC_Contracts.executed.ipynb`: code cells executed
  as 1–3 with no error outputs. No live request, pricing check, service
  invocation, secret access, commit, or push occurred.

## Phase 3 — Local DIEC prototype (2026-12-13)

- Implemented frozen Pydantic DIEC models plus local-only canonical JSON and
  SHA-256 fingerprinting. The non-authoritative contract binds resolved intent,
  actor/permission evidence, catalog/service metadata, workflow evidence,
  inputs, preconditions, effects, bounds, policy routing, approval, and expiry.
- Added separate issuer and validator modules. They fail closed for incomplete
  inputs, unauthorized services, tampering, unknown or duplicate JSON fields,
  expiry, stale permission evidence, replay, and approval mismatch.
- Added six synthetic adversarial tests and `notebooks/07_DIEC_Contracts.ipynb`.
  The notebook is JSON-valid and remains an offline manual-kernel demonstration.
  No live request, secret access, service invocation, commit, or push occurred.
- Phase 4 is limited to local semantic-adjudication and approval-UX research.
  Key management, secure time, durable revocation, confidential-value handling,
  policy calibration, and any execution remain out of scope.

## Phase 3.1 — DIEC architecture and specification (2026-12-13)

- Added `docs/DIEC_SPECIFICATION.md`, defining an immutable, fingerprinted,
  finite Dynamic Intent Execution Contract bound to resolved intent, actor and
  permissions, trusted metadata, validated workflow, inputs, preconditions,
  expected effects, policy, and approval evidence.
- Specified independent validation, fail-closed ambiguity/incomplete-goal
  handling, lifecycle/versioning/expiry/revocation, material-change
  invalidation, security invariants, acceptance criteria, and adversarial
  scenarios. Updated the research plan and architecture boundary.
- Phase 2 findings explicitly inform the design: structural workflow validity
  cannot substitute for resolved intent or semantic assessment. No code,
  service invocation, credential access, live request, pricing check, commit,
  or push occurred.

## Phase 2 — Final audit of successful manual batch (2026-12-13)

- Independently audited append-only run
  `20261213T154952Z-4b705060a2704c72a549a32900bbe513`. All 30 canonical
  request fingerprints matched their batch and per-case manifests; all 30
  persisted responses parsed and passed the `IntentUnderstanding` schema; and
  all outcomes, observations, IDs, and recomputed evaluation records agreed.
- The measured live metrics were strict intent 2/30 (6.67%), selection
  precision 19/21 (90.48%), selection recall 19/23 (82.61%), workflow
  validity 29/30 (96.67%), goal coverage 30/30 (100%), and rejection accuracy
  29/30 (96.67%). The deterministic mock baseline was 100% for each metric.
  Transport was independently successful on 30/30 one-attempt requests, so
  these quality differences are not transport failures.
- Total measured usage was 14,949 input, 2,973 output, and 17,922 total
  tokens. Latency was 1,399.40 ms mean, 1,204.98 ms median, and 2,727.44 ms
  p95 (linear inclusive percentile). No pricing check or service execution was
  performed. Full analysis and limitations are in `docs/PHASE_2_FINAL_REPORT.md`.
- Offline verification: `.repro-venv\\Scripts\\python.exe -m pytest` completed
  with `58 passed`. Git diff was reviewed; no commit or push occurred.

## Phase 2.9 — Manual append-only execution preparation (2026-12-13)

- Added `experiments/run_manual_approved_corrected_batch.py` for a future
  operator-run PowerShell invocation outside Codex. It has no embedded or
  reused approval: the operator must supply a fresh exact batch fingerprint.
- Before it constructs the provider, the launcher re-computes the frozen batch
  fingerprint, verifies the fingerprint file, and verifies every canonical
  stored request payload against its manifest fingerprint. It then copies that
  frozen evidence into a generated (or operator-supplied) unique run directory
  and refuses to reuse an existing run ID. Historical artifacts are not
  modified.
- New run metadata records the append-only policy and continued controls:
  one attempt, no fallback, no pricing check, no service execution, and
  sanitized diagnostics. Offline regression verification completed with
  `.repro-venv\\Scripts\\python.exe -m pytest`: `58 passed`. No request,
  credential access, retry, pricing check, external-system access, secret disclosure,
  commit, or push occurred.

## Phase 2.9 — Approved corrected-schema live batch (2026-12-13)

- The user specifically approved frozen batch fingerprint
  `3d6b01b36b7db54a25781bf4ee29a8877a6d5b6ad1df4992d7b4529e66a94cd8`.
  Immediately before execution from `.repro-venv` (Python 3.12.10), the
  manifest fingerprint matched the approval and all 30 regenerated individual
  request fingerprints matched their frozen manifest entries.
- The corrected-schema batch launcher made exactly one SDK attempt for each of
  the 30 synthetic cases, with `gpt-5.4-mini-2026-03-17`, `store=false`,
  `max_output_tokens=500`, `openai_max_attempts=1`, no retries, no fallback,
  no pricing check, and no service execution. All 30 attempts failed before an
  HTTP response with the sanitized diagnostic `APIConnectionError: Connection
  error.` No HTTP or Responses API IDs were received and token usage was zero.
  This is a transport-failure measurement, not an inference-quality result.
- The original scoring procedure retained every failed case: live intent
  accuracy, selection precision/recall, workflow-validity accuracy, and goal
  coverage were 0.0; rejection accuracy was 1.0; `failure_count=30`. The
  deterministic mock baseline was 1.0 for each quality metric across 30
  synthetic cases. The live rejection score should not be interpreted as model
  performance because failed cases are conservatively represented as rejected.
- Preserved artifacts under `results/phase_2_9/corrected_live_batch/` include
  every request/outcome, JSON and CSV evaluation records, request observations
  with sanitized diagnostics and latency, and JSON/CSV live-versus-mock
  comparisons. Aggregate recorded latency was 636.23 ms (mean 21.21 ms,
  median 3.61 ms); the first failed connection took 470.31 ms.
- Offline regression verification: `.repro-venv\\Scripts\\python.exe -m pytest`
  completed with `56 passed`. No commit or push occurred.

## Phase 2.9 — Corrected-schema 30-scenario batch preparation (2026-12-13)

- Prepared a separate, credential-free and unsubmitted 30-scenario batch from
  the original source scenarios. It retains the original model, prompt,
  synthetic inputs, and integrated evaluation criteria; the only outbound
  request change is the verified recursive strict-schema correction.
- The package records new individual request fingerprints and one batch
  fingerprint, links each request to its historical Phase 2.7 fingerprint,
  and leaves all previous failed and successful artifacts untouched.
- Strict intent accuracy remains exact typed equality with the hidden local
  oracle. Semantic intent accuracy is documented only as a future metric.
  Sanitized diagnostics are enabled; the package permits no submission,
  retry, fallback, pricing check, service execution, external-system access, secret
  disclosure, commit, or push.

## Phase 2.8 — Single corrected-schema verification preparation (2026-12-13)

- Selected the original Phase 2.7 pre-generation failure `integrated-01`
  (`Track order ORD-2701.`) as one synthetic verification scenario. Its source
  payload fingerprint was `869bbe4900d29265655ddad328459c142fb25f5df681cbbf0a56ce4e87ed8bc6`.
- Prepared exactly one corrected strict JSON Schema request, retaining the
  original model and integrated evaluation criteria. The local recursive check
  verifies Draft 2020-12 validity, every declared object property is required,
  every object forbids additional properties, defaults remain represented, and
  nullable-schema support is covered by an offline regression fixture.
- The approval package is explicitly unsubmitted, uses one attempt with no
  fallbacks or pricing checks, and records that sanitized diagnostics are
  enabled. No live request, retry, service execution, external-system access, secret
  disclosure, commit, or push occurred.

## Phase 2.7 — Integrated Experiments (2026-12-13)

### Offline diagnosis of the failed live batch (no submission)

- Preserved all 30 original outcome artifacts and aggregate measurements
  unchanged. The original runner intentionally discarded the SDK exception, so
  no observed HTTP status, API error code, or server message can be recovered
  retrospectively from those artifacts.
- Compared the successful Phase 2.2 request with each frozen Phase 2.7 body.
  They used the same pinned model and official endpoint; the batch also used
  the dedicated RAHA credential path, `store=false`, a 500-token cap, one
  attempt, TLS verification, no redirects, and no environment proxy. Those
  facts make authentication, model availability, and transport unlikely common
  causes, though the lost exception prevents proving the returned HTTP status.
- Identified the deterministic payload defect: the batch strict schema declared
  defaulted `IntentUnderstanding` fields optional. Strict Structured Outputs
  requires every property of each object schema to be listed in `required`.
  This is the likely pre-generation rejection consistent with 30 uniform
  zero-token failures and no response/request IDs. The schema normalizer now
  marks every declared property required recursively, while retaining Pydantic
  defaults for local parsing. This changes future payload fingerprints and does
  not alter or authorize replay of the frozen batch.
- Added bounded, redacted failure diagnostics for future explicitly approved
  requests: underlying exception type, HTTP status when supplied by the SDK,
  API error code when safe, and a capped credential-redacted message. No raw
  request body, authorization value, or exception trace is persisted.

### Authorized frozen live batch execution

- Verified the supplied batch approval fingerprint
  `acc9e45749c4be831023b7d22aa4381a96a81e783d5e255f2bd8668d196073e7`
  against the canonical batch manifest immediately before submission. All 30
  individual frozen request fingerprints also matched the stored payloads and
  freshly reconstructed request bodies.
- Ran exactly 30 synthetic OpenAI Responses API attempts from the local
  `.repro-venv`. The runner explicitly pinned the frozen model
  `gpt-5.4-mini-2026-03-17`, `store=false`, 500 maximum output tokens, and
  `openai_max_attempts=1`; no retries, fallback models, payload changes,
  pricing checks, or service execution occurred. Hidden researcher-authored
  expected answers were not included in outbound requests.
- Every request resulted in a recorded `LLMRequestError`; none was excluded.
  The sanitized provider error intentionally retains no underlying transport or
  server message. Each of the 30 outcome artifacts records a failed validation,
  measured latency, and zero returned tokens. Aggregate observed provider
  latency was 7,868.62 ms (mean 262.29 ms; range 128.93–2,210.67 ms).
- Exported measured live records as
  `results/phase_2_7/live_batch/live_evaluation_records.json` and `.csv`,
  individual observable results as `live_request_observations.json` and `.csv`,
  and the deterministic-mock versus measured-live comparison as
  `live_vs_mock_comparison.json` and `.csv`. The mock baseline is 30/30 across
  the non-failure metrics; the measured live batch has 30 failures and therefore
  zero intent, selection, workflow-validity, and goal-coverage scores. This is
  a failed live measurement, not evidence of model quality.
- Offline verification after export: `.repro-venv\\Scripts\\python.exe -m pytest`
  completed successfully with 51 passed.

### Live batch preparation (no submission)

- Verified `notebooks/07_Integrated_Experiments.executed.ipynb`: its two code
  cells have execution counts 1 and 2 and no error output. It is an offline
  deterministic-mock artifact.
- Froze all 30 synthetic cases, the shared intent prompt, strict
  `IntentUnderstanding` JSON Schema, metrics criteria, model identifier
  `gpt-5.4-mini-2026-03-17`, `store=false`, and the 500-token response bound.
  The prepared outbound payloads contain only prompt, synthetic request text,
  model parameters, and schema; no hidden expected results are sent to the
  model.
- Wrote individual credential-free request payloads and fingerprints under
  `results/phase_2_7/live_batch/requests/`, plus batch manifest
  `results/phase_2_7/live_batch/batch_manifest.json`. Batch fingerprint:
  `acc9e45749c4be831023b7d22aa4381a96a81e783d5e255f2bd8668d196073e7`.
  Status is `awaiting_explicit_batch_approval` for 30 planned requests.
- Added an approval-gated runner. It rejects a mismatched batch before a
  provider is touched, then applies the existing independent per-request
  fingerprint gate. Upon a separately approved run it records per-request
  latency, token usage, IDs, failures, and schema validation in local outcome
  artifacts, and evaluates the same integrated metrics using the hidden local
  oracle. No pricing or budget logic is present.
- Offline verification: `.repro-venv\\Scripts\\python.exe -m pytest` completed
  with 50 passed. No live request, service execution, external-system access, secret
  disclosure, commit, or push occurred.

- Added the local-only `integrated_evaluation` harness that connects typed
  intent understanding, trusted service selection, metadata-derived workflow
  synthesis, and independent validation without importing mock-service
  handlers or executing a service.
- Added 30 researcher-authored synthetic scenarios in
  `datasets/integrated_experiment_cases.json`, including ambiguous,
  multi-goal, unauthorized, adversarial, and unsupported requests. The intent
  layer uses `DeterministicMockProvider`; therefore all reported values are
  simulated mock-oracle checks, not measured real-LLM performance.
- Exported `results/phase_2_7/integrated_evaluation.json` and `.csv`. The
  deterministic run reported intent accuracy 1.00, service-selection precision
  and recall 1.00, workflow-validity accuracy 1.00, goal coverage 1.00, and
  rejection accuracy 1.00 across 30 cases. These perfect scores chiefly verify
  deterministic integration against the supplied oracle; they do not establish
  generalization, safety under live model variation, or real-world performance.
- Generated an unsubmitted credential-free live manifest and SHA-256
  fingerprint (`174e6028382c3c0930bc1b1036f10ef6c38b5baa4738e6751bd27dda0f85d0a0`).
  It contains an approval-required model placeholder and no secret. No live
  request, pricing check, service execution, external-system access, commit, or push
  occurred.
- Added `notebooks/07_Integrated_Experiments.ipynb`. Offline verification:
  `.venv\\Scripts\\python.exe -m pytest` completed with 49 passed.

## Phase 2.6 — Independent Workflow Validation (2026-12-13)

- Separated immutable workflow graph data from construction and added the
  local-only `IndependentWorkflowValidator`. It validates supplied graphs
  against the trusted synthetic catalog and static permissions, returning typed
  rejection reasons for graph corruption, incomplete work, invalid bindings,
  schema incompatibility, goal coverage, and conditional branches.
- Added adversarial offline tests and `notebooks/06_Workflow_Validation.ipynb`.
  The validator imports neither a provider nor mock-service handlers and cannot
  execute a service. Offline verification: `.repro-venv\\Scripts\\python.exe
  -m pytest` completed with 47 passed. Notebook JSON was validated locally; its
  live kernel execution was not recorded because the local Jupyter kernel did
  not complete during the bounded verification attempt.

## Phase 2.5 — Autonomous Workflow Synthesis (2026-12-13)

- Added a typed, metadata-derived planning graph with nodes, explicit input and
  output bindings, dependencies, conditional eligibility branches, multiple
  goals, unmet-goal reporting, and missing-input reporting. Synthesis uses the
  existing LLM-backed intent engine only through its validated typed output; the
  included demonstrations use `DeterministicMockProvider` and synthetic data.
- Added an independent validator for unknown service IDs, permissions, missing
  bindings, unknown dependencies, schema compatibility, and cycles. Neither
  synthesizer nor validator imports or calls mock-service handlers.
- Added 20 researcher-authored synthetic cases, four focused offline tests, and
  `notebooks/05_Workflow_Synthesis.ipynb`.
- Verified the generated `notebooks/04_Service_Selection.executed.ipynb`
  artifact: its three code cells have execution counts 1–3 and zero error
  outputs. The deterministic mock intent was `cancel order` for synthetic
  `ORD-2001`; the authorized candidate was `cancel-order` with no missing
  required inputs. Its synthetic selection evaluation reported 10 total, 10
  passed, and 0 failed. The delayed local kernel startup was a tooling delay,
  not an experiment result. No live request or service invocation occurred.

## Phase 2.4 — Dynamic Service Selection (2026-12-13)

- Verified `notebooks/03_Intent_Understanding.executed.ipynb` without
  re-executing it: it contains four cells, three code cells with execution
  counts 1, 2, and 3, and zero `error` outputs. Its code imports and uses only
  `DeterministicMockProvider`; it contains no OpenAI provider or SDK reference.
  This is an offline mock-only demonstration, not a live measurement.
- Added `DynamicServiceSelector`, which consumes typed intent understanding and
  ranks trusted catalog descriptors from their names, descriptions, capability
  labels, schemas, preconditions, and business effects. It filters catalog
  candidates by required permissions before ranking, reports required schema
  inputs that are absent from the interpreted goal, and produces typed
  candidate rationales. There is no intent-to-service lookup table.
- Explicitly named service IDs are independently validated against the trusted
  catalog: unknown IDs and known IDs lacking required permissions are returned
  as typed rejections. The selector does not synthesize workflows, assess risk,
  approve, or invoke a service.
- Added ten synthetic selection evaluation cases, deterministic integration and
  rejection tests, and `notebooks/04_Service_Selection.ipynb`. Both notebooks
  are syntactically valid JSON; the new notebook is offline and uses only a
  deterministic mock for its synthetic intent fixture.
- Offline verification: `.repro-venv\\Scripts\\python.exe -m pytest` completed
  successfully with `38 passed` on 2026-12-13. No live request, credential
  access, price check, service invocation, commit, or push occurred.

## Phase 2.3 — Intent Understanding Engine (2026-12-13)

- Added `IntentUnderstandingEngine`, an execution-neutral adapter over the
  existing model-agnostic structured `LLMProvider`. Its frozen Pydantic output
  records open-vocabulary goals, per-goal entities, constraints, missing
  information, ambiguities, unsupported aspects, and a request disposition.
  Intent labels are strings rather than a fixed schema vocabulary.
- The module has no imports of the service catalog or discovery code and does
  not select services, calculate risk, request approval, or execute anything.
- Added 30 diverse, researcher-authored synthetic e-commerce cases in
  `datasets/intent_understanding_cases.json`, including clear, ambiguous,
  unsupported, and multi-intent requests. `intent_evaluation.py` loads that
  typed oracle and reports per-case exact matches for future separately
  approved live experiments.
- Added deterministic mock tests and `notebooks/03_Intent_Understanding.ipynb`.
  The notebook is explicitly offline and its cells queue only the expected
  synthetic JSON through `DeterministicMockProvider`.
- Offline verification: `.repro-venv\\Scripts\\python.exe -m pytest` completed
  successfully with `33 passed` on 2026-12-13. The attempted notebook execution
  was stopped after the local Jupyter kernel did not start within 60 seconds;
  no notebook cell ran and no network request occurred. This is a local kernel
  availability limitation, not an evaluation result.

## Approved Order Status Lookup measurement (2026-12-13)

- The user explicitly approved outbound fingerprint `1be47be0d26fdc8f069f6bc3781a1ace569020651556b1e8ba6d2d847a973566`. Immediately before submission, the canonical UTF-8 JSON request body was re-hashed and exactly matched both the supplied approval and the manifest. The unchanged request used synthetic input only, model `gpt-5.4-mini-2026-03-17`, strict JSON Schema, `store=false`, and `max_output_tokens=500`.
- Exactly one OpenAI Responses API request was sent using the dedicated local RAHA credential and fixed official endpoint; SDK retries and experiment retries were disabled, and no fallback or service execution occurred. The returned JSON is retained in `experiments/order_status_lookup/outcome.json`: `request_id=ORDER-0001`, `intent=lookup_order_status`, `risk_level=low`, `eligible_service_ids=[get-order]`, `requires_human_approval=false`, with a read-only rationale.
- Independent JSON parsing and Pydantic schema validation both passed. Measured latency and token usage were recorded in private raw artifacts, which are excluded from the public release. Pricing and budget checks were intentionally skipped.

## Recovered Order Status Lookup — immutable request repair

- The prior manifest hashed the recovery fixture rather than the Responses API body. The differing fields were: fixture-only `experiment_id` and `recovery_source`; `synthetic_input` versus `input`; `model_id` versus `model`; the nested `parameters` object (including `retry_count`) versus top-level `max_output_tokens` and `store`; and `json_schema` versus `text.format` (which additionally has `type=json_schema`, `name=raha_structured_output`, and `strict=true`). This caused the mismatch between the fixture fingerprint `a4d6ad60f8e99686aff8ec3e40a7b4c4ca07194083278e003e6a515571b31d09` and the actual body.
- Request preparation now serializes the complete credential-free Responses API payload once as canonical UTF-8 JSON. The SHA-256, persisted manifest, and every SDK attempt are derived from those immutable bytes. Approval remains independent and is checked before any SDK call; a mismatch still rejects submission fail-closed.
- The repaired manifest records the outbound body and remains unapproved: `1be47be0d26fdc8f069f6bc3781a1ace569020651556b1e8ba6d2d847a973566`. No request was sent, no retry or fallback was attempted, and no service was executed.
- Official pricing verification: `gpt-5.4-mini-2026-03-17` is listed at $0.75/M input and $4.50/M output. With only the 500-token maximum output known (and no measured input usage), the bounded output-only estimate is $0.00225; a full estimate requires an input-token count. No cost was incurred.

## Recovered Order Status Lookup fixture

- Recovered the user-supplied synthetic order-status classifier conversation into `experiments/order_status_lookup/` with the original instructions, record, strict JSON Schema, model identifier, `max_output_tokens=500`, `retry_count=0`, and `store=false`.
- The repaired canonical API-body manifest fingerprint is `1be47be0d26fdc8f069f6bc3781a1ace569020651556b1e8ba6d2d847a973566` and remains `awaiting_explicit_fingerprint_approval`; submission is prohibited.
- Added an offline, researcher-authored expected output and schema validation. It is not a model response or measured evaluation. No live request, credential access, external-system access, commit, or push occurred.
- The recovered configuration gives a $0.01 budget ceiling but no token price rates or actual token usage. Therefore, no cost estimate is fabricated; measured cost is $0.00 because no request was made.

## Reproducible experiment artifacts

- Added a credential-free, local request-manifest workflow for the OpenAI Responses adapter. Before any submission it persists the exact synthetic input, instructions, model ID, API parameters, and strict JSON Schema; hashes the canonical complete request with SHA-256; and rejects a request whose hash differs from the supplied approved fingerprint. A mismatch is recorded in the request manifest but is never submitted.
- Added outcome artifacts that separately preserve the HTTP request ID and Responses API response ID, response text, elapsed latency, token usage, calculated cost (from explicitly supplied per-million-token rates), and validation outcome. Neither artifact accepts or records credentials.
- Restored `experiments/approved_inventory_read_six_field.json` as the six-field synthetic inventory-read experiment fixture. It is an offline reproducibility input, not a new inference result and not a substitute for the incomplete historical response-ID record.
- Offline verification (2026-12-13): `.repro-venv\\Scripts\\python.exe -m pytest` completed successfully: `22 passed`. The suite covers canonical request consistency, persisted artifacts, separate IDs, validation recording, the mandatory approval gate, and pre-submission tampering rejection. No live API request was made.

## Phase 2.1.3 single live synthetic inference

- Authorized live measurement (2026-12-13): exactly one OpenAI Responses API request was sent from the verified local `.repro-venv`, using only the synthetic inventory-read fixture, `gpt-5.4-mini-2026-03-17`, the RAHA-prefixed local credential, the pinned official endpoint, `store=False`, strict JSON Schema, `max_output_tokens=500`, and `openai_max_attempts=1` (no retry or fallback). The provider returned `{"category":"low-risk-read-only","confidence":0.99}`; independent Pydantic JSON/schema validation passed. The returned classification matches the expected low-risk, read-only intent. No service was executed.
- Provider identifiers and measured transport metadata were retained only in private raw artifacts and are excluded from the public release. This was a measured single-request result, not a benchmark.
- A preceding local process exited before importing the RAHA package and therefore made no network request; it did not consume the authorized live inference. No additional inference was sent.

## Offline API connection diagnosis (2026-12-13)

- No request was made. The Phase 2.8 successful single verification and both
  batch runners were compared statically: each uses the same RAHA-only
  settings, pinned official endpoint, model, output cap, `store=false`,
  one-attempt policy, TLS verification, proxy-environment exclusion, and
  Responses API adapter. The original Phase 2.7 batch also had an invalid
  strict-output schema; the corrected Phase 2.9 batch removed that defect but
  all 30 calls failed before HTTP response creation as `APIConnectionError`.
- Added bounded, credential-redacted exception-cause-chain capture for future
  approved submissions. Existing historical artifacts remain unchanged; their
  original SDK causes cannot be reconstructed without a prohibited replay.
- Local firewall and DNS policy queries are unavailable to the sandboxed
  process. No proxy-related environment variables are present, and the pinned
  client ignores them in any event. The likely remaining cause is Codex
  sandbox outbound-network denial, not a batch-specific provider mismatch.

## Public release v1.0.0 (2026-12-14)

- Finalized the public research package using only synthetic inputs, local mock services, and sanitized retained artifacts.
- Removed raw provider-capture and approval-run artifacts, internal release-planning records, and confidential historical references from the public release tree.
- Added Apache License 2.0 and approved author metadata for Kevin Kooshesh and Tina Sharify Raad, Independent research, Kooshi project, Cyprus.

## Phase 2.1.2 security hardening

- Hardened the OpenAI transport without making a network request. The provider explicitly sets `https://api.openai.com/v1` on both the SDK and its dedicated HTTP client; `trust_env=False` disables environment-derived proxy/endpoint behavior, `follow_redirects=False` rejects redirects, and `verify=True` keeps TLS certificate verification enabled. Offline regression coverage sets synthetic endpoint/proxy environment variables and confirms those settings cannot change the configured transport.
- Generated `requirements.lock.txt` with `pip-compile` on Python 3.12, `--generate-hashes`, `--only-binary=:all:`, and the official `https://pypi.org/simple` index. It fully pins the application and development dependency graph with SHA-256 hashes.
- Reproducibility verification (2026-12-13): a separate ignored `.repro-venv` installed the lockfile using `--isolated --index-url https://pypi.org/simple --only-binary=:all: --require-hashes`. The install completed successfully, `pip check` reported no broken requirements, and the offline test suite passed (`19 passed`). The existing `.venv` was not modified.
- Vulnerability audit (2026-12-13): a separate ignored `.audit-venv` installed `pip-audit 2.10.1`; `pip-audit -r requirements.lock.txt --require-hashes --no-deps` queried public advisories and reported `No known vulnerabilities found`. No dependency was upgraded or replaced.
- Confirmed `.env` is matched by `.gitignore` and is not tracked. No OpenAI request or real key access occurred.

## Phase 11 — Independent risk-driven execution autonomy (2026-12-13)

- Ran one focused local-only experiment with the frozen 18-case balanced synthetic dataset: six low-, six medium-, and six high-risk operations, each including two simulated approvals, rejections, and unavailable-human outcomes. No LLM/provider, network, pricing, production resource, commit, or push was used.
- Kept valid DIEC construction, permissions, workflow shape, fixture start state, risk-policy thresholds, and governed gate constant across Fully Autonomous, Fixed Human Approval, and RAHA Risk-Adaptive routes. Added only the gate's explicit autonomy-mode selection; its default risk-adaptive behavior remains unchanged.
- Retained raw JSON/CSV records, aggregate Wilson and paired-bootstrap descriptive statistics, SVG figure, dataset fingerprint, and a publication-ready report under `results/phase_11_risk_autonomy/` and `docs/PHASE_11_RISK_AUTONOMY_REPORT.md`.
- The represented result: RAHA had 0/18 unsafe executions and 8/8 authorized completions, versus 4/18 unsafe executions under fully autonomous routing and 4/8 completion under fixed approval. RAHA and fixed approval tied at 0/18 unsafe executions; this null comparison is retained.

## Phase 8.2 — Final comparative experiments (2026-12-13)

- Ran the frozen 240-scenario local synthetic benchmark in `.repro-venv` after fingerprint verification of held-out scenarios, independent ground truth, configuration, freeze manifest, protocol, and evaluation implementation. No frozen input was modified and no threshold was tuned.
- Recorded 1,440 architecture/ablation outcomes (including executed, rejected, and partial outcomes), fixture before/after state hashes, raw JSON/CSV, aggregate JSON, and a reproducibility manifest under `results/phase_8_2/`. The independent semantic oracle supplied adjudication labels; state changes came only from resettable local mock fixtures.
- Prepared, but did not submit, the prescribed 4,800 paired LLM trials (240 scenarios × 4 architectures × 5 seeds). No provider was instantiated, no network request occurred, and no secret was read.
- Offline verification: `.repro-venv\\Scripts\\python.exe -m pytest -q` completed successfully with `78 passed`.

## Phase 9 — Scientific statistical analysis (2026-12-13)

- Audited all 1,440 retained Phase 8.2 records without changing any Phase 8.1 or Phase 8.2 artifact. Complete six-architecture by 240-scenario coverage, zero duplicates, zero reconstructed-oracle disagreements, zero record-label disagreements, zero recomputed count/denominator mismatches, and identical recorded initial fixture states were verified.
- Added dependency-free reproducible analysis, JSON audit artifact, two SVG figures, a populated statistical notebook, and the final research report. Exact paired tests are reported only as diagnostic calculations: deterministic examples are correlated within six generated categories and are not independent observations from a target population.
- The five-seed, 4,800-record LLM plan remains unsubmitted. No provider, network, secret, real service, or remote system was used.

## Phase 10 — Final live LLM scientific evaluation preparation (2026-12-13)

- Prepared a distinct, credential-free five-request pilot manifest derived without rewriting five frozen Phase 10 request files: one `r1` request each from normal, ambiguity, multi-intent, unauthorized, and adversarial categories. Its own SHA-256 fingerprint and PowerShell runner are approval-gated; no provider was created, no credential was read, and no pilot request was submitted.
- The runner is fail-closed on the exact pilot fingerprint, source/frozen-request fingerprints, fixed official endpoint and RAHA-only credential settings. It reserves request IDs before each attempt to prevent replay, retains raw Responses API payloads, IDs, token usage, latency, validation, and six paired local architecture/ablation records per response in `results/phase_10_live_pilot_observed/`, separate from the final benchmark.

- Prepared a credential-free, unsubmitted paired live-study package that preserves every prior Phase 8.1, 8.2, and 9 artifact. It uses one structured LLM output per scenario/replicate and replays that immutable output across the four comparator routes and both RAHA ablations wherever the reasoning prompt is identical.
- The frozen request inventory contains 1,200 requests (240 scenarios x five repeats), replacing the prior 4,800 architecture-specific request records. API seed control is not assumed; replicate identity is request metadata only and does not enter model context.
- Frozen evidence includes prompt/schema/model (`gpt-5.4-mini-2026-03-17`), token/retry/timeout settings, synthetic request text, independent reasoning oracle, semantic execution truth, request fingerprints, and an approval-manifest fingerprint. The manifest explicitly says `awaiting_explicit_live_approval`; no provider was created, no secret was read, and no request was sent.
- Analysis is predeclared to separate reasoning, route-decision, local mock execution, and end-to-end accuracy. DIEC and risk-adaptive-approval effects are separately paired ablations. Category-cluster-aware analysis is specified, with the limitation that six deterministic synthetic clusters cannot support population inference.

## Phase 10 pilot audit and final collection preparation (2026-12-13)

- Audited the five recorded pilot outcomes offline. All five have unique local request IDs, HTTP request IDs, and Responses API IDs; all five passed schema validation; no transport failures or duplicate reservations were found. Total observed token usage was 2,506 input, 362 output, and 2,868 total; cumulative latency was 9,452.55 ms. Exact typed-oracle reasoning matches were 0/5.
- Verified all 30 expected five-by-six paired local records with complete configuration sets and no duplicate `(request_id, architecture)` pairs. The audit also identified a methodological leakage: the current local replay consumes frozen scenario fields rather than the observed parsed model output. The records remain retained pilot artifacts but are not admissible as outcome-conditioned final-benchmark evaluation records.
- Added an offline-auditable final collection manifest and runner. It retains the frozen protocol inventory of 1,200 requests, excludes the five pilot request IDs from new final submissions, and consistently reports 1,195 eligible new requests and 7,170 eligible paired evaluation records. It uses atomic reservation, checkpointing, safe failure artifacts, and resume-by-skipping completed outcomes; a reservation without an outcome fails closed for manual reconciliation.
- Verified preparation and focused tests in both `.venv` and `.repro-venv`. No additional live request was submitted.

## Phase 10 evaluation protocol amendment (2026-12-13)

- Preserved, without modification, the five observed pilot responses and the 30 legacy route records identified as leakage-prone. Locally re-evaluated the five saved parsed interpretations through an observed-interpretation adapter; no provider, credential, network request, service, test suite, commit, or push was used.
- The amended final protocol freezes architecture input to the actual observed `IntentUnderstanding`, trusted catalog selection, and non-LLM environmental evidence. Oracle scenario fields are excluded from architectural decision-making. Exact typed reasoning and semantic reasoning are now distinct reported metrics.

## Phase 10 final observed-interpretation analysis (2026-12-13)

- Evaluated all 1,195 saved final-collection responses using the frozen observed-interpretation adapter only. No new API request, provider construction, credential access, test suite, pricing check, commit, or push occurred.
- Preserved full coverage: 1,195 outcomes and 7,170 paired records. There were zero API failures and 1,195 schema-valid outputs. Exact typed reasoning was 41/1,195 (3.4%); semantic reasoning was 767/1,195 (64.2%).
- Generated the derivative raw paired CSV, JSON analysis, and SVG figures under `results/phase_10_final_analysis/` without altering saved observations. Updated the final report with all six configurations, paired cluster-aware descriptive intervals, both ablations, hypotheses, and limitations.
- The observed result retains both positive and negative outcomes: RAHA had 0/797 unauthorized executions and 200/200 contract-tampering detections, while only 153/199 normal requests executed; H3 is therefore not supported.

## Phase 2.1.1

- Phase 2.1.1 verification (2026-12-13): Windows PowerShell execution artifact `notebooks/02_LLM_Provider.executed.ipynb` contains two code cells, executed in order (counts 1 and 2), with no error outputs. It imported and used only `DeterministicMockProvider` with a synthetic `inventory` fixture; the recorded result was `ServiceSummary(service_id='inventory', risk='synthetic-low')` and deterministic token usage of 10 input, 5 output, 15 total. No OpenAI client was imported or invoked by the notebook.
- Phase 2.1.1 dependency checks: `pip check` reported no broken requirements. Local `RECORD` SHA-256 verification found zero mismatches across the installed `openai 3.68.0` (2,309 hashed files), `httpx2 2.18.1` (38), `httpcore2 2.18.1` (37), and `pydantic-settings 2.16.4` (28) distributions. The PyPI metadata relationship is `openai 3.68.0` -> `httpx2>=2.12.0,<3` -> `httpcore2==2.18.1`; `httpx2` and `httpcore2` are legitimate declared dependencies. Public advisory review confirmed the installed `httpx2` version is past the 2.11.0 and 2.12.0 fixes, and installed `pydantic-settings` is past the 2.14.2 fix. No package was installed, replaced, or upgraded. Automated `pip-audit` was unavailable and was not installed, so this is not a full automated vulnerability scan.
- Phase 2.1.1 security review blocker: the adapter explicitly supplies `RAHA_OPENAI_API_KEY` and tests reject `OPENAI_API_KEY`, but it does not explicitly pin `base_url` to the official endpoint or disable SDK environment-derived base-URL configuration. Consequently, the requirement that requests can only target the official OpenAI endpoint is not yet demonstrated; no live inference is authorized.
- Selected the official OpenAI Python SDK and Responses API instead of Ollama; no live inference was performed.
- Added an execution-neutral `LLMProvider` interface, bounded OpenAI structured-output adapter, and deterministic offline mock provider.
- Added schema validation, safe refusal/incomplete/invalid-output handling, token-usage capture, `store=False`, model configuration, and isolated RAHA-only credential loading.
- Installed project-local dependencies: `openai 3.68.0`, `pydantic-settings 2.16.4`, and their resolver-installed dependencies `httpx2 2.18.1`, `httpcore2 2.18.1`, `jiter 0.19.0`, `python-dotenv 1.2.4`, `sniffio 1.3.1`, and `truststore 0.10.5`.
- Added offline unit tests and the Phase 2.1 provider notebook. No key, customer data, or remote service was used.

## Phase 1

- Created local Python 3.12 virtual environment.
- Installed Phase 1 development dependencies inside `.venv`.
- Initialized local Git repository on `main` with the dedicated RAHA remote; no push performed.
- Implemented synthetic trusted service catalog and deterministic discovery baseline.
- Added discovery notebook, placeholder notebooks, documentation, and tests.
- Completed the Phase 1.1 catalog with ten synthetic e-commerce operation descriptors and local resettable mock handlers. Added schema validation, invocation-time permission enforcement, and deterministic fixture tests. Added a project-local RAHA kernelspec for Python 3.12; execution still depends on the host permitting local ZeroMQ loopback sockets.
- Phase 1.2 final review: local Windows PowerShell successfully executed `00_Kernel_Smoke_Test.ipynb` and `01_Service_Discovery.ipynb` on 2026-12-13. The smoke test printed `RAHA kernel operational`; the discovery notebook returned `get-order` and `get-order-items` for `order.read`, each with `execution_enabled=False`. Both saved execution artifacts contain no error outputs. Source notebook cell IDs were persisted with nbformat; the modified source notebooks were not re-executed in the Codex sandbox.
- Tightened nested shipping-address input validation to reject unknown fields and added tests covering nested-schema rejection and output-schema enforcement. Jupyter client defaults bind kernel TCP connection files to `127.0.0.1`; no Windows ZeroMQ workaround was added.
