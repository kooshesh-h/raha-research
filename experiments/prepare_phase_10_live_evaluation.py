"""Prepare the Phase 10 live-study evidence locally; no provider is created."""

from raha.phase_10_live_evaluation import prepare, verify_preparation

if __name__ == "__main__":
    manifest = prepare()
    print(
        {
            "request_count": manifest["design"]["request_count"],
            "approval": verify_preparation(),
        }
    )
