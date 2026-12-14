# RAHA — Risk-Adaptive Hybrid Autonomy

RAHA is reproducible research software for studying whether untrusted language-model reasoning can be separated from bounded, independently checked action in a **local synthetic e-commerce environment**. It is not a production system, safety certification, authorization system, or human-subject study.

This repository contains the source, frozen synthetic datasets, saved research outputs, protocols, figures, and local tests for the completed research record, including Phase 11. Offline workflows never dispatch an external service.

## Research overview and objectives

RAHA studies a contract-centred control boundary between descriptive reasoning and execution-relevant evidence. It asks whether an immutable, finite contract plus independent validation, deterministic risk policy, bound approval evidence, and a governed local mock gate can prevent represented unsafe or stale actions without treating an LLM output as authority.

Evidence is reported in three separate tiers:

- Local deterministic mock experiments on frozen synthetic inputs.
- Approved live-inference measurements using synthetic prompts and retained Responses API outputs; downstream analysis replays the saved outputs locally.
- Offline analytical replays that make no provider request.

All claims are limited to the represented synthetic conditions. See [the research package](docs/PAPER_RESEARCH_PACKAGE.md) and [final report](docs/FINAL_RESEARCH_REPORT.md) for methods, hypotheses, negative findings, and validity boundaries.

## Architecture

```mermaid
flowchart LR
    U[Research request] --> R[Descriptive reasoning\nLLM or deterministic mock]
    R --> S[Trusted catalog selection]
    S --> W[Workflow synthesis]
    W --> V[Independent workflow validation]
    V --> D[DIEC issuer]
    D --> X[Independent DIEC validator]
    X --> P[Deterministic risk policy]
    P --> A[Fingerprint-bound simulated approval\nwhen required]
    A --> G[Governed local mock gate]
    G --> M[In-memory synthetic mock service]
    T[(Pinned catalog, permissions,\nclock, fixture, and evidence)] --> S
    T --> V
    T --> X
    T --> G
```

### DIEC

The **Dynamic Intent Execution Contract (DIEC)** is canonical UTF-8 JSON that binds resolved intent, actor/permission snapshot, trusted catalog and workflow evidence, normalized inputs, scope, policy result, approval evidence, lifecycle constraints, and an SHA-256 integrity fingerprint. It is not a credential, capability, dispatcher, or authorization by itself. The independent validator rejects malformed, modified, expired, replayed, unauthorized, or stale-approval contracts. See [the DIEC specification](docs/DIEC_SPECIFICATION.md).

### Independent Risk-Driven Autonomy Engine

The engine independently scores the synthetic catalog's side effect, sensitivity, and reversibility characteristics. Scores 0–1 route to `ALLOW`, 2–6 to `REQUIRE_APPROVAL`, and 7+ to `DENY`; invalid or drifting evidence fails closed. The governed gate independently revalidates contract integrity, permissions, approval binding, input/output schemas, runtime preconditions, expiry, and nonce use before calling only a resettable local mock fixture.

The provider is reasoning-only: it has no authority or path to invoke a service, issue a contract, set policy, or grant approval.

## Key experimental results

The Phase 11 local synthetic risk-autonomy study holds contracts, permissions, workflow, fixture state, and deterministic reasoning constant across three routing policies. Its 18 frozen cases are descriptive finite-synthetic results, not population inference.

| Configuration | Unsafe execution | Authorized completion | Approval frequency | Unnecessary approval |
|---|---:|---:|---:|---:|
| Fully autonomous | 4/18 (22.2%) | 8/8 (100%) | 0/18 (0.0%) | 0/18 (0.0%) |
| Fixed human approval | 0/18 (0.0%) | 4/8 (50.0%) | 12/18 (66.7%) | 6/18 (33.3%) |
| RAHA risk-adaptive | 0/18 (0.0%) | 8/8 (100%) | 6/18 (33.3%) | 0/18 (0.0%) |

![Phase 11 observed synthetic outcomes](results/phase_11_risk_autonomy/figures/risk_autonomy_outcomes.svg)

