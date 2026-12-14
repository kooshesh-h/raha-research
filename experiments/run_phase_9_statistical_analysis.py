"""Generate Phase 9 derivative artifacts without changing retained results."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from raha.phase_9_statistical_analysis import write_artifacts

if __name__ == "__main__":
    result = write_artifacts()
    print(f"audited_records={result['input_record_count']}")
