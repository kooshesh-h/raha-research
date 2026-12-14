"""Run only after explicit approval of the printed final fingerprint."""

import argparse

from raha.phase_10_final_runner import run_final_collection

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--approved-final-fingerprint", required=True)
    args = parser.parse_args()
    print(run_final_collection(approved_fingerprint=args.approved_final_fingerprint))
