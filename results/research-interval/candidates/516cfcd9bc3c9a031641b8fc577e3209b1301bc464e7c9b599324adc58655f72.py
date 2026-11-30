#!/usr/bin/env python3
"""BSGS engineering candidate: projective arithmetic and batched inversions.

Optimizes only ecdlp-interval; other tracks retain the reference dispatcher.
This is the same O(sqrt(W)) generic algorithm, not a new cryptanalytic attack.
All scalar setup, baby steps, giant steps, doublings and identity additions
count against the cooperative group-addition budget. Group negations and field
inversions are separate counters. Field multiplications/reductions are not
instrumented; elapsed time measures their implementation cost. No offline
tables, witness knowledge, randomness, or target-dependent external data.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import sys
import time

for _root in (Path.cwd(), *Path(__file__).resolve().parents):
    if (_root / "btcbench" / "protocol.py").is_file():
        sys.path.insert(0, str(_root))
        break

from btcbench.ecc import BudgetExceeded, Meter, SECP256K1, _parse
from btcbench.protocol import PROTOCOL_VERSION, solve as reference_solve, validate_challenge


P = SECP256K1.p
INFINITY = (0, 1, 0)
GIANT_BATCH_SIZE = 64
BASELINES = {
    "ecdlp-toy": "bsgs",
    "ecdsa-nonce-leak": "bsgs",
    "ecdsa-nonce-reuse": "nonce-reuse",
    "sha256d-preimage": "enumerate",
    "sha256d-second-preimage": "enumerate",
    "sha256d-collision": "birthday",
    "sha256d-pow": "enumerate",
}


def _double_unmetered(point: tuple[int, int, int]) -> tuple[int, int, int]:
    """Jacobian doubling for a=0; called only by a charged group operation."""
    x, y, z = point
    if not z or not y:
        return INFINITY
    yy = y * y % P
    s = 4 * x * yy % P
    m = 3 * x * x % P
    out_x = (m * m - 2 * s) % P
    return out_x, (m * (s - out_x) - 8 * yy * yy) % P, 2 * y * z % P


def _double(point: tuple[int, int, int], meter: Meter) -> tuple[int, int, int]:
    meter.add()
    return _double_unmetered(point)


def _add_mixed(point: tuple[int, int, int], affine, meter: Meter) -> tuple[int, int, int]:
    """One group operation, including equal/opposite points and infinity."""
    meter.add()
    if affine is None:
        return point
    x, y, z = point
    if not z:
        return affine[0], affine[1], 1
    zz = z * z % P
    u = affine[0] * zz % P
    s = affine[1] * z * zz % P
    h, r = (u - x) % P, (s - y) % P
    if not h:
        return _double_unmetered(point) if not r else INFINITY
    hh = h * h % P
    hhh = h * hh % P
    v = x * hh % P
    out_x = (r * r - hhh - 2 * v) % P
    return out_x, (r * (v - out_x) - y * hhh) % P, z * h % P


def _multiply(scalar: int, affine, meter: Meter) -> tuple[int, int, int]:
    """Left-to-right double-and-add; no modular scalar reduction or free setup."""
    if type(scalar) is not int or scalar < 0:
        raise ValueError("scalar must be a non-negative integer")
    meter.data["scalar_multiplications"] += 1
    result = INFINITY
    top = scalar.bit_length() - 1
    for bit in range(top, -1, -1):
        if bit != top:
            result = _double(result, meter)
        if (scalar >> bit) & 1:
            result = _add_mixed(result, affine, meter)
    return result


def _normalize(points: list[tuple[int, int, int]], meter: Meter) -> list:
    """Montgomery batch inversion; skips infinity rather than inverting zero."""
    products = []
    product = 1
    finite = 0
    for _, _, z in points:
        products.append(product)
        if z:
            product = product * z % P
            finite += 1
    if not finite:
        return [None] * len(points)
    inverse = pow(product, -1, P)
    meter.data["field_inversions"] += 1
    meter.data["normalization_batches"] += 1
    output = [None] * len(points)
    for index in range(len(points) - 1, -1, -1):
        x, y, z = points[index]
        if z:
            zi = inverse * products[index] % P
            inverse = inverse * z % P
            zi2 = zi * zi % P
            output[index] = (x * zi2 % P, y * zi2 * zi % P)
    return output


def _bsgs(public, lower: int, upper: int, meter: Meter) -> int | None:
    width = upper - lower
    stride_width = math.isqrt(width - 1) + 1

    # Charge the entire full-size lower-bound scalar multiplication. Keep the
    # shifted target projective: subtracting lower*G needs no affine inversion.
    x, y, z = _multiply(lower, SECP256K1.g, meter)
    meter.data["group_negations"] += 1
    target = _add_mixed((x, -y % P, z), public, meter)

    # Include stride_width*G in the baby batch to avoid a second scalar multiply.
    baby_points = [INFINITY]
    current = INFINITY
    for _ in range(stride_width):
        current = _add_mixed(current, SECP256K1.g, meter)
        baby_points.append(current)
        meter.data["projective_points_peak"] = len(baby_points)
    affine_points = _normalize(baby_points, meter)
    table = {point: index for index, point in enumerate(affine_points[:-1])}
    meter.data["table_entries_peak"] = len(table)
    stride = affine_points[-1]
    if stride is not None:
        stride = (stride[0], -stride[1] % P)
    meter.data["group_negations"] += 1
    del baby_points, affine_points

    current = target
    giant_count = (width + stride_width - 1) // stride_width
    giant_index = 0
    while giant_index < giant_count:
        # A partial batch is still checked when the remaining budget is small.
        # Never charge beyond the cap, or lose an already-computed witness just
        # because computing a later point would exceed the budget.
        batch = [current]
        extra = min(GIANT_BATCH_SIZE - 1, giant_count - giant_index - 1,
                    meter.budget - meter.data["steps"])
        for _ in range(extra):
            current = _add_mixed(current, stride, meter)
            batch.append(current)
        meter.data["projective_points_peak"] = max(meter.data["projective_points_peak"], len(batch))
        for offset, point in enumerate(_normalize(batch, meter)):
            baby_index = table.get(point)
            if baby_index is not None:
                candidate = (giant_index + offset) * stride_width + baby_index
                if candidate < width:
                    return lower + candidate
        giant_index += len(batch)
        if giant_index < giant_count:
            current = _add_mixed(current, stride, meter)
    return None


def solve(challenge: dict, budget: int) -> dict:
    if challenge.get("track") != "ecdlp-interval":
        algorithm = BASELINES.get(challenge.get("track"))
        if algorithm is None:
            return {"answer": None, "metrics": {"unsupported": True, "steps": 0}}
        response = reference_solve(challenge, algorithm, budget)
        response["metrics"]["algorithm"] = algorithm
        return response
    validate_challenge(challenge)
    _, _, _, instance, public = _parse(challenge)
    if type(budget) is not int or budget < 1:
        raise ValueError("Budget must be a positive integer")
    meter = Meter(budget)
    meter.data.update(algorithm="jacobian-bsgs", normalization_batches=0, projective_points_peak=0)
    answer = None
    try:
        scalar = _bsgs(public, instance["lower"], instance["upper"], meter)
        if scalar is not None:
            answer = {"scalar": scalar}
    except BudgetExceeded:
        pass
    return {"answer": answer, "metrics": meter.data}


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
