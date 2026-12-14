"""Create the corrected 30-scenario approval package without submitting it."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "src"))

from raha.integrated_evaluation import load_cases
from raha.live_integrated_experiments import prepare_corrected_batch

CASES_PATH = ROOT / "datasets" / "integrated_experiment_cases.json"
HISTORICAL_MANIFEST = (
    ROOT / "results" / "phase_2_7" / "live_batch" / "batch_manifest.json"
)
OUTPUT_DIRECTORY = ROOT / "results" / "phase_2_9" / "corrected_live_batch"


def main() -> None:
    manifest = prepare_corrected_batch(
        load_cases(CASES_PATH),
        cases_path=CASES_PATH,
        output_directory=OUTPUT_DIRECTORY,
        historical_batch_manifest=HISTORICAL_MANIFEST,
    )
    print(manifest["batch_fingerprint_sha256"])


if __name__ == "__main__":
    main()
