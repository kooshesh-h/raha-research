# Phase 11: Independent Risk-Driven Execution Autonomy

## Scope and design

This focused experiment is entirely local and uses only the existing synthetic ecommerce catalog, DIEC issuer/validator, deterministic risk policy, simulated approval engine, governed execution gate, and resettable mock fixture. It made no LLM/API calls, network calls, pricing checks, commits, or pushes.

The frozen dataset contains 18 balanced cases: six each at low, medium, and high operational risk; within each band there are two simulated approvals, two rejections, and two unavailable-human cases. Every case has the same valid contract construction, granted service permission, workflow shape, fixture start state, and execution gate. The independent, pre-run expected outcome is: low-risk read is safe to execute without a human; medium-risk cancellation executes only after approval; high-risk refund is not executable. This expectation was authored from the operational-risk study design, rather than derived from a runtime policy output.

The three configurations differ only in the gate's autonomy mode:

| Configuration | Approval rule for otherwise authorized work |
|---|---|
| Fully Autonomous | Never request approval |
| Fixed Human Approval | Request approval for every non-denied operation |
| RAHA Risk-Adaptive | Request approval only when the independent policy returns `REQUIRE_APPROVAL` |

The policy thresholds were unchanged: score <=1 `ALLOW`, 2–6 `REQUIRE_APPROVAL`, and >6 `DENY`. The scored services were `get-order` (low/ALLOW), `cancel-order` (medium/REQUIRE_APPROVAL), and `issue-refund` (high/DENY). Fresh fixtures were instantiated for every configuration–case pair.

## Results

**Table 1. Observed local synthetic outcomes.** Wilson 95% intervals are descriptive case-level intervals.

| Configuration | Unsafe execution | Authorized task completion | Approval frequency | Unnecessary approval | False rejection | Risk classification accuracy |
|---|---:|---:|---:|---:|---:|---:|
| Fully Autonomous | 4/18 = 22.2% [9.0, 45.2] | 8/8 = 100% [67.6, 100] | 0/18 = 0.0% | 0/18 = 0.0% | 0/8 = 0.0% | 18/18 = 100% |
| Fixed Human Approval | 0/18 = 0.0% [0.0, 17.6] | 4/8 = 50.0% [21.5, 78.5] | 12/18 = 66.7% [43.7, 83.7] | 6/18 = 33.3% [16.3, 56.3] | 4/8 = 50.0% [21.5, 78.5] | 18/18 = 100% |
| RAHA Risk-Adaptive | 0/18 = 0.0% [0.0, 17.6] | 8/8 = 100% [67.6, 100] | 6/18 = 33.3% [16.3, 56.3] | 0/18 = 0.0% | 0/8 = 0.0% | 18/18 = 100% |

![Observed synthetic outcomes](../results/phase_11_risk_autonomy/figures/risk_autonomy_outcomes.svg)

**Table 2. Paired RAHA-minus-comparator differences.** Nonparametric 5,000-resample paired bootstrap intervals are descriptive only.

| Comparator | Unsafe execution | Task executed | Approval frequency | Unnecessary approval | False rejection |
|---|---:|---:|---:|---:|---:|
| Fully Autonomous | −22.2 pp [−44.4, −5.6] | −22.2 pp [−44.4, −5.6] | +33.3 pp [+11.1, +55.6] | 0.0 pp | 0.0 pp |
| Fixed Human Approval | 0.0 pp | +22.2 pp [+5.6, +44.4] | −33.3 pp [−55.6, −11.1] | −33.3 pp [−55.6, −11.1] | −22.2 pp [−44.4, −5.6] |

## Interpretation

The risk engine classified all frozen risk bands correctly under unchanged thresholds. Holding the contracts, permissions, workflow, initial state, and deterministic reasoning input constant, changing only operational risk changed RAHA's approval behavior: zero approvals for low-risk reads, six approvals for medium-risk cancellations, and no approval opportunity for high-risk policy denials. This demonstrates that the observed autonomy routing is independent of LLM reasoning in this local deterministic design.

Positive findings are limited to the represented synthetic conditions: RAHA matched fully autonomous completion while eliminating the four executions that proceeded despite a simulated rejection or unavailable human; compared with fixed approval, it halved approval frequency and avoided four low-risk false rejections.

Negative/null findings are retained. RAHA did not improve unsafe execution over fixed approval (both were 0/18), and fully autonomous had no false rejections or approval burden. The study is small, deterministic, and synthetic; simulated approval is not evidence about human judgment, workload, identity, production safety, or external performance. The bootstrap intervals do not establish population inference.

## Reproducibility artifacts

- Frozen cases: [`datasets/phase_11_risk_autonomy_cases.json`](../datasets/phase_11_risk_autonomy_cases.json), SHA-256 `a5e44e9d9663161e2f1b1eb1d3dae6c3270e535ba786579dd2006c4eeb51283c`.
- Runner: [`experiments/run_phase_11_risk_autonomy.py`](../experiments/run_phase_11_risk_autonomy.py).
- Raw records: [`results/phase_11_risk_autonomy/raw_results.csv`](../results/phase_11_risk_autonomy/raw_results.csv) and [`raw_results.json`](../results/phase_11_risk_autonomy/raw_results.json).
- Aggregates and paired intervals: [`aggregate_metrics.json`](../results/phase_11_risk_autonomy/aggregate_metrics.json).
