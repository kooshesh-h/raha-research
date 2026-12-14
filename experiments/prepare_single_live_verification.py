"""Create, but never submit, the Phase 2.8 single-request approval package."""

import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "src"))

from raha.single_live_verification import prepare_single_verification

if __name__ == "__main__":
    manifest = prepare_single_verification(
        cases_path=ROOT / "datasets" / "integrated_experiment_cases.json",
        output_directory=ROOT / "results" / "phase_2_8" / "single_live_verification",
    )
    print(manifest["corrected_request"]["request_fingerprint_sha256"])
