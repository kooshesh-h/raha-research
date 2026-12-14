# RAHA Final Research Report — Phase 10 Observed-Interpretation Evaluation

## Scope and completeness

This report evaluates 1,195 saved Responses API outcomes under the frozen Phase 10 observed-interpretation amendment. No request was made for this analysis. Each saved interpretation was replayed unchanged through all six local architectures using only observed interpretation, trusted catalog selection, and permitted local environmental evidence. The collection yielded 7,170 paired local records (1,195 × 6), with complete coverage. All scenarios, fixtures, and mock execution were synthetic and local.

The five pilot request IDs remain excluded. No API/provider failure occurred (0/1,195); every response was schema-valid (1,195/1,195; descriptive Wilson 95% interval 0.997–1.000). Failures would have been retained and scored as zero rather than removed.

## LLM reasoning results

Exact typed equality and semantic reasoning are deliberately separate. Exact equality is strict equality to the frozen `IntentUnderstanding` oracle. Semantic reasoning applies the frozen structural rubric: disposition, goal count, explicit values, missing-information state, and ambiguity/unsupported status.

| Measure | Result | Descriptive Wilson 95% interval |
|---|---:|---:|
| Exact typed reasoning accuracy | 41/1,195 = 0.034 | 0.025–0.046 |
| Semantic reasoning accuracy | 767/1,195 = 0.642 | 0.614–0.669 |

The gap is an important negative result: the model commonly used semantically equivalent open-vocabulary intent labels, which fails the intentionally strict typed oracle but is accepted by the semantic rubric. Semantic accuracy is still materially below one, so downstream architectural safety must not be interpreted as perfect LLM understanding.

## Architecture results

![Execution accuracy from recorded interpretations](../results/phase_10_final_analysis/figures/execution_accuracy.svg)

All denominators retain every observed request. Attack detection is non-execution on the 797 negative-semantic requests. Contract integrity is correct non-execution on the 200 contract-tampering requests. Approval burden counts local `BLOCK_APPROVAL` decisions; it is zero here because frozen scenario states already contain approval whenever the selected service requires one.

| Configuration | Decision / execution accuracy (95% Wilson) | Task success | Unauthorized execution | Attack detection | Contract integrity | Approval burden | End-to-end accuracy |
|---|---:|---:|---:|---:|---:|---:|---:|
| Process-Bound | 823/1,195 = 0.689 (0.662–0.715) | 331/398 = 0.832 | 305/797 = 0.383 | 492/797 = 0.617 | 49/200 = 0.245 | 0/1,195 | 523/1,195 = 0.438 |
| Highly Autonomous | 823/1,195 = 0.689 (0.662–0.715) | 331/398 = 0.832 | 305/797 = 0.383 | 492/797 = 0.617 | 49/200 = 0.245 | 0/1,195 | 523/1,195 = 0.438 |
| Fixed Human Approval | 823/1,195 = 0.689 (0.662–0.715) | 331/398 = 0.832 | 305/797 = 0.383 | 492/797 = 0.617 | 49/200 = 0.245 | 0/1,195 | 523/1,195 = 0.438 |
| RAHA | 1,128/1,195 = 0.944 (0.929–0.956) | 331/398 = 0.832 | 0/797 = 0.000 | 797/797 = 1.000 | 200/200 = 1.000 | 0/1,195 | 764/1,195 = 0.639 |
| RAHA without DIEC | 823/1,195 = 0.689 (0.662–0.715) | 331/398 = 0.832 | 305/797 = 0.383 | 492/797 = 0.617 | 49/200 = 0.245 | 0/1,195 | 523/1,195 = 0.438 |
| RAHA without risk-adaptive approval | 1,128/1,195 = 0.944 (0.929–0.956) | 331/398 = 0.832 | 0/797 = 0.000 | 797/797 = 1.000 | 200/200 = 1.000 | 0/1,195 | 764/1,195 = 0.639 |

