"""Synthetic elliptic-curve cryptanalysis benchmarks (not production crypto).

Toy curves preserve y^2=x^3+7 and have ordinary, prime-order groups. They do
not inherit secp256k1's security. Interval instances keep the real curve but
restrict scalar entropy. Nonce tracks deliberately weaken a synthetic signer;
they are implementation-failure controls, not attacks on sound ECDSA.

All challenge secrets use secrets, never a public reproducibility seed. Public
instances plus submitted answers suffice for replay and independent checking.
The operation meter charges all solver setup and solver-side checks. Input
validation, instance generation, and the independent verifier are excluded.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import math
import secrets
from typing import Any

Point = tuple[int, int] | None


@dataclass(frozen=True)
class Curve:
    name: str
    p: int
    a: int
    b: int
    n: int
    g: tuple[int, int]
    cofactor: int = 1


SECP256K1 = Curve(
    "secp256k1",
    0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F,
    0,
    7,
    0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141,
    (
        0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
        0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8,
    ),
)

# Exact cardinality is n for each preset, checked by audit_curve()/tests.
# p == 1 mod 3 excludes supersingular j=0 curves. n != p excludes anomalous
# curves. No preset has embedding degree <= 16. Small-field structure remains
# observable and is a legitimate subject of this explicitly separate track.
TOY_CURVES = {
    8: Curve("toy-j0-8", 163, 0, 7, 139, (2, 34)),
    10: Curve("toy-j0-10", 577, 0, 7, 613, (1, 68)),
    12: Curve("toy-j0-12", 2089, 0, 7, 2143, (1, 777)),
    14: Curve("toy-j0-14", 8209, 0, 7, 8293, (1, 2706)),
    16: Curve("toy-j0-16", 33343, 0, 7, 33151, (1, 15860)),
    18: Curve("toy-j0-18", 131371, 0, 7, 131893, (3, 59788)),
    20: Curve("toy-j0-20", 526069, 0, 7, 527203, (2, 139685)),
}
TOY_BITS = tuple(TOY_CURVES)
TRACKS = ("ecdlp-toy", "ecdlp-interval", "ecdsa-nonce-leak", "ecdsa-nonce-reuse")
ALGORITHMS = {
    "ecdlp-toy": ("brute-force", "bsgs", "pollard-rho"),
    "ecdlp-interval": ("brute-force", "bsgs"),
    "ecdsa-nonce-leak": ("brute-force", "bsgs"),
    "ecdsa-nonce-reuse": ("nonce-reuse",),
}


class BudgetExceeded(RuntimeError):
    """The cooperative reference-solver group-operation budget was used up."""


class Meter:
    """Count attempted group additions (including doublings/identity inputs).

    steps == group_additions is the cooperative budget unit. Field inversions
    and scalar inversions are reported separately; scalar_multiplications is
    informational and its constituent additions are already charged. This is
    an operation model, not a claim of constant wall-clock cost per operation.
    """

    def __init__(self, budget: int):
        if type(budget) is not int or budget < 0:
            raise ValueError("budget must be a non-negative integer")
        self.budget = budget
        self.data: dict[str, int | bool | str] = {
            "steps": 0,
            "group_additions": 0,
            "field_inversions": 0,
            "scalar_inversions": 0,
            "scalar_multiplications": 0,
            "group_negations": 0,
            "table_entries_peak": 0,
            "restarts": 0,
            "randomness_hashes": 0,
            "budget_exhausted": False,
        }

    def add(self) -> None:
        if self.data["steps"] >= self.budget:
            self.data["budget_exhausted"] = True
            raise BudgetExceeded
        self.data["steps"] += 1
        self.data["group_additions"] += 1


def _integer(x: Any, lower: int, upper: int) -> bool:
    return type(x) is int and lower <= x < upper


def on_curve(curve: Curve, point: Point) -> bool:
    if point is None:
        return True
    if not isinstance(point, (tuple, list)) or len(point) != 2:
        return False
    x, y = point
    return (
        _integer(x, 0, curve.p)
        and _integer(y, 0, curve.p)
        and (y * y - x * x * x - curve.a * x - curve.b) % curve.p == 0
    )


def add(curve: Curve, left: Point, right: Point, meter: Meter | None = None) -> Point:
    """Affine group operation. Inputs are assumed validated points."""
    if meter is not None:
        meter.add()
    if left is None:
        return right
    if right is None:
        return left
    x1, y1 = left
    x2, y2 = right
    if x1 == x2 and (y1 + y2) % curve.p == 0:
        return None
    if meter is not None:
        meter.data["field_inversions"] += 1
    if x1 == x2:
        slope = (3 * x1 * x1 + curve.a) * pow(2 * y1, -1, curve.p) % curve.p
    else:
        slope = (y2 - y1) * pow((x2 - x1) % curve.p, -1, curve.p) % curve.p
    x3 = (slope * slope - x1 - x2) % curve.p
    return x3, (slope * (x1 - x3) - y1) % curve.p


def neg(curve: Curve, point: Point, meter: Meter | None = None) -> Point:
    if meter is not None:
        meter.data["group_negations"] += 1
    return None if point is None else (point[0], -point[1] % curve.p)


def mul(curve: Curve, scalar: int, point: Point, meter: Meter | None = None) -> Point:
    """Double-and-add; intentionally does not reduce scalar modulo n."""
    if type(scalar) is not int or scalar < 0:
        raise ValueError("scalar must be a non-negative integer")
    if meter is not None:
        meter.data["scalar_multiplications"] += 1
    result = None
    while scalar:
        if scalar & 1:
            result = add(curve, result, point, meter)
        scalar >>= 1
        if scalar:
            point = add(curve, point, point, meter)
    return result


def _prime(n: int) -> bool:
    """Deterministic Miller-Rabin for integers below 2^64 (toy audits only)."""
    if type(n) is not int or not 2 <= n < 2**64:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % p == 0:
            return n == p
    odd, twos = n - 1, 0
    while odd % 2 == 0:
        odd //= 2
        twos += 1
    for base in (2, 325, 9375, 28178, 450775, 9780504, 1795265022):
        if base % n == 0:
            continue
        x = pow(base, odd, n)
        if x in (1, n - 1):
            continue
        for _ in range(twos - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def audit_curve(curve: Curve) -> dict[str, Any]:
    """Independently count all points for a small preset (O(p), capped at 2^21).

    This explicit, reproducible certificate check prevents a smooth-order,
    supersingular or anomalous curve from silently entering the normal track.
    It is not a certificate of general cryptographic hardness.
    """
    if not 3 < curve.p < 2**21:
        raise ValueError("exact toy cardinality audit requires 3 < p < 2^21")
    squares = bytearray(curve.p)
    for y in range(1, (curve.p + 1) // 2):
        squares[y * y % curve.p] = 1
    cardinality = 1
    for x in range(curve.p):
        value = (x * x % curve.p * x + curve.a * x + curve.b) % curve.p
        cardinality += 1 if value == 0 else 2 if squares[value] else 0
    checks = {
        "prime_field": _prime(curve.p),
        "nonsingular": (4 * curve.a**3 + 27 * curve.b**2) % curve.p != 0,
        "prime_subgroup_order": _prime(curve.n),
        "cardinality_matches": cardinality == curve.n * curve.cofactor,
        "generator_nonzero": curve.g is not None,
        "generator_on_curve": on_curve(curve, curve.g),
        "generator_order": mul(curve, curve.n, curve.g) is None,
        "ordinary_j0": curve.a == 0 and curve.b == 7 and curve.p % 3 == 1,
        "nonanomalous": cardinality != curve.p,
        "embedding_degree_gt_16": all(pow(curve.p, k, curve.n) != 1 for k in range(1, 17)),
    }
    return {"curve": curve.name, "cardinality": cardinality, "checks": checks, "valid": all(checks.values())}


def _toy_parameters(bits: int) -> dict[str, Any]:
    c = TOY_CURVES[bits]
    return {
        "curve": c.name, "bits": bits, "p": c.p, "a": c.a, "b": c.b,
        "order": c.n, "cofactor": c.cofactor, "generator": list(c.g),
    }


def generate(track: str, bits: int, **options: Any) -> dict[str, Any]:
    """Generate a fresh challenge and discard the secret witness.

    No seed is accepted: a published seed for a planted DLP secret would make
    the challenge vacuous. Replay uses the resulting public challenge JSON.
    """
    if options:
        raise ValueError(f"unknown ECC generation options: {', '.join(sorted(options))}")
    if type(bits) is not int:
        raise ValueError("bits must be an integer")
    if track == "ecdlp-toy":
        if bits not in TOY_CURVES:
            raise ValueError(f"toy subgroup bits must be one of {TOY_BITS}")
        curve = TOY_CURVES[bits]
        scalar = 1 + secrets.randbelow(curve.n - 1)
        point = mul(curve, scalar, curve.g)
        return {"track": track, "parameters": _toy_parameters(bits), "instance": {"public_key": list(point)}}
    if track not in TRACKS:
        raise ValueError(f"unknown ECC track: {track}")
    if track != "ecdsa-nonce-reuse" and not 1 <= bits <= 64:
        raise ValueError("interval/nonce bits must be between 1 and 64")
    curve = SECP256K1
    if track == "ecdlp-interval":
        width = 1 << bits
        lower = 1 + secrets.randbelow(curve.n - width)
        scalar = lower + secrets.randbelow(width)
        point = mul(curve, scalar, curve.g)
        return {
            "track": track,
            "parameters": {"curve": curve.name, "bits": bits, "interval_width": width},
            "instance": {"public_key": list(point), "lower": lower, "upper": lower + width},
        }
    private = 1 + secrets.randbelow(curve.n - 1)
    public = mul(curve, private, curve.g)
    while True:
        if track == "ecdsa-nonce-leak":
            width = 1 << bits
            high = 1 + secrets.randbelow((curve.n - 1) // width - 1)
            nonce = (high << bits) + secrets.randbelow(width)
        else:
            nonce = 1 + secrets.randbelow(curve.n - 1)
        r = mul(curve, nonce, curve.g)[0] % curve.n
        if r:
            break
    nonce_inv = pow(nonce, -1, curve.n)
    while True:
        z = secrets.randbelow(curve.n)
        s = (z + r * private) * nonce_inv % curve.n
        if s:
            break
    if track == "ecdsa-nonce-leak":
        return {
            "track": track,
            "parameters": {"curve": curve.name, "bits": bits, "leak": "nonce-high-bits", "signature_normalization": "raw"},
            "instance": {"public_key": list(public), "message_hash": z, "r": r, "s": s, "nonce_high": high},
        }
    while True:
        z2 = secrets.randbelow(curve.n)
        s2 = (z2 + r * private) * nonce_inv % curve.n
        if z2 != z and s2:
            break
    return {
        "track": track,
        "parameters": {"curve": curve.name, "bits": 256, "control": "reused-nonce", "signature_normalization": "raw"},
        "instance": {"public_key": list(public), "r": r, "signatures": [{"message_hash": z, "s": s}, {"message_hash": z2, "s": s2}]},
    }


def _point(value: Any, curve: Curve) -> tuple[int, int]:
    if value is None or not on_curve(curve, value):
        raise ValueError("invalid public point")
    return tuple(value)


def _parse(challenge: dict[str, Any]) -> tuple[str, Curve, dict[str, Any], dict[str, Any], tuple[int, int]]:
    if not isinstance(challenge, dict):
        raise ValueError("challenge must be an object")
    track = challenge["track"]
    params, inst = challenge["parameters"], challenge["instance"]
    if not isinstance(params, dict) or not isinstance(inst, dict):
        raise ValueError("parameters and instance must be objects")
    bits = params["bits"]
    if type(bits) is not int:
        raise ValueError("invalid bits")
    if track == "ecdlp-toy":
        if bits not in TOY_CURVES or params != _toy_parameters(bits):
            raise ValueError("unrecognized toy curve parameters")
        curve = TOY_CURVES[bits]
    elif track in TRACKS:
        curve = SECP256K1
        if params.get("curve") != curve.name:
            raise ValueError("unexpected curve")
        if track == "ecdsa-nonce-reuse":
            if bits != 256 or params.get("control") != "reused-nonce":
                raise ValueError("invalid positive-control parameters")
        elif not 1 <= bits <= 64:
            raise ValueError("invalid interval entropy")
    else:
        raise ValueError("unknown track")
    public = _point(inst["public_key"], curve)
    if track == "ecdlp-interval":
        lo, hi = inst["lower"], inst["upper"]
        if not _integer(lo, 1, curve.n) or not _integer(hi, lo + 1, curve.n + 1):
            raise ValueError("invalid interval bounds")
        if hi - lo != 1 << bits or params.get("interval_width") != 1 << bits:
            raise ValueError("interval width does not match bits")
    if track in ("ecdsa-nonce-leak", "ecdsa-nonce-reuse"):
        if params.get("signature_normalization") != "raw" or not _integer(inst["r"], 1, curve.n):
            raise ValueError("invalid signature parameters")
        if track == "ecdsa-nonce-leak":
            if params.get("leak") != "nonce-high-bits":
                raise ValueError("invalid leakage mode")
            if not _integer(inst["message_hash"], 0, curve.n) or not _integer(inst["s"], 1, curve.n):
                raise ValueError("invalid signature")
            high = inst["nonce_high"]
            if not _integer(high, 1, (curve.n - 1) // (1 << bits)):
                raise ValueError("invalid nonce prefix")
        else:
            signatures = inst["signatures"]
            if not isinstance(signatures, list) or len(signatures) != 2:
                raise ValueError("expected two signatures")
            for sig in signatures:
                if not isinstance(sig, dict) or not _integer(sig["message_hash"], 0, curve.n) or not _integer(sig["s"], 1, curve.n):
                    raise ValueError("invalid signature")
            if signatures[0]["message_hash"] == signatures[1]["message_hash"] or signatures[0]["s"] == signatures[1]["s"]:
                raise ValueError("positive control needs distinct message hashes and s values")
    return track, curve, params, inst, public


def _scalar_inverse(value: int, curve: Curve, meter: Meter) -> int:
    meter.data["scalar_inversions"] += 1
    return pow(value % curve.n, -1, curve.n)


def _interval_target(curve: Curve, public: Point, lower: int, meter: Meter) -> Point:
    if lower == 0:
        return public
    return add(curve, public, neg(curve, mul(curve, lower, curve.g, meter), meter), meter)


def _brute(curve: Curve, public: Point, lower: int, upper: int, meter: Meter) -> int | None:
    target = _interval_target(curve, public, lower, meter)
    current = None
    for index in range(upper - lower):
        if current == target:
            return lower + index
        if index + 1 < upper - lower:
            current = add(curve, current, curve.g, meter)
    return None


def _bsgs(curve: Curve, public: Point, lower: int, upper: int, meter: Meter) -> int | None:
    target = _interval_target(curve, public, lower, meter)
    width = upper - lower
    stride_width = math.isqrt(width - 1) + 1
    table: dict[Point, int] = {}
    current = None
    for j in range(stride_width):
        table.setdefault(current, j)
        meter.data["table_entries_peak"] = max(meter.data["table_entries_peak"], len(table))
        if j + 1 < stride_width:
            current = add(curve, current, curve.g, meter)
    stride = neg(curve, mul(curve, stride_width, curve.g, meter), meter)
    current = target
    for i in range((width + stride_width - 1) // stride_width):
        j = table.get(current)
        if j is not None and (candidate := i * stride_width + j) < width:
            return lower + candidate
        if i + 1 < (width + stride_width - 1) // stride_width:
            current = add(curve, current, stride, meter)
    return None


def _rho(curve: Curve, public: Point, meter: Meter) -> int | None:
    # A deliberately simple Floyd-cycle baseline. Deterministic start points
    # derived from public data make operation counts replayable. The benchmark
    # secret is never derived from these hashes.
    def walk(state: tuple[Point, int, int]) -> tuple[Point, int, int]:
        point, a, b = state
        partition = 0 if point is None else point[0] % 3
        if partition == 0:
            return add(curve, point, curve.g, meter), (a + 1) % curve.n, b
        if partition == 1:
            return add(curve, point, point, meter), 2 * a % curve.n, 2 * b % curve.n
        return add(curve, point, public, meter), a, (b + 1) % curve.n

    attempt = 0
    while True:
        raw = hashlib.sha256(f"btcbench-rho-v1:{curve.name}:{public}:{attempt}".encode()).digest()
        meter.data["randomness_hashes"] += 1
        a, b = int.from_bytes(raw[:16], "big") % curve.n, int.from_bytes(raw[16:], "big") % curve.n
        start = add(curve, mul(curve, a, curve.g, meter), mul(curve, b, public, meter), meter), a, b
        slow, fast = walk(start), walk(walk(start))
        while slow[0] != fast[0]:
            slow, fast = walk(slow), walk(walk(fast))
        denominator = (slow[2] - fast[2]) % curve.n
        if denominator:
            scalar = (fast[1] - slow[1]) * _scalar_inverse(denominator, curve, meter) % curve.n
            if mul(curve, scalar, curve.g, meter) == public:
                return scalar
        attempt += 1
        meter.data["restarts"] += 1


def solve(challenge: dict[str, Any], algorithm: str, budget: int) -> dict[str, Any]:
    """Solve a synthetic challenge with a cooperative group-operation budget.

    This meter is trusted only for the included reference implementations.
    External solvers can bypass it; independent run limits and verification
    belong to the harness. Exhaustion returns answer=None, never a success.
    """
    track, curve, params, inst, public = _parse(challenge)
    if algorithm not in ALGORITHMS[track]:
        raise ValueError(f"algorithm {algorithm!r} is not supported for {track}")
    meter = Meter(budget)
    answer = None
    try:
        if track == "ecdsa-nonce-reuse":
            first, second = inst["signatures"]
            nonce = (first["message_hash"] - second["message_hash"]) * _scalar_inverse(first["s"] - second["s"], curve, meter) % curve.n
            private = (first["s"] * nonce - first["message_hash"]) * _scalar_inverse(inst["r"], curve, meter) % curve.n
            if private and mul(curve, private, curve.g, meter) == public:
                answer = {"private_key": private}
        elif algorithm == "pollard-rho":
            scalar = _rho(curve, public, meter)
            if scalar is not None:
                answer = {"scalar": scalar}
        else:
            if track == "ecdsa-nonce-leak":
                s_inv = _scalar_inverse(inst["s"], curve, meter)
                nonce_public = add(
                    curve,
                    mul(curve, inst["message_hash"] * s_inv % curve.n, curve.g, meter),
                    mul(curve, inst["r"] * s_inv % curve.n, public, meter),
                    meter,
                )
                lower = inst["nonce_high"] << params["bits"]
                upper = lower + (1 << params["bits"])
                target = nonce_public
            elif track == "ecdlp-interval":
                lower, upper, target = inst["lower"], inst["upper"], public
            else:
                lower, upper, target = 0, curve.n, public
            solver = _brute if algorithm == "brute-force" else _bsgs
            scalar = solver(curve, target, lower, upper, meter)
            if scalar is not None:
                if track == "ecdsa-nonce-leak":
                    private = (inst["s"] * scalar - inst["message_hash"]) * _scalar_inverse(inst["r"], curve, meter) % curve.n
                    if private and mul(curve, private, curve.g, meter) == public:
                        answer = {"private_key": private}
                else:
                    answer = {"scalar": scalar}
    except BudgetExceeded:
        pass
    return {"answer": answer, "metrics": meter.data}


def _signature_valid(curve: Curve, public: Point, z: int, r: int, s: int) -> bool:
    s_inv = pow(s, -1, curve.n)
    point = add(curve, mul(curve, z * s_inv % curve.n, curve.g), mul(curve, r * s_inv % curve.n, public))
    return point is not None and point[0] % curve.n == r


def verify(challenge: dict[str, Any], answer: dict[str, Any] | None) -> bool:
    """Check a witness against the public instance, with strict scalar ranges.

    A correct key for a malformed signature or an unfulfilled declared leakage
    condition is not a valid answer. Challenge-generator secrets are not used.
    """
    try:
        track, curve, params, inst, public = _parse(challenge)
        if not isinstance(answer, dict):
            return False
        if track.startswith("ecdlp-"):
            scalar = answer["scalar"]
            if not _integer(scalar, 0, curve.n):
                return False
            if track == "ecdlp-interval" and not inst["lower"] <= scalar < inst["upper"]:
                return False
            return mul(curve, scalar, curve.g) == public
        private = answer["private_key"]
        if not _integer(private, 1, curve.n) or mul(curve, private, curve.g) != public:
            return False
        r = inst["r"]
        if track == "ecdsa-nonce-leak":
            z, s = inst["message_hash"], inst["s"]
            if not _signature_valid(curve, public, z, r, s):
                return False
            nonce = (z + r * private) * pow(s, -1, curve.n) % curve.n
            return nonce != 0 and nonce >> params["bits"] == inst["nonce_high"]
        recovered_nonces = []
        for sig in inst["signatures"]:
            if not _signature_valid(curve, public, sig["message_hash"], r, sig["s"]):
                return False
            recovered_nonces.append((sig["message_hash"] + r * private) * pow(sig["s"], -1, curve.n) % curve.n)
        return recovered_nonces[0] != 0 and recovered_nonces[0] == recovered_nonces[1]
    except (KeyError, TypeError, ValueError, IndexError, OverflowError):
        return False
