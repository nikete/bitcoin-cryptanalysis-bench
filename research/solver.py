#!/usr/bin/env python3
"""Editable autoresearch incumbent: the strongest applicable reference method.

Run from the checkout (or install btcbench) and send one protocol-v1 request on
stdin. The research controller freezes this file before evaluating fresh cases.
Only edit the solver; the challenge generator and verifier stay independent.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys
import time

# Also works when the controller has copied this single file into its archive.
for _root in (Path.cwd(), *Path(__file__).resolve().parents):
    if (_root / "btcbench" / "protocol.py").is_file():
        sys.path.insert(0, str(_root))
        break

from btcbench.protocol import PROTOCOL_VERSION, solve as reference_solve


BASELINES = {
    "ecdlp-toy": "bsgs",
    "ecdlp-interval": "bsgs",
    "ecdsa-nonce-leak": "bsgs",
    "ecdsa-nonce-reuse": "nonce-reuse",
    "sha256d-preimage": "enumerate",
    "sha256d-second-preimage": "enumerate",
    "sha256d-collision": "birthday",
    "sha256d-pow": "enumerate",
}


def solve(challenge: dict, budget: int) -> dict:
    algorithm = BASELINES.get(challenge.get("track"))
    if algorithm is None:
        return {"answer": None, "metrics": {"unsupported": True, "steps": 0}}
    response = reference_solve(challenge, algorithm, budget)
    response["metrics"]["algorithm"] = algorithm
    return response


def main() -> None:
    request = json.load(sys.stdin)
    if type(request.get("protocol_version")) is not int or request["protocol_version"] != PROTOCOL_VERSION:
        raise ValueError("unsupported solver protocol")
    started = time.perf_counter()
    response = solve(request["challenge"], request["budget"])
    response["metrics"]["solver_seconds"] = time.perf_counter() - started
    print(json.dumps(response, allow_nan=False))


if __name__ == "__main__":
    main()
