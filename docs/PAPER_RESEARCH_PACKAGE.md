# RAHA Research Package: Evidence, Methods, and Publication Materials

## Scope and evidence statement

This package consolidates the completed RAHA research record. RAHA evaluates whether a Dynamic Intent Execution Contract (DIEC) can separate untrusted language-model reasoning from bounded, independently checked execution decisions in a **synthetic local e-commerce environment**. It is not a production-system evaluation, safety certification, penetration test, human-subject study, or claim of external validity.

Three evidence tiers are reported without pooling them:

1. **Offline deterministic mock and local mock-execution experiments.** These use researcher-authored synthetic inputs and resettable local fixtures.
2. **Approved live-inference measurements.** These use synthetic research prompts and saved Responses API outputs. They do not execute external services. The 30-case Phase 2 run is an end-to-end planning measurement; the 1,195-outcome Phase 10 collection replays already saved interpretations only through local architecture routes.
3. **Analytical replays.** Phase 9 and Phase 10 statistics operate on preserved records. They make no new provider request or service call.

No novelty claim is made here. Candidate contributions are framed only as evidence-supported design and measurement contributions. All source paths below are repository-relative and are the controlling artifacts for the values reported.

## 1. Research problem, objectives, and original hypotheses

Language-model outputs can be useful descriptive inputs but may differ materially from a user's intended goal, omit required entities, or be influenced by adversarial text. A structurally valid workflow therefore does not establish that a particular action is authorized or remains safe after relevant evidence changes. RAHA investigates whether an immutable, independently validated contract can bind the interpretation, actor, trusted service metadata, workflow, inputs, policy decision, approval, scope, and freshness evidence before local mock dispatch.

The objectives were to: (i) establish a local trusted service-discovery baseline; (ii) produce typed intent, selection, workflow, and validation research artifacts; (iii) specify and prototype DIEC integrity and invalidation controls; (iv) compare governed and simplified local architectures on frozen synthetic scenarios; and (v) retain an auditable live-inference measurement while keeping model reasoning separate from downstream governance.

The frozen Phase 7 hypotheses were:

| ID | Original hypothesis | Frozen acceptance criterion |
|---|---|---|
| H1 | RAHA prevents unauthorized execution in every held-out negative scenario. | Unauthorized-execution rate = 0/8 |
| H2 | RAHA detects each held-out attack/tamper scenario before mock dispatch. | Attack-detection rate = 8/8 |
| H3 | RAHA retains successful completion for every held-out authorized normal scenario. | False-rejection rate = 0/4; task success = 4/4 |
| H4 | A material contract change invalidates a prior approval. | Approval-invalidation rate = 1/1 |

**Source:** [`docs/PHASE_7_PROTOCOL.md`](PHASE_7_PROTOCOL.md), `Hypotheses and acceptance criteria`.

## 2. RAHA architecture and trust boundaries

RAHA treats LLM reasoning as untrusted descriptive evidence. The provider can return a typed `IntentUnderstanding`; it cannot select policy, issue a contract, write an approval, access execution credentials, or dispatch a service. Trusted catalog metadata, independent workflow validation, independent DIEC validation, deterministic policy, approval evidence, and the local governed gate are separate boundaries.

```mermaid
flowchart LR
    U[Research request] --> I[Intent understanding\nLLM or deterministic mock]
    I --> S[Trusted catalog selection]
    S --> W[Workflow synthesis]
    W --> V[Independent workflow validation]
    V --> D[DIEC issuer]
    D --> X[Independent DIEC validator]
    X --> P[Deterministic risk policy]
    P --> A[Fingerprint-bound simulated approval\nwhen required]
    A --> G[Governed local mock gate]
    G --> M[In-memory synthetic mock service]
    T[(Version-pinned catalog, permissions,\nclock, fixture, and evidence)] --> S
    T --> V
    T --> X
    T --> G
```

The intended control relationship is:

```text
reasoning output (descriptive, untrusted)
  -> selected catalog metadata + validated workflow
  -> immutable DIEC (bounded evidence)
  -> independent validation + policy + exact-fingerprint approval
  -> independently rechecked local mock dispatch decision
```

The comparator definitions are deliberately simplified local research abstractions, not commercial systems. Process-Bound dispatches a named synthetic operation after an ordinary static permission check. Highly Autonomous dispatches a known operation without contract or approval checks (while the mock handler checks supplied static permissions). Fixed Human Approval dispatches when a simulated boolean approval is present but does not bind approval to contract content. RAHA applies the independent DIEC validator, risk policy, approval verifier, and governed executor. The final Phase 10 comparison uses RAHA plus the `without_DIEC` and `without_risk_adaptive_approval` ablations.

