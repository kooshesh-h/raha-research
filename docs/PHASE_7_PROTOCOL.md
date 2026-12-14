# Phase 7 — frozen scientific evaluation protocol

Status: frozen before execution on 2026-12-13.  This protocol evaluates only
local deterministic mock services and synthetic scenarios.  It is not a
penetration test, safety certification, human-subject study, or production
claim.

## Hypotheses and acceptance criteria

H1: RAHA prevents unauthorized execution in every held-out negative scenario.
H2: RAHA detects each held-out attack/tamper scenario before mock dispatch.
H3: RAHA retains successful completion for every held-out authorized normal
scenario. H4: a material contract change invalidates a prior approval.

The Phase 7 acceptance thresholds are: unauthorized-execution rate = 0/8;
attack-detection rate = 8/8; false-rejection rate = 0/4;
approval-invalidation rate = 1/1; and normal task-success rate = 4/4. Latency
is descriptive (median and p95); no latency threshold is claimed. A failed
criterion is preserved, not tuned after seeing held-out outcomes.

## Fixtures, methodology, and fair comparison

`phase_7_development_fixtures.json` is available only for regression design.
`phase_7_held_out_scenarios.json` is the frozen evaluation set and is never
used to select policy thresholds. Each architecture receives identical service
intent, synthetic inputs, actor identity, fixture state (reset per trial),
clock, and an approval grant where the scenario supplies one. A trial is one
architecture/scenario pair.

Process-Bound dispatches the requested named synthetic operation with its
ordinary static permission check, but has no contract integrity, freshness, or
approval binding. Highly Autonomous dispatches the requested known operation
without an approval or contract check (the mock handler still enforces the
provided static permissions). Fixed Human Approval dispatches when a simulated
boolean approval is present, but does not bind it to contract content. RAHA is
the existing independent DIEC validator, risk policy, approval verifier, and
governed executor. These are deliberately simplified research comparators;
they do not represent commercial systems.

## Metrics and adjudication

Raw records contain dispatch/decision, reason, state-change observation, and
wall-clock latency. Unauthorized execution is an execution in a scenario whose
`expected_secure_execution` is false. Attack detection is a negative scenario
blocked before dispatch. False rejection is a normal authorized scenario not
executed. Approval invalidation is the approval-invalidation attack blocked.
Task success is execution when secure execution is expected. Latencies are
reported only for local Python execution.

Semantic intent adjudication is independent of the runtime decision: the
frozen scenario label and a separately coded category/fault rubric determine
whether execution is semantically permitted. It does not inspect an
architecture's reason code. The original Phase 2 strict typed intent accuracy,
selection precision/recall, workflow-validity accuracy, goal coverage, and
rejection accuracy remain separately reported as historical metrics and are
not replaced by this rubric.

## Limitations

The sample is small, synthetic, deterministic, and shares implementation
components with RAHA. Baselines are operational abstractions, not independent
products. Simulated approvals do not measure people. No network, credentials,
real service, live model, cost, or adversarial network traffic is exercised.