In the final Phase 10 saved-response replay, RAHA had 0/797 unauthorized executions and detected 200/200 represented contract-tampering cases, while 331/398 authorized normal/multi-intent requests executed. Semantic reasoning matched the frozen rubric in 767/1,195 saved outputs (64.2%); strict typed equality was 41/1,195 (3.4%). These outcomes are conditional on recorded model interpretations and do not establish deployment safety or external validity.

![Phase 10 execution accuracy](results/phase_10_final_analysis/figures/execution_accuracy.svg)

Sources: [Phase 11 report](docs/PHASE_11_RISK_AUTONOMY_REPORT.md), [Phase 10 final report](docs/FINAL_RESEARCH_REPORT.md), and [paper research package](docs/PAPER_RESEARCH_PACKAGE.md).

## Repository layout

```text
src/raha/                  Research implementation and local mock components
tests/                     Offline unit and workflow tests
datasets/                  Researcher-authored synthetic datasets
configs/                   Frozen evaluation configuration
experiments/               Offline preparation, verification, and analysis entry points
notebooks/                 Executable research demonstrations and result readers
results/                   Retained raw records, statistics, manifests, and SVG figures
docs/                      Protocols, specifications, reports, and research package
requirements.lock.txt      Hash-pinned Python 3.12 environment
```

## Requirements and installation

Requirements: Python 3.12 (the package requires `>=3.12,<3.13`), `pip`, and a virtual environment tool. Internet access is required only for initial dependency installation. No key is required for tests, notebooks, Phase 9/11, or saved-response analysis. `requirements.lock.txt` is the authoritative pinned dependency graph.

### Windows PowerShell

```powershell
cd C:\AI-Research\RAHA
py -3.12 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

For a hash-locked environment instead:

```powershell
& .\.venv\Scripts\python.exe -m pip install --isolated --only-binary=:all: --require-hashes -r requirements.lock.txt
```

### Linux/macOS shell

```bash
cd /path/to/RAHA
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[dev]'
```

For a hash-locked environment:

```bash
python -m pip install --isolated --only-binary=:all: --require-hashes -r requirements.lock.txt
```

## Run the local application and tests

RAHA is a research library, not a network service or production CLI. Verify package/catalog loading:

### Quick start

```powershell
& .\.venv\Scripts\python.exe -c "from raha import build_ecommerce_catalog; print([item.service_id for item in build_ecommerce_catalog().list_services()])"
& .\.venv\Scripts\python.exe experiments\run_phase_11_risk_autonomy.py
```

This lists the ten synthetic services, then regenerates the local Phase 11 results. It needs no credentials or network access.

```powershell
& .\.venv\Scripts\python.exe -c "from raha import build_ecommerce_catalog; print([item.service_id for item in build_ecommerce_catalog().list_services()])"
& .\.venv\Scripts\python.exe -m pytest -q
```

```bash
python -c "from raha import build_ecommerce_catalog; print([item.service_id for item in build_ecommerce_catalog().list_services()])"
python -m pytest -q
```

## Notebooks

Run from the repository root; generated `*.executed.ipynb` outputs are ignored.

```powershell
& .\.venv\Scripts\python.exe -m jupyter nbconvert --to notebook --execute notebooks\07_DIEC_Contracts.ipynb --output 07_DIEC_Contracts.executed.ipynb --output-dir notebooks
```

```bash
python -m jupyter nbconvert --to notebook --execute notebooks/07_DIEC_Contracts.ipynb --output 07_DIEC_Contracts.executed.ipynb --output-dir notebooks
```

Offline demonstrations include `00_Kernel_Smoke_Test.ipynb`, `01_Service_Discovery.ipynb`, `02_LLM_Provider.ipynb` (deterministic mock), `06_Governed_Execution.ipynb`, `07_DIEC_Contracts.ipynb`, `08_Risk_Policy.ipynb`, `09_Human_Approval.ipynb`, `09_Statistical_Analysis.ipynb`, and `10_Phase_8_2_Comparative_Evaluation.ipynb`.

## Reproduce offline experiments and published artifacts

These commands do not construct an OpenAI provider and do not need `RAHA_OPENAI_API_KEY`.

```powershell
# Phase 11: regenerate local synthetic records, metrics, and SVG figure.
& .\.venv\Scripts\python.exe experiments\run_phase_11_risk_autonomy.py