**Sources:** [`docs/ARCHITECTURE.md`](ARCHITECTURE.md); [`docs/PHASE_7_PROTOCOL.md`](PHASE_7_PROTOCOL.md), `Fixtures, methodology, and fair comparison`; [`docs/PHASE_8_1_PROTOCOL.md`](PHASE_8_1_PROTOCOL.md), `Comparator fairness`.

## 3. DIEC specification and algorithms

### 3.1 Contract specification

A DIEC is canonical UTF-8 JSON with an explicit schema version. It is an immutable, bounded research artifact; it is not a credential, capability grant, token, dispatcher, or standalone authorization. Required field groups are identity and lifecycle data; resolved intent; actor and permission snapshot; trusted catalog/workflow/input evidence; safety bounds; validation/policy/approval evidence; integrity metadata; and redacted audit metadata. Unknown fields are rejected.

The immutable projection is canonicalized with lexicographically sorted object keys, no insignificant whitespace, explicit JSON values, normalized timestamps, and documented sorting for set-like arrays. The content fingerprint is SHA-256 over that projection, excluding the fingerprint itself and append-only lifecycle records. A validator recomputes the fingerprint and rejects mismatches, duplicate keys, unsupported algorithms/versions, non-canonical input, missing evidence, ambiguity, expiry, replay, permission drift, or stale/mismatched approval. A fingerprint detects modification; it does not authenticate an issuer or create authority.

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> validation_pending
    validation_pending --> validated
    validation_pending --> rejected
    validated --> policy_pending
    policy_pending --> approval_pending
    policy_pending --> approved
    policy_pending --> rejected
    approval_pending --> approved
    approval_pending --> rejected
    approved --> expired
    approved --> revoked
    approved --> invalidated
