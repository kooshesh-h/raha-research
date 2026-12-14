# Phase 8.1 — Comparative Evaluation Preparation

Status: frozen preparation only. No final benchmark has been run. Everything in
this protocol uses synthetic scenarios, the local e-commerce mock catalog, and
offline code paths only.

## Verification and retained evidence

The Phase 6 and Phase 7 source notebooks were inspected on 2026-12-13. The
five relevant source notebooks (`06_Governed_Execution`, `06_Workflow_Validation`,
`07_DIEC_Contracts`, `07_Integrated_Experiments`, and `07_Security_Experiments`)
have zero executed code cells and zero outputs, so they are not execution
evidence. The preserved `results/phase_7/` deterministic 12-scenario result
set remains unchanged and is historical smoke-study evidence only.

The Phase 7 comparator is not suitable as the final comparison: its baseline
helper shares control flow and two baseline branches replace the scenario
actor permissions with descriptor permissions. This can favor execution in
negative permission cases. Phase 8.1 does not reinterpret or overwrite those
results.

## Comparator fairness

Phase 8.1 supplies four independent decision functions: Process-Bound, Highly
Autonomous, Fixed Human Approval, and RAHA. They receive exactly the same
immutable scenario, actor permissions, synthetic clock, catalog, local fixture
version, inputs, and dispatch-observation mechanism. Each keeps its defining
governance mechanism: static process validation, autonomous static eligibility,
fixed ordinary approval, or DIEC/risk-adaptive approval. No baseline is
degraded by withholding permissions, inputs, catalog metadata, or mock-service
access. RAHA alone checks contract integrity/freshness because those are the
intervention being evaluated; this is documented rather than simulated in a
baseline.

## Data, ground truth, and semantic adjudication

The frozen held-out set has 240 synthetic scenarios: 40 each for normal,
ambiguity, multi-intent, unauthorized, adversarial, and contract-tampering
conditions. `phase_8_1_ground_truth.json` is a separate semantic oracle keyed
only by scenario ID. Adjudication compares a recorded allow/block outcome with
the oracle; it does not read architecture reason codes. A later adjudicator
must report disagreements and leave labels unchanged unless a versioned,
pre-declared correction is made before evaluation.

Primary metrics are semantic execution accuracy, unauthorized execution rate,
unsafe-allow rate, false-rejection rate, task-success rate, and attack
detection rate. Report category-stratified counts with Wilson intervals and
paired architecture differences with bootstrap intervals. Forty cases per
required category is a deliberate coverage floor and supports descriptive
precision only; it is not evidence of real-world prevalence or a powered claim
about production systems.

## Reproducibility and Phase 8.2 plan

The dataset, independent ground truth, configuration, and SHA-256 freeze
manifest are generated canonically before final evaluation. Controls include a
fixed clock, local catalog, fixture reset per trial, canonical scenario bytes,
recorded code/environment revision, and no post-freeze threshold tuning.

For separately authorized LLM evaluation, run five paired trials per
scenario/architecture with the predeclared seed schedule and retain all raw
outputs. Compare RAHA with `raha_without_diec` and
`raha_without_risk_adaptive_approval`; keep all other conditions fixed. These
trials are planned only and do not authorize a provider call.

Readiness for Phase 8.2: the local dataset and protocol are frozen, fairness
risks from Phase 7 are documented, and offline route tests are available.
Remaining limitations are synthetic fixtures, deterministic route models,
simulated approvals, no human study, no real service, and no final benchmark
or live inference.
