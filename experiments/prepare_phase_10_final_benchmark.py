"""Prepare and verify the final Phase 10 collection plan without network access."""

from raha.phase_10_final_runner import prepare_final_runner, verify_final_runner

if __name__ == "__main__":
    prepare_final_runner()
    print(verify_final_runner())
