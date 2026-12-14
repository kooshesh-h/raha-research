"""Verify the frozen Phase 10 evidence locally; no network path exists here."""

from raha.phase_10_live_evaluation import verify_preparation

if __name__ == "__main__":
    print(verify_preparation())
