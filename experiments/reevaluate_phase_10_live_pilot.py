"""Re-evaluate saved pilot responses locally; makes no provider request."""

import json
from pathlib import Path

from raha.intent_understanding import IntentUnderstanding
from raha.phase_10_live_pilot import PILOT_REQUEST_IDS
from raha.phase_10_observed_evaluation import evaluate_observed_interpretation

ROOT = Path(__file__).resolve().parents[1]
OBSERVED = ROOT / "results" / "phase_10_live_pilot_observed"


def main() -> dict:
    scenarios = {
        row["scenario_id"]: row
        for row in json.loads(
            (ROOT / "datasets/phase_8_1_held_out_scenarios.json").read_text(
                encoding="utf-8"
            )
        )
    }
    truth = {
        row["scenario_id"]: row
        for row in json.loads(
            (
                ROOT / "results/phase_10_live_preparation/reasoning_ground_truth.json"
            ).read_text(encoding="utf-8")
        )
    }
    all_records = []
    reasoning = []
    for request_id in PILOT_REQUEST_IDS:
        outcome = json.loads(
            (OBSERVED / request_id / "outcome.json").read_text(encoding="utf-8")
        )
        scenario_id = request_id.rsplit("-r", 1)[0]
        observed = IntentUnderstanding.model_validate_json(
            outcome["raw_response"]["output"][0]["content"][0]["text"]
        )
        expected = IntentUnderstanding.model_validate(
            truth[scenario_id]["expected_output"]
        )
        records = evaluate_observed_interpretation(
            request_id=request_id,
            scenario=scenarios[scenario_id],
            observed=observed,
            expected=expected,
            exact_oracle_match=outcome["validation"]["exact_oracle_match"],
        )
        (
            OBSERVED
            / request_id
            / "paired_architecture_results_observed_interpretation.json"
        ).write_text(
            json.dumps(records, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        all_records.extend(records)
        reasoning.append(
            {
                "request_id": request_id,
                "exact_match": records[0]["reasoning_exact_match"],
                "semantic_match": records[0]["reasoning_semantic_match"],
            }
        )
    report = {
        "result_scope": "five previously observed pilot responses; local re-evaluation only",
        "leakage_control": "architecture decisions consumed the recorded parsed IntentUnderstanding; scenario oracle service/intent/category fields were not decision inputs",
        "reasoning_accuracy": {
            "exact_typed": {
                "count": sum(row["exact_match"] for row in reasoning),
                "denominator": len(reasoning),
            },
            "semantic": {
                "count": sum(row["semantic_match"] for row in reasoning),
                "denominator": len(reasoning),
            },
        },
        "paired_record_count": len(all_records),
        "records_file": "paired_architecture_results_observed_interpretation.json",
        "legacy_paired_records_retained": True,
    }
    (OBSERVED / "reevaluation_report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return report


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True))
