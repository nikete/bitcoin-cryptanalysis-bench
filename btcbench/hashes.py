"""Exact SHA-256d and deliberately weakened, synthetic search problems.

The inner digest is always the full 32 bytes. ``bits`` truncates only the
comparison on the final digest (or relaxes the PoW target). A reduced-round
hash uses the standard IV, padding, schedule, first r rounds, and feed-forward
for EVERY block. It is a different function from SHA-256, not faster SHA-256.

This module has no dependency beyond Python's standard library. At 64 rounds
hashlib supplies the fast path; sha256_reference remains available for checks.
"""

from __future__ import annotations

import hashlib
import secrets
from typing import Any


MASK32 = (1 << 32) - 1
IV = (
    0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A,
    0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19,
)
K = (
    0x428A2F98, 0x71374491, 0xB5C0FBCF, 0xE9B5DBA5,
    0x3956C25B, 0x59F111F1, 0x923F82A4, 0xAB1C5ED5,
    0xD807AA98, 0x12835B01, 0x243185BE, 0x550C7DC3,
    0x72BE5D74, 0x80DEB1FE, 0x9BDC06A7, 0xC19BF174,
    0xE49B69C1, 0xEFBE4786, 0x0FC19DC6, 0x240CA1CC,
    0x2DE92C6F, 0x4A7484AA, 0x5CB0A9DC, 0x76F988DA,
    0x983E5152, 0xA831C66D, 0xB00327C8, 0xBF597FC7,
    0xC6E00BF3, 0xD5A79147, 0x06CA6351, 0x14292967,
    0x27B70A85, 0x2E1B2138, 0x4D2C6DFC, 0x53380D13,
    0x650A7354, 0x766A0ABB, 0x81C2C92E, 0x92722C85,
    0xA2BFE8A1, 0xA81A664B, 0xC24B8B70, 0xC76C51A3,
    0xD192E819, 0xD6990624, 0xF40E3585, 0x106AA070,
    0x19A4C116, 0x1E376C08, 0x2748774C, 0x34B0BCB5,
    0x391C0CB3, 0x4ED8AA4A, 0x5B9CCA4F, 0x682E6FF3,
    0x748F82EE, 0x78A5636F, 0x84C87814, 0x8CC70208,
    0x90BEFFFA, 0xA4506CEB, 0xBEF9A3F7, 0xC67178F2,
)

# 32-byte payload + 16-byte salt + 7-byte domain fits one padded block.
# Payload comes first so early-round experiments can affect early words.
DOMAIN = b"BTCBv1!"
PAYLOAD_BYTES = 32
SALT_BYTES = 16
TRACKS = (
    "sha256d-preimage", "sha256d-second-preimage",
    "sha256d-collision", "sha256d-pow",
)
ALGORITHMS = {
    "sha256d-preimage": ("enumerate",),
    "sha256d-second-preimage": ("enumerate",),
    "sha256d-collision": ("birthday",),
    "sha256d-pow": ("enumerate",),
}


def _integer(value: Any, name: str, lower: int, upper: int) -> int:
    if type(value) is not int or not lower <= value <= upper:
        raise ValueError(f"{name} must be an integer in [{lower}, {upper}]")
    return value


def _rounds(rounds: int) -> int:
    return _integer(rounds, "rounds", 1, 64)


def _rotr(x: int, amount: int) -> int:
    return ((x >> amount) | (x << (32 - amount))) & MASK32


def compression_blocks(message_bytes: int) -> int:
    """Number of SHA-256 compressions, including length and padding blocks."""
    _integer(message_bytes, "message_bytes", 0, (1 << 61) - 1)
    return (message_bytes + 9 + 63) // 64


