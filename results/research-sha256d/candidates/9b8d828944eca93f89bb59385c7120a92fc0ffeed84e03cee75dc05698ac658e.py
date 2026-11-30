"""A deliberately trivial structural positive control, not a Bitcoin break.

The benchmark's 55-byte message is payload[32] || salt[16] || domain[7].
In its single padded block, bytes 28..31 are message word W[7]. SHA-256
restricted to its first r <= 7 rounds consumes only W[0] .. W[r-1].
Changing W[7] therefore leaves the ENTIRE 256-bit inner digest unchanged.
That equality survives any deterministic outer hash, including full SHA-256.

This witnesses why a 256-bit-output result can still be very easy when rounds
are removed. It demonstrates the harness recognizing an algorithmic gain over
birthday search without suggesting an attack on Bitcoin's 64-round hash.

Run as an external solver with one JSON request on stdin:
    {"protocol_version": 1, "challenge": <sealed challenge>, "budget": 2}
It emits one JSON response on stdout, and is unsolved outside this exact track.
The two final SHA256d evaluations independently verify the proposed witness
and are included in the solver's self-reported counts.
"""

from __future__ import annotations

import json
from pathlib import Path
import sys
import time
from typing import Any

# Also allow a frozen campaign copy launched from the repository root.
for _root in (Path.cwd(), *Path(__file__).resolve().parents):
    if (_root / "btcbench" / "protocol.py").is_file():
        sys.path.insert(0, str(_root))
        break

from btcbench.protocol import PROTOCOL_VERSION, verify  # noqa: E402


def solve(challenge: Any, budget: int) -> dict[str, Any]:
    metrics = {
        "sha256d_evaluations": 0,
        "compression_calls": 0,
        "round_steps": 0,
        "candidates": 0,
        "peak_table_entries": 0,
    }
    unsolved = {"answer": None, "metrics": metrics}
    if type(budget) is not int or budget < 2:
        return unsolved
    if not isinstance(challenge, dict) or challenge.get("track") != "sha256d-collision":
        return unsolved
    parameters = challenge.get("parameters")
    if not isinstance(parameters, dict):
        return unsolved
    inner = parameters.get("inner_rounds")
    outer = parameters.get("outer_rounds")
    if type(inner) is not int or not 1 <= inner <= 7:
        return unsolved
    if type(outer) is not int or not 1 <= outer <= 64:
        return unsolved

    answer = {"left_hex": bytes(32).hex(), "right_hex": (bytes(31) + b"\x01").hex()}
    # The verifier also binds the challenge ID, dimensions, domain, salt, and
    # round counts. Only a successfully verified construction is reported.
    if not verify(challenge, answer):
        return unsolved
    metrics.update({
        "sha256d_evaluations": 2,
        "compression_calls": 4,
        "round_steps": 2 * (inner + outer),
        "candidates": 2,
    })
    return {"answer": answer, "metrics": metrics}


def main() -> None:
    request = json.load(sys.stdin)
    if not isinstance(request, dict) or request.get("protocol_version") != PROTOCOL_VERSION:
        raise ValueError("Unsupported solver protocol")
    started = time.perf_counter()
    response = solve(request.get("challenge"), request.get("budget"))
    response["metrics"]["solver_seconds"] = time.perf_counter() - started
    print(json.dumps(response, allow_nan=False))


if __name__ == "__main__":
    main()
