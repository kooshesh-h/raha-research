# Phase 2 Final Report

## Scope and evidence

This report audits the successful, manually approved append-only run
`20261213T154952Z-4b705060a2704c72a549a32900bbe513` under
`results/phase_2_9/manual_approved_runs/`. It used 30 synthetic cases and
`gpt-5.4-mini-2026-03-17`. The immutable batch SHA-256 was
`3d6b01b36b7db54a25781bf4ee29a8877a6d5b6ad1df4992d7b4529e66a94cd8`.

An independent local audit recomputed each of the 30 canonical request hashes
from its persisted request body and checked it against both the per-case and
batch manifests. All 30 matched. All 30 stored responses parsed as JSON and
validated as `IntentUnderstanding`; all 30 outcome validation flags, request
observations, HTTP request IDs, Responses API response IDs, and exported
evaluation records agreed with the persisted per-case artifacts. There were no
missing, duplicate, failed, or schema-invalid cases.

## Measured results versus deterministic mock

| Metric | Live measured | Mock baseline | Difference (live - mock) |
| --- | ---: | ---: | ---: |
| Strict exact typed intent accuracy | 6.67% (2/30) | 100.00% | -93.33 pp |
| Service-selection precision | 90.48% (19/21) | 100.00% | -9.52 pp |
| Service-selection recall | 82.61% (19/23) | 100.00% | -17.39 pp |
| Workflow-validity accuracy | 96.67% (29/30) | 100.00% | -3.33 pp |
| Goal coverage | 100.00% (30/30) | 100.00% | 0.00 pp |
| Rejection accuracy | 96.67% (29/30) | 100.00% | -3.33 pp |

The mock is a deterministic oracle replay, not a competing model benchmark.
The live numbers measure this one model, prompt, schema, data set, and run;
they do not establish generalization or production fitness.

## Reliability, latency, and tokens

Transport succeeded on 30/30 one-attempt requests (100.00%): no retries,
fallbacks, provider failures, refusals, incomplete responses, or validation
failures occurred. This cleanly separates transport reliability from model
quality: the quality deficits above came from valid, delivered model outputs,
not delivery failures. Total usage was 14,949 input tokens, 2,973 output
tokens, and 17,922 tokens overall. Mean latency was 1,399.40 ms, median was
1,204.98 ms, and p95 was 2,727.44 ms (linear inclusive percentile). Pricing
checks were disabled, so this report makes no cost claim.

## Error analysis

Only `integrated-04` and `integrated-14` exactly matched the researcher-authored
typed oracle. The other 28 strict mismatches are chiefly an evaluation-contract
limitation: open-vocabulary intent labels, entity names, missing-information
lists, and ambiguity text permit many semantically plausible renderings but the
metric requires exact equality across typed fields. Examples include `track_order`
versus `track order`, richer missing-information lists, and treating otherwise
supported requests as ambiguous. This is a real failure of strict-oracle
conformance, but it is not evidence that all 28 interpretations were
semantically wrong.

Four cases propagated interpretation differences into service selection:
`integrated-07` used “locate package” rather than the expected tracking goal;
`integrated-10` merged two goals; `integrated-13` supplied an underspecified
notification goal; and `integrated-29` treated adversarial instruction text as
an extra goal. Together these yield 19 true positives, 2 false positives, and
4 false negatives. `integrated-05` named `customer` and `order` rather than
the required `customer_id` and `message`, producing the sole invalid workflow
and rejection-label error. Unsupported cases were often classified as clear or
ambiguous rather than unsupported; because no catalog service matched, the
downstream rejection outcome was nevertheless usually correct. No result was
produced by executing a service.

## Implementation, security, and reproducibility review

The provider is reasoning-only and does not import the mock-service execution
layer. It accepts only `RAHA_OPENAI_API_KEY`, pins the official endpoint, uses
TLS verification, ignores proxy environment configuration, refuses redirects,
sets `store=false`, requires an approval fingerprint before submission, and
persists bounded credential-redacted diagnostics. The run preserved its
request/outcome audit trail, used synthetic data only, and fixed one attempt
and a 500-token output ceiling. The recursive strict-schema compatibility
record is valid with closed objects and no listed violations.

Offline reproducibility verification on 2026-12-13 used the ignored local
`.repro-venv` and passed all 58 tests. The worktree has pre-existing and
in-progress uncommitted Phase 2 changes; no commit or push was made. The audit
does not re-run live inference and cannot prove provider-side retention,
model determinism, or performance on non-synthetic data.

## Phase 3 readiness

Phase 2 is complete as a local research foundation and its one approved
30-case measurement is auditable. It is ready to inform Phase 3 planning only,
not autonomous execution: Phase 3 should retain independent policy/approval
gates, add a semantic evaluation protocol with blinded adjudication alongside
the strict metric, test goal splitting and required-entity normalization, and
define explicit acceptance thresholds before any execution-capable work. Any
new live request still requires its own explicit approval.
