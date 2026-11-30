"""Independent arithmetic/witness checks for the editable research example."""
import copy
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from btcbench import ecc, protocol
from research import solver as incumbent
from research.candidates import jacobian_bsgs as candidate


ROOT = Path(__file__).resolve().parents[1]


def interval(bits, lower, offset):
    width = 1 << bits
    return protocol.seal_challenge({
        "track": "ecdlp-interval",
        "parameters": {"curve": "secp256k1", "bits": bits, "interval_width": width},
        "instance": {
            "lower": lower, "upper": lower + width,
            "public_key": list(ecc.mul(ecc.SECP256K1, lower + offset, ecc.SECP256K1.g)),
        },
    })


def meter(budget=100000):
    result = ecc.Meter(budget)
    result.data["normalization_batches"] = 0
    return result


class JacobianArithmeticTests(unittest.TestCase):
    def test_batch_inversion_and_scalar_setup_against_affine_reference(self):
        curve = ecc.SECP256K1
        scalars = (0, 1, 2, 3, 7, 65537, curve.n - 2, curve.n - 1, curve.n, curve.n + 1)
        counter = meter()
        points = [candidate._multiply(value, curve.g, counter) for value in scalars]
        normalized = candidate._normalize(points, counter)
        self.assertEqual(normalized, [ecc.mul(curve, value, curve.g) for value in scalars])
        # A scalar multiplication has exactly the reference double/add count;
        # this includes full-size scalars and does not silently reduce them.
        expected = sum(max(0, value.bit_length() - 1) + value.bit_count() for value in scalars)
        self.assertEqual(counter.data["steps"], expected)
        self.assertEqual(counter.data["scalar_multiplications"], len(scalars))
        self.assertEqual(counter.data["field_inversions"], 1)
        for value in (-1, True, 2.0):
            with self.assertRaises(ValueError):
                candidate._multiply(value, curve.g, counter)

    def test_mixed_addition_identity_doubling_and_opposites(self):
        curve = ecc.SECP256K1
        affine_points = (None, curve.g, ecc.neg(curve, curve.g), ecc.mul(curve, 2, curve.g))
        for left in affine_points:
            for right in affine_points:
                for scale in (1, 7):
                    with self.subTest(left=left, right=right, scale=scale):
                        if left is None:
                            projective = candidate.INFINITY
                        else:
                            projective = (left[0] * scale**2 % curve.p,
                                          left[1] * scale**3 % curve.p, scale)
                        counter = meter()
                        result = candidate._add_mixed(projective, right, counter)
                        self.assertEqual(candidate._normalize([result], counter)[0], ecc.add(curve, left, right))
                        self.assertEqual(counter.data["group_additions"], 1)
        counter = meter()
        self.assertEqual(candidate._normalize([candidate.INFINITY] * 3, counter), [None] * 3)
        self.assertEqual(counter.data["field_inversions"], 0)


