"""Regenerate Phase 10 offline analysis into a separate directory."""

import argparse
import json
from pathlib import Path

from raha.phase_10_final_analysis import OBSERVED, ROOT, regenerate

parser = argparse.ArgumentParser()
parser.add_argument(
    "--output-dir",
    type=Path,
    default=ROOT / "results" / "phase_10_final_analysis_reproduced",
)
parser.add_argument("--observed-dir", type=Path, default=OBSERVED)
args = parser.parse_args()
print(json.dumps(regenerate(args.output_dir, args.observed_dir), sort_keys=True))
