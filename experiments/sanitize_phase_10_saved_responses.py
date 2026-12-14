"""Create a publication-safe, offline-replayable Phase 10 response package."""

import argparse
import hashlib
import json
from pathlib import Path

from raha.phase_10_final_analysis import OBSERVED, ROOT


def canonical(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def sanitize(source: Path, destination: Path) -> dict:
    if destination.exists():
        raise FileExistsError(f"refusing_to_overwrite:{destination}")
    rows = []
    for path in sorted(source.glob("*/outcome.json")):
        original = json.loads(path.read_text(encoding="utf-8"))
        if original.get("status") != "response_received" or not original.get(
            "validation", {}
        ).get("schema_valid"):
            continue
        text = original["raw_response"]["output"][0]["content"][0]["text"]
        row = {
            "request_id": original["request_id"],
            "request_fingerprint_sha256": original["request_fingerprint_sha256"],
            "status": "response_received",
            "validation": {
                "schema_valid": True,
                "exact_oracle_match": bool(
                    original["validation"]["exact_oracle_match"]
                ),
            },
            "recorded_output_text": text,
            "recorded_output_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            "token_usage": original.get("token_usage", {}),
        }
        target = destination / row["request_id"] / "outcome.json"
        target.parent.mkdir(parents=True)
        target.write_bytes(canonical(row) + b"\n")
        rows.append(
            {
                "request_id": row["request_id"],
                "recorded_output_sha256": row["recorded_output_sha256"],
            }
        )
    manifest = {
        "artifact_kind": "sanitized_saved_response_replay",
        "source_kind": "synthetic-prompt saved Responses API outputs",
        "response_count": len(rows),
        "removed_fields": [
            "http_request_id",
            "responses_api_response_id",
            "raw_response",
            "provider timestamps",
            "provider response metadata",
        ],
        "records": rows,
    }
    (destination / "sanitization_manifest.json").write_bytes(
        canonical(manifest) + b"\n"
    )
    return manifest


parser = argparse.ArgumentParser()
parser.add_argument("--source-dir", type=Path, default=OBSERVED)
parser.add_argument(
    "--output-dir",
    type=Path,
    default=ROOT / "results" / "phase_10_final_benchmark_sanitized",
)
args = parser.parse_args()
print(json.dumps(sanitize(args.source_dir, args.output_dir), sort_keys=True))