class ResearchSolverTests(unittest.TestCase):
    def test_every_scalar_in_tiny_intervals_including_curve_order_boundary(self):
        # Deterministic known witnesses are development tests, never holdouts.
        for bits in range(1, 6):
            width = 1 << bits
            for lower in (1, 2**200 + 12345, ecc.SECP256K1.n - width):
                for offset in range(width):
                    with self.subTest(bits=bits, lower=lower, offset=offset):
                        challenge = interval(bits, lower, offset)
                        response = candidate.solve(challenge, 100000)
                        baseline = protocol.solve(challenge, "bsgs", 100000)
                        self.assertEqual(response["answer"], {"scalar": lower + offset})
                        self.assertEqual(response["answer"], baseline["answer"])
                        self.assertTrue(protocol.verify(challenge, response["answer"]))

    def test_larger_random_intervals_and_incomplete_final_giant_interval(self):
        rng = random.Random(20261130)
        for bits in (8, 13, 16, 20):
            width = 1 << bits
            lower = 1 + rng.randrange(ecc.SECP256K1.n - width)
            for offset in (0, width - 1, rng.randrange(width), rng.randrange(width)):
                with self.subTest(bits=bits, offset=offset):
                    challenge = interval(bits, lower, offset)
                    response = candidate.solve(challenge, 100000)
                    baseline = protocol.solve(challenge, "bsgs", 100000)
                    self.assertEqual(response["answer"], baseline["answer"])
                    self.assertTrue(protocol.verify(challenge, response["answer"]))
                    self.assertLess(response["metrics"]["field_inversions"], baseline["metrics"]["field_inversions"])

    def test_exact_budget_charges_setup_and_checks_partial_giant_batches(self):
        bits, lower, stride = 12, 2**200 + 12345, 64
        setup = lower.bit_length() - 1 + lower.bit_count() + 1
        for offset in (0, stride, 5 * stride + 3, (1 << bits) - 1):
            challenge = interval(bits, lower, offset)
            minimum = setup + stride + offset // stride
            with self.subTest(offset=offset):
                success = candidate.solve(challenge, minimum)
                self.assertEqual(success["answer"], {"scalar": lower + offset})
                self.assertEqual(success["metrics"]["steps"], minimum)
                self.assertEqual(success["metrics"]["group_additions"], minimum)
                self.assertFalse(success["metrics"]["budget_exhausted"])
                failure = candidate.solve(challenge, minimum - 1)
                self.assertIsNone(failure["answer"])
                self.assertEqual(failure["metrics"]["steps"], minimum - 1)
                self.assertTrue(failure["metrics"]["budget_exhausted"])
        for budget in (1, 3, 20, setup - 1, setup + 3):
            failure = candidate.solve(interval(bits, lower, 0), budget)
            self.assertIsNone(failure["answer"])
            self.assertEqual(failure["metrics"]["steps"], budget)
            self.assertTrue(failure["metrics"]["budget_exhausted"])

    def test_valid_parameters_with_no_solution_and_out_of_interval_target(self):
        # Public points still validate, but there is no witness in the interval.
        for bits in (1, 3, 8, 13):
            challenge = interval(bits, 100, 1 << bits)
            result = candidate.solve(challenge, 100000)
            self.assertIsNone(result["answer"])
            self.assertFalse(result["metrics"]["budget_exhausted"])

    def test_default_dispatch_and_candidate_fallback_keep_relevant_baselines(self):
        for track, bits in (
            ("ecdlp-toy", 8), ("ecdlp-interval", 4), ("ecdsa-nonce-leak", 4),
            ("ecdsa-nonce-reuse", 256), ("sha256d-preimage", 4),
            ("sha256d-second-preimage", 4), ("sha256d-collision", 4), ("sha256d-pow", 4),
        ):
            with self.subTest(track=track):
                challenge = protocol.generate(track, bits)
                base = incumbent.solve(challenge, 100000)
                response = candidate.solve(challenge, 100000)
                self.assertTrue(protocol.verify(challenge, base["answer"]))
                self.assertTrue(protocol.verify(challenge, response["answer"]))
                if track != "ecdlp-interval":
                    self.assertEqual(response, base)
                for solver in (incumbent.solve, candidate.solve):
                    self.assertIsNone(solver({"track": "unknown"}, 100)["answer"])

    def test_input_identity_scalar_bounds_and_budget_validation(self):
        challenge = interval(4, 100, 2)
        damaged = copy.deepcopy(challenge)
        damaged["instance"]["lower"] = 101
        with self.assertRaises(ValueError):
            candidate.solve(damaged, 1000)
        for lower, upper in ((0, 16), (-1, 15), (ecc.SECP256K1.n - 8, ecc.SECP256K1.n + 8)):
            damaged = copy.deepcopy(challenge)
            damaged["instance"].update(lower=lower, upper=upper)
            damaged = protocol.seal_challenge(damaged)
            with self.assertRaises(ValueError):
                candidate.solve(damaged, 1000)
        for budget in (0, -1, True, 1.0):
            with self.assertRaises(ValueError):
                candidate.solve(challenge, budget)

    def test_stdio_works_for_frozen_source_and_rejects_bad_protocol_version(self):
        challenge = interval(8, 2**200 + 17, 255)
        request = {"protocol_version": 1, "challenge": challenge, "budget": 100000}
        for source in (ROOT / "research/solver.py", Path(candidate.__file__)):
            with self.subTest(source=source.name), tempfile.TemporaryDirectory() as directory:
                frozen = Path(directory) / "solver.py"
                frozen.write_bytes(source.read_bytes())
                result = subprocess.run([sys.executable, str(frozen)], input=json.dumps(request),
                                        text=True, capture_output=True, cwd=ROOT, timeout=10)
                self.assertEqual(result.returncode, 0, result.stderr)
                response = json.loads(result.stdout)
                self.assertTrue(protocol.verify(challenge, response["answer"]))
                self.assertGreater(response["metrics"]["solver_seconds"], 0)
                malformed = {**request, "protocol_version": True}
                result = subprocess.run([sys.executable, str(frozen)], input=json.dumps(malformed),
                                        text=True, capture_output=True, cwd=ROOT, timeout=10)
                self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
