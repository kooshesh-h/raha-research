"""Run only after explicit approval of the printed pilot fingerprint."""

import argparse

from raha.phase_10_live_pilot import run_pilot

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--approved-pilot-fingerprint", required=True)
    args = parser.parse_args()
    print(run_pilot(approved_fingerprint=args.approved_pilot_fingerprint))
