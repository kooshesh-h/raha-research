"""Run the frozen Phase 11 local-only risk-autonomy experiment."""

from pathlib import Path

from raha.phase_11_risk_autonomy import run

root = Path(__file__).resolve().parents[1]
run(
    root / "datasets" / "phase_11_risk_autonomy_cases.json",
    root / "results" / "phase_11_risk_autonomy",
)