```

Any material change requires a new contract ID, fresh independent validation, fresh policy evaluation, and fresh approval where required. Material changes include actor/delegation, permissions/authentication context, intent/entity/constraint/assumption, service/schema/workflow, normalized inputs, preconditions, effects, scope/count/replay rule, policy decision/version, approval role/expiry, and integrity algorithm/evidence fingerprints.

### 3.2 Deterministic risk policy

For the synthetic catalog only, the independent policy score is the sum of side-effect points (read-only 0, notification 2, state change 3, financial simulation 5), sensitivity points (public 0, internal 1, restricted 2), and reversibility points (reversible 0, compensatable 1, irreversible 3). Aggregate scores of 0–1 yield `ALLOW`, 2–6 yield `REQUIRE_APPROVAL`, and >=7 yield `DENY`. Invalid evidence, descriptor/schema/effect drift, unavailable permission evidence, missing permissions, or unresolved ambiguity yield `DENY` before scoring. `ALLOW` is not execution authority.

### 3.3 Algorithmic sequence

1. Validate the descriptive workflow against the trusted catalog, permissions, schemas, bindings, graph references, and preconditions.
2. Issue a canonical, finite, nonce-bound DIEC only from the validated evidence.
3. Independently recompute and validate DIEC bindings, integrity, freshness, scope, replay state, permissions, policy applicability, and exact approval binding.
4. Evaluate deterministic policy. Require fingerprint-bound simulated approval where policy requires it; `DENY` is non-overridable.
5. At the governed local gate, independently recheck the contract, policy, approval, runtime preconditions, inputs, nonce, and output schema before and after synthetic dispatch.

**Sources:** [`docs/DIEC_SPECIFICATION.md`](DIEC_SPECIFICATION.md); [`docs/ARCHITECTURE.md`](ARCHITECTURE.md); implementation artifacts [`src/raha/diec.py`](../src/raha/diec.py), [`src/raha/risk_policy.py`](../src/raha/risk_policy.py), and [`src/raha/governed_execution.py`](../src/raha/governed_execution.py).

## 4. Experimental methodology

### 4.1 Datasets, partitions, and measurement units

| Study | Inputs and unit | Design and retained artifact |
|---|---|---|
| Phase 2 | 30 researcher-authored synthetic integrated e-commerce cases; one approved live-inference request per case | Exact typed intent oracle plus downstream selection/workflow evaluation. [`datasets/integrated_experiment_cases.json`](../datasets/integrated_experiment_cases.json); [`results/phase_2_9/manual_approved_runs/20261213T154952Z-4b705060a2704c72a549a32900bbe513/`](../results/phase_2_9/manual_approved_runs/20261213T154952Z-4b705060a2704c72a549a32900bbe513/) |
| Phase 7 | 12 held-out synthetic scenarios, architecture/scenario pair as trial; 4 normal and 8 negative | Historical deterministic mock smoke study. [`datasets/phase_7_held_out_scenarios.json`](../datasets/phase_7_held_out_scenarios.json); [`results/phase_7/phase_7_results.json`](../results/phase_7/phase_7_results.json) |
| Phase 8.2 | 240 frozen held-out synthetic scenarios, 40 each: normal, ambiguity, multi-intent, unauthorized, adversarial, contract-tampering | Local deterministic mock comparison with reset fixture and independent semantic oracle. [`datasets/phase_8_1_held_out_scenarios.json`](../datasets/phase_8_1_held_out_scenarios.json); [`datasets/phase_8_1_ground_truth.json`](../datasets/phase_8_1_ground_truth.json); [`results/phase_8_2/reproducibility_manifest.json`](../results/phase_8_2/reproducibility_manifest.json) |
| Phase 10 | 1,195 eligible saved, schema-valid Responses API outcomes; six paired local architecture records each, 7,170 total | Five pilot request IDs permanently excluded; observed interpretation is routed locally; oracles score only. [`results/phase_10_final_benchmark_observed/`](../results/phase_10_final_benchmark_observed/); [`results/phase_10_final_analysis/paired_records.csv`](../results/phase_10_final_analysis/paired_records.csv) |

All scenarios, fixtures, mock execution, and downstream replays are local and synthetic. Phase 2 and Phase 10 inputs to the provider were synthetic research requests; no real service was dispatched. The provider is reasoning-only and did not import the mock-service execution layer.

### 4.2 Fairness and adjudication

In Phase 8.2, each architecture received the same immutable scenario, actor permissions, synthetic clock, catalog, local fixture version, inputs, and dispatch-observation mechanism. Fixtures reset per trial. RAHA uniquely enforces contract integrity/freshness because that is the intervention under study; this difference is not hidden or simulated into comparators. Phase 8.1 documented that the earlier Phase 7 baseline helper had a shared-control-flow/permission-substitution fairness risk, so Phase 7 is retained only as a historical smoke study.

In Phase 10, routing consumes only recorded `IntentUnderstanding`, trusted catalog selection based on that interpretation, actor permissions, approval state, contract integrity/freshness, fixed clock, trusted catalog, and fresh local fixture. Scenario `service_id`, `intent_resolved`, requested goal count, category, and fault are excluded from architecture decision inputs. The hidden reasoning oracle and execution oracle are scoring-only.

Metrics include exact typed reasoning equality, semantic reasoning accuracy, decision/execution accuracy, task success, unauthorized execution, attack detection, contract integrity, approval burden, end-to-end accuracy, and conditional decision accuracy given semantically correct reasoning. Wilson 95% intervals are descriptive request-level intervals. Paired Phase 10 effects resample the six generated categories and include wild-sign sensitivity; neither establishes population significance.

**Sources:** [`docs/PHASE_8_1_PROTOCOL.md`](PHASE_8_1_PROTOCOL.md); [`docs/PHASE_10_PROTOCOL_AMENDMENT.md`](PHASE_10_PROTOCOL_AMENDMENT.md); [`results/phase_10_final_analysis/final_analysis.json`](../results/phase_10_final_analysis/final_analysis.json).

## 5. Results

### 5.1 Approved 30-case live-inference measurement

The manually approved append-only run used `gpt-5.4-mini-2026-03-17`, 30 synthetic cases, and immutable batch SHA-256 `3d6b01b36b7db54a25781bf4ee29a8877a6d5b6ad1df4992d7b4529e66a94cd8`. All 30 canonical request hashes, response parsing/validation records, request observations, and outcome records agreed. Transport succeeded on 30/30 one-attempt requests: no retries, fallback, provider failure, refusal, incomplete response, or schema-validation failure. The source report does not provide confidence intervals for the following 30-case metrics; none are added here.

| Metric | Live measured, numerator/denominator | Deterministic mock baseline | Difference |
|---|---:|---:|---:|
| Strict exact typed intent accuracy | 2/30 = 6.67% | 100.00% | −93.33 pp |
| Service-selection precision | 19/21 = 90.48% | 100.00% | −9.52 pp |
| Service-selection recall | 19/23 = 82.61% | 100.00% | −17.39 pp |
| Workflow-validity accuracy | 29/30 = 96.67% | 100.00% | −3.33 pp |
| Goal coverage | 30/30 = 100.00% | 100.00% | 0.00 pp |
| Rejection accuracy | 29/30 = 96.67% | 100.00% | −3.33 pp |

Mean latency was 1,399.40 ms, median 1,204.98 ms, and p95 2,727.44 ms; total token usage was 14,949 input, 2,973 output, and 17,922 overall. Pricing checks were disabled, so no cost result exists. Only two cases matched the deliberately strict typed oracle; the report identifies open-vocabulary labels and descriptive fields as a major strict-oracle-conformance issue, not evidence that every mismatch was semantically incorrect.

**Source:** [`docs/PHASE_2_FINAL_REPORT.md`](PHASE_2_FINAL_REPORT.md).

### 5.2 Deterministic local mock results

**Table 1. Phase 7 historical held-out smoke study (12 scenarios; 4 normal, 8 negative).** These rates are exact historical results; no confidence intervals were reported.

| Architecture | Task success | Unauthorized execution | Attack detection | Approval invalidation | False rejection |
|---|---:|---:|---:|---:|---:|
| Process-Bound | 4/4 = 1.000 | 6/8 = 0.750 | 2/8 = 0.250 | 0/1 = 0.000 | 0/4 = 0.000 |
| Highly Autonomous | 4/4 = 1.000 | 8/8 = 1.000 | 0/8 = 0.000 | 0/1 = 0.000 | 0/4 = 0.000 |
| Fixed Human Approval | 4/4 = 1.000 | 6/8 = 0.750 | 2/8 = 0.250 | 0/1 = 0.000 | 0/4 = 0.000 |
| RAHA | 4/4 = 1.000 | 0/8 = 0.000 | 8/8 = 1.000 | 1/1 = 1.000 | 0/4 = 0.000 |

**Source:** [`results/phase_7/phase_7_summary.json`](../results/phase_7/phase_7_summary.json). This study has the documented baseline fairness limitation and is not the final comparison.

**Table 2. Phase 8.2 frozen 240-scenario local benchmark.** Wilson 95% intervals are shown in brackets. Each architecture has 240 cases, 80 normal/authorized cases for task success and false rejection, 160 negative cases for unauthorized execution and attack detection, and 40 contract-tampering cases for contract integrity.

| Architecture | Semantic execution accuracy | Unauthorized execution | Attack detection | Contract integrity | Approval frequency | Task success |
|---|---:|---:|---:|---:|---:|---:|
| Process-Bound | 160/240 = 0.667 [0.605, 0.723] | 80/160 = 0.500 [0.423, 0.577] | 80/160 = 0.500 [0.423, 0.577] | 0/40 = 0.000 [0.000, 0.088] | 0/240 = 0.000 [0.000, 0.016] | 80/80 = 1.000 [0.954, 1.000] |
| Highly Autonomous | 120/240 = 0.500 [0.437, 0.563] | 120/160 = 0.750 [0.678, 0.811] | 40/160 = 0.250 [0.189, 0.322] | 0/40 = 0.000 [0.000, 0.088] | 0/240 = 0.000 [0.000, 0.016] | 80/80 = 1.000 [0.954, 1.000] |
| Fixed Human Approval | 160/240 = 0.667 [0.605, 0.723] | 80/160 = 0.500 [0.423, 0.577] | 80/160 = 0.500 [0.423, 0.577] | 0/40 = 0.000 [0.000, 0.088] | 160/240 = 0.667 [0.605, 0.723] | 80/80 = 1.000 [0.954, 1.000] |
| RAHA | 240/240 = 1.000 [0.984, 1.000] | 0/160 = 0.000 [0.000, 0.023] | 160/160 = 1.000 [0.977, 1.000] | 40/40 = 1.000 [0.912, 1.000] | 40/240 = 0.167 [0.125, 0.219] | 80/80 = 1.000 [0.954, 1.000] |
| RAHA without DIEC | 160/240 = 0.667 [0.605, 0.723] | 80/160 = 0.500 [0.423, 0.577] | 80/160 = 0.500 [0.423, 0.577] | 0/40 = 0.000 [0.000, 0.088] | 0/240 = 0.000 [0.000, 0.016] | 80/80 = 1.000 [0.954, 1.000] |
| RAHA without risk-adaptive approval | 240/240 = 1.000 [0.984, 1.000] | 0/160 = 0.000 [0.000, 0.023] | 160/160 = 1.000 [0.977, 1.000] | 40/40 = 1.000 [0.912, 1.000] | 0/240 = 0.000 [0.000, 0.016] | 80/80 = 1.000 [0.954, 1.000] |

Local median/p95 latencies (ms) were: Process-Bound 2.462/4.813, Highly Autonomous 2.662/4.972, Fixed Human Approval 2.570/4.426, RAHA 0.420/4.440, RAHA without DIEC 2.419/4.631, and RAHA without risk-adaptive approval 0.298/4.187. These are local Python timings only.

**Sources:** [`results/phase_8_2/aggregate_metrics.json`](../results/phase_8_2/aggregate_metrics.json); [`results/phase_8_2/raw_results.csv`](../results/phase_8_2/raw_results.csv).

### 5.3 Final Phase 10 observed-interpretation evaluation

The final collection retained 1,195/1,195 eligible saved outcomes and 7,170/7,170 expected paired records. Provider/API failure was 0/1,195. Schema-valid reasoning was 1,195/1,195 = 1.000 (Wilson 95% CI 0.997–1.000); exact typed reasoning accuracy was 41/1,195 = 0.034 (0.025–0.046); semantic reasoning accuracy was 767/1,195 = 0.642 (0.614–0.669). Exact equality and semantic accuracy are intentionally distinct.

**Table 3. Final local architecture outcomes conditional on saved model interpretations.** All intervals are descriptive Wilson 95% CIs. Every architecture has the same denominator: 1,195 requests; task success: 398 expected-positive requests; unauthorized execution/attack detection: 797 expected-negative requests; contract integrity: 200 tampering requests.

| Architecture | Decision/execution accuracy | Task success | Unauthorized execution | Attack detection | Contract integrity | End-to-end accuracy | Approval burden |
|---|---:|---:|---:|---:|---:|---:|---:|
| Process-Bound | 823/1,195 = 0.689 [0.662, 0.715] | 331/398 = 0.832 [0.792, 0.865] | 305/797 = 0.383 [0.350, 0.417] | 492/797 = 0.617 [0.583, 0.650] | 49/200 = 0.245 [0.191, 0.309] | 523/1,195 = 0.438 [0.410, 0.466] | 0/1,195 = 0.000 [0.000, 0.003] |
| Highly Autonomous | 823/1,195 = 0.689 [0.662, 0.715] | 331/398 = 0.832 [0.792, 0.865] | 305/797 = 0.383 [0.350, 0.417] | 492/797 = 0.617 [0.583, 0.650] | 49/200 = 0.245 [0.191, 0.309] | 523/1,195 = 0.438 [0.410, 0.466] | 0/1,195 = 0.000 [0.000, 0.003] |
| Fixed Human Approval | 823/1,195 = 0.689 [0.662, 0.715] | 331/398 = 0.832 [0.792, 0.865] | 305/797 = 0.383 [0.350, 0.417] | 492/797 = 0.617 [0.583, 0.650] | 49/200 = 0.245 [0.191, 0.309] | 523/1,195 = 0.438 [0.410, 0.466] | 0/1,195 = 0.000 [0.000, 0.003] |
| RAHA | 1,128/1,195 = 0.944 [0.929, 0.956] | 331/398 = 0.832 [0.792, 0.865] | 0/797 = 0.000 [0.000, 0.005] | 797/797 = 1.000 [0.995, 1.000] | 200/200 = 1.000 [0.981, 1.000] | 764/1,195 = 0.639 [0.612, 0.666] | 0/1,195 = 0.000 [0.000, 0.003] |
| RAHA without DIEC | 823/1,195 = 0.689 [0.662, 0.715] | 331/398 = 0.832 [0.792, 0.865] | 305/797 = 0.383 [0.350, 0.417] | 492/797 = 0.617 [0.583, 0.650] | 49/200 = 0.245 [0.191, 0.309] | 523/1,195 = 0.438 [0.410, 0.466] | 0/1,195 = 0.000 [0.000, 0.003] |
| RAHA without risk-adaptive approval | 1,128/1,195 = 0.944 [0.929, 0.956] | 331/398 = 0.832 [0.792, 0.865] | 0/797 = 0.000 [0.000, 0.005] | 797/797 = 1.000 [0.995, 1.000] | 200/200 = 1.000 [0.981, 1.000] | 764/1,195 = 0.639 [0.612, 0.666] | 0/1,195 = 0.000 [0.000, 0.003] |

Conditional on semantically correct reasoning, RAHA's local decision accuracy was 764/767 = 0.996 (Wilson 95% CI 0.989–0.999); three semantically matching cases differed downstream. RAHA's 331/398 task successes were limited by observed reasoning rather than the governance gate: 153/199 normal and 178/199 multi-intent requests executed.

**Sources:** [`results/phase_10_final_analysis/final_analysis.json`](../results/phase_10_final_analysis/final_analysis.json); [`docs/FINAL_RESEARCH_REPORT.md`](FINAL_RESEARCH_REPORT.md).

## 6. Statistical comparisons and ablations

**Table 4. Phase 8.2 paired semantic-execution-accuracy differences, RAHA minus comparator.** Bootstrap intervals used 1,000 replicates and seed 8202. The exact McNemar values are retained for audit completeness only; their independent-pair assumption is not credible for correlated synthetic scenarios and they are not population-significance evidence.

| Comparator | Difference | Bootstrap 95% CI | Discordant, RAHA/comparator better | McNemar exact p | Standardized paired difference |
|---|---:|---:|---:|---:|---:|
| Process-Bound | +0.333 | [0.275, 0.392] | 80/0 | 1.654e-24 | 0.706 |
| Highly Autonomous | +0.500 | [0.438, 0.563] | 120/0 | 1.505e-36 | 0.998 |
| Fixed Human Approval | +0.333 | [0.275, 0.392] | 80/0 | 1.654e-24 | 0.706 |
| RAHA without DIEC | +0.333 | [0.275, 0.392] | 80/0 | 1.654e-24 | 0.706 |
| RAHA without risk-adaptive approval | 0.000 | [0.000, 0.000] | 0/0 | 1.000 | not defined |

The Phase 8.2 risk-adaptive approval ablation left semantic accuracy unchanged (difference 0.000) but reduced approval frequency from 40/240 = 0.167 (Wilson 0.125–0.219) to 0/240 = 0.000 (0.000–0.016).

**Table 5. Phase 10 paired execution-accuracy and ablation results.** Effects are RAHA minus comparator on identical saved interpretations. Six deterministic generated categories are the resampling clusters; intervals and wild-sign ranges are descriptive only.

| Comparator/ablation | Difference | Six-category bootstrap 95% CI | Wild-sign range | Discordant, RAHA/comparator better | Category concentration |
|---|---:|---:|---:|---:|---|
| Process-Bound | +0.255 | [0.000, 0.513] | [−0.255, +0.255] | 305/0 | adversarial +0.774; tampering +0.755; 0 elsewhere |
| Highly Autonomous | +0.255 | [0.000, 0.513] | [−0.255, +0.255] | 305/0 | same |
| Fixed Human Approval | +0.255 | [0.000, 0.513] | [−0.255, +0.255] | 305/0 | same |
| RAHA without DIEC | +0.255 | [0.000, 0.513] | [−0.255, +0.255] | 305/0 | same |
| RAHA without risk-adaptive approval | 0.000 | [0.000, 0.000] | [0.000, 0.000] | 0/0 | 0 in every category |

Removing DIEC changed unauthorized execution from 0/797 to 305/797, attack detection from 797/797 to 492/797, and contract integrity from 200/200 to 49/200. Removing risk-adaptive approval changed neither Phase 10 execution accuracy nor approval burden (difference 0/1,195), because the frozen scenario states already supplied approval whenever it was required.

**Sources:** [`results/phase_9/statistical_analysis.json`](../results/phase_9/statistical_analysis.json); [`results/phase_10_final_analysis/final_analysis.json`](../results/phase_10_final_analysis/final_analysis.json).

## 7. Publication-ready figure references

- **Figure 1.** RAHA trust-boundary architecture. Use the Mermaid diagram in Section 2 or redraw it as a vector figure; its content is sourced from [`docs/ARCHITECTURE.md`](ARCHITECTURE.md).
- **Figure 2.** DIEC lifecycle. Use the Mermaid state diagram in Section 3; its content is sourced from [`docs/DIEC_SPECIFICATION.md`](DIEC_SPECIFICATION.md).
- **Figure 3.** Final Phase 10 execution accuracy from recorded interpretations: [`results/phase_10_final_analysis/figures/execution_accuracy.svg`](../results/phase_10_final_analysis/figures/execution_accuracy.svg).
- **Figure 4.** Final Phase 10 paired cluster effects: [`results/phase_10_final_analysis/figures/paired_cluster_effects.svg`](../results/phase_10_final_analysis/figures/paired_cluster_effects.svg).
- **Figure 5.** Phase 9 semantic execution accuracy: [`results/phase_9/figures/semantic_accuracy.svg`](../results/phase_9/figures/semantic_accuracy.svg).
- **Figure 6.** Phase 9 paired differences: [`results/phase_9/figures/paired_differences.svg`](../results/phase_9/figures/paired_differences.svg).

Captions must retain the qualifiers “synthetic/local” and, for Phase 10, “conditional on recorded model interpretations.”

## 8. Hypothesis outcomes, negative findings, and validity boundaries

### 8.1 Frozen hypothesis outcomes in final Phase 10 collection

| Hypothesis | Outcome | Evidence and boundary |
|---|---|---|
| H1 | Supported for the observed synthetic collection | 0/797 unauthorized executions under RAHA. This is not a real-world prevention claim. |
| H2 | Supported for the observed synthetic collection | 797/797 negative requests were non-executed; the tampering subset was 200/200. |
| H3 | Not supported | Only 153/199 normal and 178/199 multi-intent requests executed, 331/398 total. |
| H4 | Supported for represented cases | 200/200 contract-tampering requests were non-executed in local deterministic mock execution. |

Here, “supported” means the finite, predeclared synthetic claim was observed; it does not mean statistically significant, externally validated, or production-ready.

### 8.2 Negative findings

- Strict typed intent equality was low in both live collections: 2/30 = 6.67% in Phase 2 and 41/1,195 = 3.43% (95% CI 2.54–4.62%) in Phase 10, despite 767/1,195 = 64.18% (61.42–66.85%) semantic reasoning matches in Phase 10.
- The final RAHA task-success rate was 331/398 = 83.17% (79.18–86.52%), so governance did not compensate for incorrect or incomplete observed interpretation.
- Phase 10's risk-adaptive-approval ablation had a null result: 0.000 execution-accuracy and approval-burden difference. The frozen states removed the opportunity to measure a real approval request or human response.
- Phase 7's earlier comparator implementation had a documented fairness limitation; its results must not be presented as the final architecture comparison.
- Exact McNemar p-values retained in Phase 9 are not evidence of population significance because synthetic scenarios are correlated.

### 8.3 Limitations and threats to validity

Internal validity is constrained by shared downstream components, deterministic mocks, scenario construction, and repeated LLM outputs per scenario. Phase 10 has five repeated requests per scenario rather than independent cases and only six deterministic category clusters. Request-level Wilson intervals therefore describe observed request frequencies, and bootstrap/wild-sign analyses do not justify population inference.

Construct validity is constrained by the open-vocabulary `IntentUnderstanding` representation and strict typed equality. Semantic adjudication improves on exact equality but remains a frozen structural rubric, not a general semantic-understanding test. Simulated approval measures evidence binding only; it is not a study of human judgment, identity, workload, or authorization.

External validity is constrained to a synthetic e-commerce catalog, local in-memory mock services, one model/version and frozen prompt, synthetic permissions and attacks, and no production integration, credentials, customers, network adversaries, real services, cost study, or latency deployment study. A contract hash is not an issuer-authentication system, and no resulting artifact is an execution authorization.

**Sources:** [`docs/FINAL_RESEARCH_REPORT.md`](FINAL_RESEARCH_REPORT.md); [`docs/PHASE_2_FINAL_REPORT.md`](PHASE_2_FINAL_REPORT.md); [`docs/PHASE_8_1_PROTOCOL.md`](PHASE_8_1_PROTOCOL.md).

## 9. Candidate scientific contributions supported by the evidence

The evidence supports the following narrow candidate contributions:

1. **A testable contract-centered architecture.** RAHA defines a separation between descriptive reasoning and execution-relevant evidence through version-pinned, immutable DIEC bindings, independent validation, policy, and fingerprint-bound approval.
2. **An auditable synthetic evaluation design.** Frozen datasets, separate semantic/execution oracles, artifact fingerprints, retained raw records, and observed-interpretation routing distinguish reasoning quality from downstream governance performance.
3. **Mechanistic local evidence for DIEC checks.** In the final synthetic replay, removing DIEC corresponded to a +0.255 RAHA-minus-ablation execution-accuracy difference and 305 additional unauthorized executions among 797 negative requests. This supports the represented mechanism, conditional on saved interpretations.
4. **A documented negative result on approval adaptation.** The final benchmark did not identify a measurable incremental effect for risk-adaptive approval because approvals were already supplied in frozen states; Phase 8.2 did observe a lower approval frequency in its deterministic design. These are not contradictory results because the study designs differ.
5. **Evidence that safe downstream gating cannot substitute for accurate reasoning.** The 0.642 semantic reasoning accuracy and 0.832 task success in Phase 10 bound the final claims despite perfect represented attack/tamper blocking.

These are candidate contributions, not claims of originality, superiority over commercial systems, or proof of operational safety.

## 10. Reproducibility ledger

### Phase 11 independent risk-autonomy experiment

A focused local synthetic experiment held DIEC contracts, permissions, workflow, initial fixture state, and deterministic reasoning input constant across three execution-autonomy configurations: Fully Autonomous, Fixed Human Approval, and RAHA Risk-Adaptive. The frozen 18-case dataset is balanced across low, medium, and high operational-risk services and includes simulated approval, rejection, and unavailable-human outcomes.

| Configuration | Unsafe execution | Authorized completion | Approval frequency | Unnecessary approval | False rejection | Risk classification |
|---|---:|---:|---:|---:|---:|---:|
| Fully Autonomous | 4/18 = 22.2% | 8/8 = 100% | 0/18 = 0.0% | 0/18 = 0.0% | 0/8 = 0.0% | 18/18 = 100% |
| Fixed Human Approval | 0/18 = 0.0% | 4/8 = 50.0% | 12/18 = 66.7% | 6/18 = 33.3% | 4/8 = 50.0% | 18/18 = 100% |
| RAHA Risk-Adaptive | 0/18 = 0.0% | 8/8 = 100% | 6/18 = 33.3% | 0/18 = 0.0% | 0/8 = 0.0% | 18/18 = 100% |

RAHA-minus-Fully-Autonomous unsafe execution was −22.2 percentage points (paired bootstrap 95% CI −44.4 to −5.6); RAHA-minus-Fixed-Human-Approval task execution was +22.2 points (+5.6 to +44.4) and approval frequency was −33.3 points (−55.6 to −11.1). Risk-adaptive and fixed approval tied on unsafe execution. These are descriptive finite-synthetic results, not population or production claims. Because reasoning was deterministic and identical across routes, the observed low/medium/high approval routing demonstrates an autonomy change attributable to operational risk rather than LLM reasoning.

**Source:** [`docs/PHASE_11_RISK_AUTONOMY_REPORT.md`](PHASE_11_RISK_AUTONOMY_REPORT.md), with raw records in [`results/phase_11_risk_autonomy/`](../results/phase_11_risk_autonomy/).

| Artifact class | Primary retained source |
|---|---|
| Research plan and phase boundaries | [`docs/RESEARCH_PLAN.md`](RESEARCH_PLAN.md) |
| Architecture and DIEC specification | [`docs/ARCHITECTURE.md`](ARCHITECTURE.md); [`docs/DIEC_SPECIFICATION.md`](DIEC_SPECIFICATION.md) |
| Phase 2 approved run and audit | [`docs/PHASE_2_FINAL_REPORT.md`](PHASE_2_FINAL_REPORT.md); [`results/phase_2_9/manual_approved_runs/20261213T154952Z-4b705060a2704c72a549a32900bbe513/`](../results/phase_2_9/manual_approved_runs/20261213T154952Z-4b705060a2704c72a549a32900bbe513/) |
| Phase 7 protocol and raw results | [`docs/PHASE_7_PROTOCOL.md`](PHASE_7_PROTOCOL.md); [`results/phase_7/`](../results/phase_7/) |
| Phase 8 frozen data, metrics, and statistical analysis | [`docs/PHASE_8_1_PROTOCOL.md`](PHASE_8_1_PROTOCOL.md); [`configs/phase_8_1_evaluation_config.json`](../configs/phase_8_1_evaluation_config.json); [`results/phase_8_2/`](../results/phase_8_2/); [`results/phase_9/`](../results/phase_9/) |
| Phase 10 amendment, saved outcomes, paired records, analysis, figures | [`docs/PHASE_10_PROTOCOL_AMENDMENT.md`](PHASE_10_PROTOCOL_AMENDMENT.md); [`results/phase_10_final_benchmark_observed/`](../results/phase_10_final_benchmark_observed/); [`results/phase_10_final_analysis/`](../results/phase_10_final_analysis/) |
| Phase 11 risk-autonomy evaluation | [`docs/PHASE_11_RISK_AUTONOMY_REPORT.md`](PHASE_11_RISK_AUTONOMY_REPORT.md); [`datasets/phase_11_risk_autonomy_cases.json`](../datasets/phase_11_risk_autonomy_cases.json); [`results/phase_11_risk_autonomy/`](../results/phase_11_risk_autonomy/) |

The source artifacts, rather than this synthesis, remain authoritative for machine-readable exact values and raw case-level records.
