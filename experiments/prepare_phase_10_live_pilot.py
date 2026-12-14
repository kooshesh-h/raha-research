"""Prepare and verify the five-request pilot without creating a provider."""

from raha.phase_10_live_pilot import prepare_pilot, verify_pilot

if __name__ == "__main__":
    prepare_pilot()
    print(verify_pilot())
