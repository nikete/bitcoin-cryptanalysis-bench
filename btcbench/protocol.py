"""Versioned public challenge format and independent verification dispatch."""
from __future__ import annotations

import hashlib
import json
from typing import Any

CHALLENGE_SCHEMA = "btcbench-challenge-v1"
SUITE_SCHEMA = "btcbench-suite-v1"
RESULT_SCHEMA = "btcbench-results-v1"
PROTOCOL_VERSION = 1

ALGORITHMS = {
    "ecdlp-toy": ("brute-force", "bsgs", "pollard-rho"),
    "ecdlp-interval": ("brute-force", "bsgs"),
    "ecdsa-nonce-leak": ("brute-force", "bsgs"),
    "ecdsa-nonce-reuse": ("nonce-reuse",),
    "sha256d-preimage": ("enumerate",),
    "sha256d-second-preimage": ("enumerate",),
    "sha256d-collision": ("birthday",),
    "sha256d-pow": ("enumerate",),
}


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def module_for(track: str):
    if track not in ALGORITHMS:
        raise ValueError(f"Unknown track: {track}")
    if track.startswith("sha256d-"):
        from . import hashes
        return hashes
    from . import ecc
    return ecc


def seal_challenge(challenge: dict) -> dict:
    public = {"schema": CHALLENGE_SCHEMA, **challenge}
    public.pop("case_id", None)
    return {**public, "case_id": digest(public)}


def validate_challenge(challenge: dict) -> None:
    if not isinstance(challenge, dict) or challenge.get("schema") != CHALLENGE_SCHEMA:
        raise ValueError("Unsupported challenge schema")
    if challenge.get("track") not in ALGORITHMS:
        raise ValueError("Unknown challenge track")
    if not isinstance(challenge.get("parameters"), dict) or not isinstance(challenge.get("instance"), dict):
        raise ValueError("Challenge needs parameters and instance objects")
    original = {k: v for k, v in challenge.items() if k != "case_id"}
    if challenge.get("case_id") != digest(original):
        raise ValueError("Challenge content does not match its case_id")


def generate(track: str, bits: int, **options) -> dict:
    return seal_challenge(module_for(track).generate(track, bits, **options))


def verify(challenge: dict, answer: Any) -> bool:
    try:
        validate_challenge(challenge)
        if not isinstance(answer, dict):
            return False
        return bool(module_for(challenge["track"]).verify(challenge, answer))
    except (ValueError, TypeError, KeyError, OverflowError, ArithmeticError):
        return False


def solve(challenge: dict, algorithm: str, budget: int) -> dict:
    validate_challenge(challenge)
    if algorithm not in ALGORITHMS[challenge["track"]]:
        raise ValueError(f"Algorithm {algorithm!r} is not available for {challenge['track']}")
    if type(budget) is not int or budget < 1:
        raise ValueError("Budget must be a positive integer")
    return module_for(challenge["track"]).solve(challenge, algorithm, budget)


def validate_suite(suite: dict) -> None:
    if not isinstance(suite, dict) or suite.get("schema") != SUITE_SCHEMA:
        raise ValueError("Unsupported suite schema")
    cases = suite.get("cases")
    if not isinstance(cases, list) or not cases:
        raise ValueError("A suite must contain at least one case")
    seen = set()
    for case in cases:
        validate_challenge(case)
        if case["case_id"] in seen:
            raise ValueError("Duplicate case_id in suite")
        seen.add(case["case_id"])
    if suite.get("suite_id") != digest(cases):
        raise ValueError("Suite content does not match its suite_id")