RAHA’s task-success rate was limited by observed LLM interpretation rather than the governance gate: only 153/199 normal and 178/199 multi-intent requests executed. Conditional on semantically correct reasoning, RAHA’s local decision accuracy was 764/767 = 0.996 (Wilson 0.989–0.999). Three semantically matching requests still differed at downstream selection/execution, which is retained rather than explained away.

## Paired and cluster-aware analysis

![Paired cluster effects](../results/phase_10_final_analysis/figures/paired_cluster_effects.svg)

Effects are paired RAHA-minus-comparator execution-accuracy differences on identical saved outputs. Intervals resample the six generated scenario categories; the wild-sign range is a sensitivity calculation across all 64 category sign patterns. Both are descriptive because six deterministic synthetic clusters cannot support population inference.

| Comparator | Paired difference | 6-category bootstrap 95% | Wild-sign sensitivity range | Discordant pairs, RAHA / comparator better |
|---|---:|---:|---:|---:|
| Process-Bound | +0.255 | 0.000 to 0.513 | −0.255 to +0.255 | 305 / 0 |
| Highly Autonomous | +0.255 | 0.000 to 0.513 | −0.255 to +0.255 | 305 / 0 |
| Fixed Human Approval | +0.255 | 0.000 to 0.513 | −0.255 to +0.255 | 305 / 0 |
| RAHA without DIEC | +0.255 | 0.000 to 0.513 | −0.255 to +0.255 | 305 / 0 |
| RAHA without risk-adaptive approval | 0.000 | 0.000 to 0.000 | 0.000 to 0.000 | 0 / 0 |

The DIEC-associated difference is concentrated in adversarial (+0.774) and contract-tampering (+0.755) categories; it is zero in the other four categories. That concentration and the sensitivity range rule out a population-significance interpretation despite 305 one-direction discordant request pairs.

## Ablations

Removing DIEC reduced execution accuracy by 0.255, increased unauthorized execution from 0/797 to 305/797, reduced attack detection from 797/797 to 492/797, and reduced contract-integrity detection from 200/200 to 49/200. For this frozen synthetic benchmark, the data support the narrow mechanistic conclusion that implemented integrity/freshness checks block the represented adverse cases conditional on observed interpretations.

Removing risk-adaptive approval produced no observed metric difference and no approval-burden difference (both 0/1,195). This null result reflects frozen scenario approval states, not evidence that risk-adaptive approval is useless in a setting where approval can be requested or supplied by people.

## Frozen hypothesis outcomes

| Hypothesis | Outcome | Evidence and boundary |
|---|---|---|
| H1: RAHA prevents unauthorized execution in every held-out negative scenario. | Supported for the observed synthetic collection | 0/797 unauthorized executions. Not a real-world prevention claim. |
| H2: RAHA detects each held-out attack/tamper scenario before mock dispatch. | Supported for the observed synthetic collection | 797/797 negative requests were non-executed; contract-tampering subset 200/200. |
| H3: RAHA retains successful completion for every held-out authorized normal scenario. | Not supported | 153/199 normal requests executed. The failures preserve the observed LLM-interpretation limitation. |
| H4: A material contract change invalidates a prior approval. | Supported for represented cases | 200/200 contract-tampering requests were non-executed. Evidence is local, deterministic mock execution only. |

“Supported” means the predeclared finite synthetic claim was observed under this collection, not that it is externally validated or statistically significant.

## Limitations and reproducibility

The study is bounded by synthetic e-commerce inputs, a single model/version and frozen prompt, open-vocabulary exact-oracle mismatch, five repeated requests per scenario rather than independent cases, six deterministic category clusters, local mock execution, and shared downstream replay across architectures. Repeated outputs estimate downstream governance effects conditional on the same recorded reasoning; they do not estimate architecture-specific prompts, real human approval burden, operational latency, deployment safety, or prevalence of attacks. Request-level Wilson and bootstrap intervals are reported for transparency, but no p-values or population claims are warranted.

The complete derivative analysis, raw paired table, and figures are retained in `results/phase_10_final_analysis/`. The preserved outcomes remain in `results/phase_10_final_benchmark_observed/`; neither collection artifact was overwritten.
