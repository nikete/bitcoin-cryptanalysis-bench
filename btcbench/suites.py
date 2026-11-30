"""Fresh challenge suites; reproducibility comes from saved inputs, not witness seeds."""
from __future__ import annotations

from datetime import datetime, timezone

from .protocol import SUITE_SCHEMA, digest, generate


def cells(preset: str) -> list[tuple[str, int, dict]]:
    if preset not in ("smoke", "starter", "scaling"):
        raise ValueError("Unknown suite preset")
    small = preset == "smoke"
    large = preset == "scaling"
    result = []
    for bits in ([8, 12] if small else [8, 12, 16, 20]):
        result.append(("ecdlp-toy", bits, {}))
    for track in ("ecdlp-interval", "ecdsa-nonce-leak"):
        for bits in ([8] if small else ([8, 12, 16, 20, 24] if large else [8, 12, 16])):
            result.append((track, bits, {}))
    result.append(("ecdsa-nonce-reuse", 1, {}))
    for track in ("sha256d-preimage", "sha256d-second-preimage", "sha256d-pow"):
        for bits in ([8] if small else ([8, 12, 16, 20] if large else [8, 12, 16])):
            result.append((track, bits, {}))
    for bits in ([12] if small else ([12, 16, 20, 24, 28] if large else [12, 16, 20])):
        result.append(("sha256d-collision", bits, {}))
    rounds = [(16, 64), (64, 16)] if small else [
        (16, 64), (32, 64), (64, 16), (64, 32), (16, 16), (32, 32)
    ]
    for inner, outer in rounds:
        options = {"inner_rounds": inner, "outer_rounds": outer}
        result.append(("sha256d-preimage", 6 if small else 8, options))
        result.append(("sha256d-collision", 12 if small else 16, options))
    return result


def make_suite(preset: str = "smoke", repeats: int = 3) -> dict:
    # The smallest toy group has only 138 eligible nonidentity targets. Sample
    # without replacement so every trial has a distinct, replayable case ID.
    if type(repeats) is not int or not 1 <= repeats <= 138:
        raise ValueError("Repeats must be between 1 and 138 (smallest toy target space)")
    challenges, seen = [], set()
    for track, bits, options in cells(preset):
        for _ in range(repeats):
            challenge = generate(track, bits, **options)
            while challenge["case_id"] in seen:
                challenge = generate(track, bits, **options)
            seen.add(challenge["case_id"])
            challenges.append(challenge)
    return {
        "schema": SUITE_SCHEMA,
        "name": preset,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "repeats": repeats,
        "generation": "Fresh OS entropy; distinct public cases sampled without replacement; hidden generation witnesses discarded. Public instances are replayable.",
        "cases": challenges,
        "suite_id": digest(challenges),
    }