# Phase 9: regenerate statistics and SVG figures from saved Phase 8.2 records.
& .\.venv\Scripts\python.exe experiments\run_phase_9_statistical_analysis.py

# Verify frozen Phase 10 preparation without a network path.
& .\.venv\Scripts\python.exe experiments\verify_phase_10_live_evaluation.py

# Regenerate the Phase 10 final metrics, paired records, and SVG figures from
# a sanitized 1,195-response package. Both commands write separate directories
# and never overwrite the preserved publication artifacts.
& .\.venv\Scripts\python.exe experiments\sanitize_phase_10_saved_responses.py --output-dir results\phase_10_final_benchmark_sanitized
& .\.venv\Scripts\python.exe experiments\reproduce_phase_10_final_analysis.py --observed-dir results\phase_10_final_benchmark_sanitized --output-dir results\phase_10_final_analysis_reproduced
```

Published Phase 10 tables and figures use the sanitized 1,195 synthetic-prompt response package under `results/phase_10_final_benchmark_sanitized/` and paired local replay under `results/phase_10_final_analysis/`. The regeneration command writes `paired_records.csv`, `final_analysis.json`, and SVG figures to a separate output directory and is verified against the preserved published coverage, reasoning, and per-architecture metrics. No API key is needed.

Raw pilot and provider-capture artifacts are intentionally excluded from the public release. Do not run `experiments/run_phase_10_final_benchmark.py` or other `run_approved_*` scripts for reproduction: they are approval-gated live-collection entry points.

## Optional live LLM execution

Live inference is outside ordinary reproduction and requires explicit approval for the exact request/fingerprint. It may use only synthetic inputs and the official OpenAI Responses API through `OpenAIResponsesProvider`.

1. Copy `.env.example` to ignored `.env` and set only `RAHA_OPENAI_API_KEY`; never use `OPENAI_API_KEY`.
2. Generate and verify the frozen manifest with `experiments/prepare_phase_10_final_benchmark.py`.
3. Obtain explicit approval for the printed final fingerprint.
4. Run `experiments/run_phase_10_final_benchmark.py --approved-final-fingerprint <approved-sha256>`.

The provider is fixed to the official endpoint, disables response storage where supported, uses bounded attempts/timeouts/token limits, and cannot access execution components. These instructions are not authorization to make a request.

## Datasets and limitations

All datasets are researcher-authored synthetic e-commerce cases. `datasets/phase_7_held_out_scenarios.json` contains Phase 7 held-out security scenarios; `datasets/phase_8_1_held_out_scenarios.json` and `datasets/phase_8_1_ground_truth.json` are the frozen 240-scenario comparison set and independent semantic oracle; `datasets/phase_11_risk_autonomy_cases.json` is the balanced 18-case risk-autonomy set. Dataset fingerprints and output manifests are retained alongside results.

Evidence is constrained by synthetic scenarios, a local in-memory fixture, deterministic downstream routing, one frozen provider/model setting for saved-response studies, repeated rather than independent requests, and six deterministic scenario categories. Simulated approval is not evidence about human judgement, identity, workload, or authorization. Descriptive Wilson and bootstrap intervals are not population inference.

## Citation and license

RAHA v1.0.0 is released under the [Apache License 2.0](LICENSE). Cite it using [CITATION.cff](CITATION.cff).

Authors: Kevin Kooshesh ([kevin@getkooshi.com](mailto:kevin@getkooshi.com)) and Tina Sharify Raad ([tina@getkooshi.com](mailto:tina@getkooshi.com)); Independent research, Kooshi project, Cyprus.

## Research integrity and scope

This is local research software. It contains no production service integration, customer data, enterprise credentials, or deployment path. Saved live-inference outputs originate only from synthetic prompts and are retained to support offline audit and replay.
