"""Local, credential-free artifacts for reproducible structured-output experiments."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping


class ExperimentFingerprintMismatchError(RuntimeError):
    """The request differs from the request that was approved."""


def canonical_json(value: Any) -> str:
    """Return the stable representation used for request fingerprints."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def request_fingerprint(request: Mapping[str, Any]) -> str:
    return hashlib.sha256(canonical_json(request).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class PreparedRequest:
    """The canonical, immutable credential-free request approved for submission.

    The canonical UTF-8 JSON bytes are the one source used for both the
    fingerprint and the request passed to the SDK. A fresh decoded mapping is
    made only at the SDK boundary, after approval has succeeded.
    """

    canonical_payload: bytes
    fingerprint_sha256: str

    @classmethod
    def from_request(cls, request: Mapping[str, Any]) -> "PreparedRequest":
        canonical_payload = canonical_json(request).encode("utf-8")
        return cls(
            canonical_payload=canonical_payload,
            fingerprint_sha256=hashlib.sha256(canonical_payload).hexdigest(),
        )

    def payload(self) -> dict[str, Any]:
        """Return the approved payload at the one mutable SDK boundary."""
        return json.loads(self.canonical_payload)


@dataclass(frozen=True)
class ExperimentApproval:
    """Approval material supplied before an OpenAI request may be submitted."""

    artifact_directory: Path
    approved_fingerprint: str
    input_cost_per_million_usd: float = 0.0
    output_cost_per_million_usd: float = 0.0


def persist_request_and_verify(
    *, approval: ExperimentApproval, request: PreparedRequest
) -> str:
    """Persist the complete credential-free request, then reject unapproved changes."""
    directory = approval.artifact_directory
    directory.mkdir(parents=True, exist_ok=True)
    fingerprint = request.fingerprint_sha256
    manifest = {
        "request": request.payload(),
        "request_fingerprint_sha256": fingerprint,
        "approved_fingerprint_sha256": approval.approved_fingerprint,
    }
    (directory / "request_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    if fingerprint != approval.approved_fingerprint:
        raise ExperimentFingerprintMismatchError(
            "Request fingerprint does not match the approved fingerprint; submission rejected."
        )
    return fingerprint


def persist_outcome(
    *,
    approval: ExperimentApproval,
    response_text: str | None,
    latency_ms: float,
    http_request_id: str | None,
    response_id: str | None,
    usage: dict[str, int],
    validation: dict[str, Any],
) -> None:
    """Persist observable results without accepting credentials as an input."""
    input_cost = usage["input_tokens"] * approval.input_cost_per_million_usd / 1_000_000
    output_cost = (
        usage["output_tokens"] * approval.output_cost_per_million_usd / 1_000_000
    )
    outcome = {
        "http_request_id": http_request_id,
        "latency_ms": latency_ms,
        "response": response_text,
        "responses_api_response_id": response_id,
        "token_usage": usage,
        "cost_usd": input_cost + output_cost,
        "validation": validation,
    }
    (approval.artifact_directory / "outcome.json").write_text(
        json.dumps(outcome, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