def compress(
    block: bytes, state: tuple[int, ...] = IV, rounds: int = 64,
) -> tuple[int, ...]:
    """Compress one 64-byte block, with feed-forward, for white-box experiments.

    An explicit state is useful for multi-block chaining and constraint models.
    Challenge hashing always starts at the standard IV; exposing this helper
    does not create a free-start or chosen-IV leaderboard track.
    """
    _rounds(rounds)
    if not isinstance(block, bytes) or len(block) != 64:
        raise ValueError("compression block must contain 64 bytes")
    if not isinstance(state, tuple) or len(state) != 8:
        raise ValueError("compression state must contain 8 words")
    for word in state:
        _integer(word, "state word", 0, MASK32)
    words = [int.from_bytes(block[i:i + 4], "big") for i in range(0, 64, 4)]
    for i in range(16, rounds):
        v, w = words[i - 15], words[i - 2]
        s0 = _rotr(v, 7) ^ _rotr(v, 18) ^ (v >> 3)
        s1 = _rotr(w, 17) ^ _rotr(w, 19) ^ (w >> 10)
        words.append((words[i - 16] + s0 + words[i - 7] + s1) & MASK32)
    a, b, c, d, e, f, g, h = state
    for i in range(rounds):
        big1 = _rotr(e, 6) ^ _rotr(e, 11) ^ _rotr(e, 25)
        choose = (e & f) ^ ((~e) & g)
        tmp1 = (h + big1 + choose + K[i] + words[i]) & MASK32
        big0 = _rotr(a, 2) ^ _rotr(a, 13) ^ _rotr(a, 22)
        majority = (a & b) ^ (a & c) ^ (b & c)
        tmp2 = (big0 + majority) & MASK32
        a, b, c, d, e, f, g, h = (
            (tmp1 + tmp2) & MASK32, a, b, c,
            (d + tmp1) & MASK32, e, f, g,
        )
    return tuple((x + y) & MASK32 for x, y in zip(state, (a, b, c, d, e, f, g, h)))


def sha256_reference(message: bytes, rounds: int = 64) -> bytes:
    """FIPS 180-4 SHA-256, optionally keeping only the first ``rounds`` steps."""
    _rounds(rounds)
    if not isinstance(message, bytes):
        raise TypeError("message must be bytes")
    if len(message) >= 1 << 61:
        raise ValueError("SHA-256 messages must be shorter than 2**64 bits")
    padded = message + b"\x80"
    padded += b"\x00" * ((56 - len(padded) % 64) % 64)
    padded += (len(message) * 8).to_bytes(8, "big")
    state = IV
    for offset in range(0, len(padded), 64):
        state = compress(padded[offset:offset + 64], state, rounds)
    return b"".join(word.to_bytes(4, "big") for word in state)


def sha256(message: bytes, rounds: int = 64, *, reference: bool = False) -> bytes:
    _rounds(rounds)
    if not isinstance(message, bytes):
        raise TypeError("message must be bytes")
    if rounds == 64 and not reference:
        return hashlib.sha256(message).digest()
    return sha256_reference(message, rounds)


def sha256d(
    message: bytes, inner_rounds: int = 64, outer_rounds: int = 64,
    *, reference: bool = False,
) -> bytes:
    """Hash all 32 bytes of the inner digest; never truncate between hashes."""
    return sha256(
        sha256(message, inner_rounds, reference=reference),
        outer_rounds, reference=reference,
    )


def prefix_bits(digest: bytes, bits: int) -> int:
    _integer(bits, "bits", 1, 256)
    if not isinstance(digest, bytes) or len(digest) != 32:
        raise ValueError("digest must contain 32 bytes")
    return int.from_bytes(digest, "big") >> (256 - bits)


def _hex_bytes(value: Any, size: int, name: str) -> bytes:
    if not isinstance(value, str) or len(value) != size * 2:
        raise ValueError(f"{name} must be {size} bytes of hex")
    try:
        decoded = bytes.fromhex(value)
    except ValueError as exc:
        raise ValueError(f"invalid {name}") from exc
    if len(decoded) != size:
        raise ValueError(f"invalid {name}")
    return decoded


def _target_hex(prefix: int, bits: int) -> str:
    # Right-aligned integer, not a partial digest with an ambiguous last nibble.
    return prefix.to_bytes((bits + 7) // 8, "big").hex()


def generate(track: str, bits: int, **options: Any) -> dict[str, Any]:
    """Create a fresh public problem without publishing its generation seed.

    Preimage targets are planted using an undisclosed, independently random
    payload. This guarantees reachability for early-round functions. It does
    NOT make their output distribution uniform. The first-repeat collision
    and generic 2**bits search heuristics need not hold for reduced rounds.
    """
    if track not in TRACKS:
        raise ValueError(f"unknown hash track: {track}")
    _integer(bits, "bits", 1, 256)
    unknown = set(options) - {"inner_rounds", "outer_rounds"}
    if unknown:
        raise ValueError(f"unknown hash options: {sorted(unknown)}")
    inner = _rounds(options.get("inner_rounds", 64))
    outer = _rounds(options.get("outer_rounds", 64))
    parameters: dict[str, Any] = {"bits": bits, "inner_rounds": inner, "outer_rounds": outer}
    if track == "sha256d-pow":
        parameters.update({
            "header_bytes": 80,
            "nonce_bytes": 4,
            "digest_integer_order": "little",
            "target_hex": ((1 << (256 - bits)) - 1).to_bytes(32, "big").hex(),
        })
        # Synthetic bytes only. These are not a valid Bitcoin block template.
        instance = {"header_prefix_hex": secrets.token_bytes(76).hex()}
    else:
        parameters.update({
            "payload_bytes": PAYLOAD_BYTES,
            "salt_bytes": SALT_BYTES,
            "domain_hex": DOMAIN.hex(),
            "construction": "payload || salt || domain",
            "comparison": "most-significant-bits-of-raw-digest",
        })
        salt = secrets.token_bytes(SALT_BYTES)
        instance = {"salt_hex": salt.hex()}
        if track in ("sha256d-preimage", "sha256d-second-preimage"):
            hidden = secrets.token_bytes(PAYLOAD_BYTES)
            target = prefix_bits(sha256d(hidden + salt + DOMAIN, inner, outer), bits)
            instance["target_hex"] = _target_hex(target, bits)
            if track == "sha256d-preimage":
                parameters["target_generation"] = "fresh-secret-planted-payload"
            else:
                instance["reference_hex"] = hidden.hex()
    return {"track": track, "parameters": parameters, "instance": instance}


def _parse(challenge: Any) -> tuple[str, int, int, int, dict[str, Any]]:
    if not isinstance(challenge, dict):
        raise ValueError("challenge must be an object")
    track = challenge.get("track")
    if not isinstance(track, str) or track not in TRACKS:
        raise ValueError("unknown hash track")
    p = challenge.get("parameters")
    instance = challenge.get("instance")
    if not isinstance(p, dict) or not isinstance(instance, dict):
        raise ValueError("parameters and instance must be objects")
    bits = _integer(p.get("bits"), "bits", 1, 256)
    inner = _rounds(p.get("inner_rounds"))
    outer = _rounds(p.get("outer_rounds"))
    parsed: dict[str, Any] = {}
    if track == "sha256d-pow":
        if p.get("header_bytes") != 80 or p.get("nonce_bytes") != 4:
            raise ValueError("PoW requires an 80-byte header and a 4-byte nonce")
        if p.get("digest_integer_order") != "little":
            raise ValueError("PoW digest integer order must be little-endian")
        parsed["prefix"] = _hex_bytes(instance.get("header_prefix_hex"), 76, "header prefix")
        parsed["target"] = int.from_bytes(_hex_bytes(p.get("target_hex"), 32, "target"), "big")
        if parsed["target"] != (1 << (256 - bits)) - 1:
            raise ValueError("target is inconsistent with bits")
    else:
        if p.get("payload_bytes") != PAYLOAD_BYTES or p.get("salt_bytes") != SALT_BYTES:
            raise ValueError("unexpected message dimensions")
        if p.get("domain_hex") != DOMAIN.hex() or p.get("construction") != "payload || salt || domain":
            raise ValueError("unexpected domain construction")
        if p.get("comparison") != "most-significant-bits-of-raw-digest":
            raise ValueError("unexpected digest comparison")
        parsed["salt"] = _hex_bytes(instance.get("salt_hex"), SALT_BYTES, "salt")
        if track in ("sha256d-preimage", "sha256d-second-preimage"):
            parsed["target"] = int.from_bytes(
                _hex_bytes(instance.get("target_hex"), (bits + 7) // 8, "target"), "big"
            )
            if parsed["target"] >= 1 << bits:
                raise ValueError("target exceeds declared prefix width")
        if track == "sha256d-preimage" and p.get("target_generation") != "fresh-secret-planted-payload":
            raise ValueError("unexpected preimage target-generation mode")
        if track == "sha256d-second-preimage":
            parsed["reference"] = _hex_bytes(instance.get("reference_hex"), PAYLOAD_BYTES, "reference")
    return track, bits, inner, outer, parsed


def verify(challenge: Any, answer: Any) -> bool:
    """Validate a witness independently; malformed submissions return False."""
    try:
        track, bits, inner, outer, instance = _parse(challenge)
        if not isinstance(answer, dict):
            return False
        if track == "sha256d-pow":
            nonce = _integer(answer.get("nonce"), "nonce", 0, (1 << 32) - 1)
            digest = sha256d(instance["prefix"] + nonce.to_bytes(4, "little"), inner, outer)
            return int.from_bytes(digest, "little") <= instance["target"]
        suffix = instance["salt"] + DOMAIN
        if track == "sha256d-collision":
            left = _hex_bytes(answer.get("left_hex"), PAYLOAD_BYTES, "left payload")
            right = _hex_bytes(answer.get("right_hex"), PAYLOAD_BYTES, "right payload")
            return left != right and (
                prefix_bits(sha256d(left + suffix, inner, outer), bits)
                == prefix_bits(sha256d(right + suffix, inner, outer), bits)
            )
        payload = _hex_bytes(answer.get("payload_hex"), PAYLOAD_BYTES, "payload")
        if track == "sha256d-second-preimage":
            if payload == instance["reference"]:
                return False
            if prefix_bits(sha256d(instance["reference"] + suffix, inner, outer), bits) != instance["target"]:
                return False
        return prefix_bits(sha256d(payload + suffix, inner, outer), bits) == instance["target"]
    except (ValueError, TypeError, KeyError, OverflowError):
        return False


def solve(challenge: dict[str, Any], algorithm: str, budget: int) -> dict[str, Any]:
    """Transparent reference search; ``budget`` limits hash evaluations.

    These are cooperative, self-reported operation counts. The outer runner
    must enforce elapsed time and memory for untrusted solvers. Counts include
    the reference hash in second-preimage setup and exclude final verification.
    """
    track, bits, inner, outer, instance = _parse(challenge)
    if algorithm not in ALGORITHMS[track]:
        raise ValueError(f"{algorithm!r} is not a baseline for {track}")
    _integer(budget, "budget", 0, (1 << 63) - 1)
    metrics = {
        "sha256d_evaluations": 0,
        "compression_calls": 0,
        "round_steps": 0,
        "candidates": 0,
        "peak_table_entries": 0,
    }
    answer = None
    message_length = 80 if track == "sha256d-pow" else PAYLOAD_BYTES + SALT_BYTES + len(DOMAIN)
    inner_blocks = compression_blocks(message_length)

    def evaluate(message: bytes) -> bytes:
        if metrics["sha256d_evaluations"] >= budget:
            raise RuntimeError("internal evaluation budget error")
        metrics["sha256d_evaluations"] += 1
        metrics["compression_calls"] += inner_blocks + 1
        metrics["round_steps"] += inner_blocks * inner + outer
        return sha256d(message, inner, outer)

    if track == "sha256d-pow":
        for nonce in range(min(budget, 1 << 32)):
            metrics["candidates"] += 1
            digest = evaluate(instance["prefix"] + nonce.to_bytes(4, "little"))
            if int.from_bytes(digest, "little") <= instance["target"]:
                answer = {"nonce": nonce}
                break
    else:
        suffix = instance["salt"] + DOMAIN
        if track == "sha256d-second-preimage" and budget:
            if prefix_bits(evaluate(instance["reference"] + suffix), bits) != instance["target"]:
                raise ValueError("second-preimage target disagrees with reference")
        remaining = budget - metrics["sha256d_evaluations"]
        table: dict[int, int] = {}
        candidate = 0
        for _ in range(remaining):
            payload = candidate.to_bytes(PAYLOAD_BYTES, "little")
            # The supplied reference is not a valid second-preimage candidate.
            if track == "sha256d-second-preimage" and payload == instance["reference"]:
                candidate += 1
                payload = candidate.to_bytes(PAYLOAD_BYTES, "little")
            metrics["candidates"] += 1
            digest_prefix = prefix_bits(evaluate(payload + suffix), bits)
            if track == "sha256d-collision":
                previous = table.get(digest_prefix)
                if previous is not None:
                    answer = {
                        "left_hex": previous.to_bytes(PAYLOAD_BYTES, "little").hex(),
                        "right_hex": payload.hex(),
                    }
                    break
                table[digest_prefix] = candidate
                metrics["peak_table_entries"] = len(table)
            elif digest_prefix == instance["target"]:
                answer = {"payload_hex": payload.hex()}
                break
            candidate += 1
    return {"answer": answer, "metrics": metrics}
