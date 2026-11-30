"""Independent public-input and arithmetic checks for the ECC benchmark tracks."""

import copy
import unittest
from unittest.mock import patch

from btcbench import ecc


class CurveArithmeticTests(unittest.TestCase):
    def test_all_toy_cardinalities_and_hardness_classification(self):
        for bits, curve in ecc.TOY_CURVES.items():
            with self.subTest(bits=bits):
                audit = ecc.audit_curve(curve)
                self.assertTrue(audit["valid"], audit)
                self.assertEqual(curve.n.bit_length(), bits)
                self.assertEqual(audit["cardinality"], curve.n)
                self.assertEqual(curve.cofactor, 1)

    def test_secp_order_and_published_double_generator(self):
        curve = ecc.SECP256K1
        self.assertTrue(ecc.on_curve(curve, curve.g))
        self.assertIsNone(ecc.mul(curve, curve.n, curve.g))
        self.assertEqual(ecc.mul(curve, curve.n + 1, curve.g), curve.g)
        self.assertEqual(
            ecc.mul(curve, 2, curve.g),
            (
                0xC6047F9441ED7D6D3045406E95C07CD85C778E4B8CEF3CA7ABAC09B95C709EE5,
                0x1AE168FEA63DC339A3C58419466CEAEEF7F632653266D0E1236431A950CFE52A,
            ),
        )

    def test_tiny_group_exhaustive_repeated_addition(self):
        curve = ecc.TOY_CURVES[8]
        current = None
        seen = set()
        for scalar in range(curve.n):
            self.assertEqual(ecc.mul(curve, scalar, curve.g), current)
            self.assertTrue(ecc.on_curve(curve, current))
            self.assertIsNone(ecc.add(curve, current, ecc.neg(curve, current)))
            self.assertNotIn(current, seen)
            seen.add(current)
            current = ecc.add(curve, current, curve.g)
        self.assertIsNone(current)
        self.assertEqual(len(seen), curve.n)

    def test_meter_charges_setup_and_enforces_exact_cap(self):
        curve = ecc.TOY_CURVES[8]
        meter = ecc.Meter(3)
        ecc.mul(curve, 3, curve.g, meter)
        self.assertEqual(meter.data["steps"], 3)
        self.assertEqual(meter.data["group_additions"], 3)
        self.assertEqual(meter.data["scalar_multiplications"], 1)
        with self.assertRaises(ecc.BudgetExceeded):
            ecc.add(curve, curve.g, curve.g, meter)
        self.assertEqual(meter.data["steps"], 3)
        self.assertTrue(meter.data["budget_exhausted"])


class DLPTests(unittest.TestCase):
    def test_all_tiny_group_secrets_for_all_baselines(self):
        curve = ecc.TOY_CURVES[8]
        challenge = ecc.generate("ecdlp-toy", 8)
        # Exhaustive comparison uses successive additions, not the solver.
        point = None
        for scalar in range(1, curve.n):
            point = ecc.add(curve, point, curve.g)
            challenge["instance"]["public_key"] = list(point)
            for algorithm in ecc.ALGORITHMS["ecdlp-toy"]:
                with self.subTest(scalar=scalar, algorithm=algorithm):
                    result = ecc.solve(challenge, algorithm, 20000)
                    self.assertEqual(result["answer"], {"scalar": scalar})
                    self.assertTrue(ecc.verify(challenge, result["answer"]))

    def test_real_curve_interval_endpoints(self):
        curve = ecc.SECP256K1
        for lower in (1, 2**200 + 12345, curve.n - 256):
            for offset in (0, 1, 127, 255):
                challenge = {
                    "track": "ecdlp-interval",
                    "parameters": {"curve": "secp256k1", "bits": 8, "interval_width": 256},
                    "instance": {"lower": lower, "upper": lower + 256, "public_key": list(ecc.mul(curve, lower + offset, curve.g))},
                }
                for algorithm in ("brute-force", "bsgs"):
                    with self.subTest(lower=lower, offset=offset, algorithm=algorithm):
                        result = ecc.solve(challenge, algorithm, 2000)
                        self.assertEqual(result["answer"], {"scalar": lower + offset})
                        self.assertTrue(ecc.verify(challenge, result["answer"]))
                self.assertFalse(ecc.verify(challenge, {"scalar": lower + offset + curve.n}))
                self.assertFalse(ecc.verify(challenge, {"scalar": True}))

    def test_brute_and_bsgs_budget_exhaustion_is_not_success(self):
        challenge = ecc.generate("ecdlp-interval", 12)
        for algorithm in ("brute-force", "bsgs"):
            result = ecc.solve(challenge, algorithm, 3)
            self.assertIsNone(result["answer"])
            self.assertTrue(result["metrics"]["budget_exhausted"])
            self.assertEqual(result["metrics"]["steps"], 3)

    def test_replayable_rho_operation_counts(self):
        challenge = ecc.generate("ecdlp-toy", 12)
        first = ecc.solve(challenge, "pollard-rho", 100000)
        second = ecc.solve(challenge, "pollard-rho", 100000)
        self.assertEqual(first, second)
        self.assertTrue(ecc.verify(challenge, first["answer"]))

    def test_generation_uses_fresh_private_entropy_and_never_publishes_seed(self):
        with patch.object(ecc.secrets, "randbelow", side_effect=[0, 1]) as rng:
            first, second = ecc.generate("ecdlp-toy", 8), ecc.generate("ecdlp-toy", 8)
            self.assertEqual(rng.call_count, 2)
        self.assertNotEqual(first["instance"], second["instance"])
        self.assertNotIn("seed", str(first))
        self.assertNotIn("scalar", first["instance"])
        with self.assertRaises(ValueError):
            ecc.generate("ecdlp-toy", 8, seed="public-seed")


class SignatureWeaknessTests(unittest.TestCase):
    def test_leaked_nonce_solved_by_both_baselines(self):
        for bits in (1, 8, 12):
            challenge = ecc.generate("ecdsa-nonce-leak", bits)
            answers = []
            for algorithm in ("brute-force", "bsgs"):
                with self.subTest(bits=bits, algorithm=algorithm):
                    result = ecc.solve(challenge, algorithm, 20000)
                    self.assertTrue(ecc.verify(challenge, result["answer"]))
                    self.assertGreater(result["metrics"]["group_additions"], 500)
                    answers.append(result["answer"])
            self.assertEqual(answers[0], answers[1])
            damaged = copy.deepcopy(challenge)
            damaged["instance"]["nonce_high"] += 1
            self.assertFalse(ecc.verify(damaged, answers[0]))
            damaged = copy.deepcopy(challenge)
            damaged["instance"]["s"] = (damaged["instance"]["s"] + 1) % ecc.SECP256K1.n
            self.assertFalse(ecc.verify(damaged, answers[0]))

    def test_reused_nonce_positive_control(self):
        challenge = ecc.generate("ecdsa-nonce-reuse", 256)
        result = ecc.solve(challenge, "nonce-reuse", 1000)
        self.assertTrue(ecc.verify(challenge, result["answer"]))
        self.assertEqual(challenge["parameters"]["bits"], 256)
        self.assertEqual(result["metrics"]["scalar_inversions"], 2)
        wrong = {"private_key": (result["answer"]["private_key"] + 1) % ecc.SECP256K1.n}
        self.assertFalse(ecc.verify(challenge, wrong))
        damaged = copy.deepcopy(challenge)
        damaged["instance"]["signatures"][1] = dict(damaged["instance"]["signatures"][0])
        self.assertFalse(ecc.verify(damaged, result["answer"]))

    def test_nonce_leak_budget_covers_derivation_setup(self):
        challenge = ecc.generate("ecdsa-nonce-leak", 4)
        result = ecc.solve(challenge, "bsgs", 100)
        self.assertIsNone(result["answer"])
        self.assertTrue(result["metrics"]["budget_exhausted"])
        self.assertEqual(result["metrics"]["group_additions"], 100)


class InvalidInputTests(unittest.TestCase):
    def test_invalid_public_points_and_parameter_changes_rejected(self):
        challenge = ecc.generate("ecdlp-toy", 8)
        result = ecc.solve(challenge, "bsgs", 1000)
        for public in (None, [0, 0], [True, 34], [-1, 34], [2, 34, 0], "point", [10**1000, 1]):
            broken = copy.deepcopy(challenge)
            broken["instance"]["public_key"] = public
            self.assertFalse(ecc.verify(broken, result["answer"]))
        broken = copy.deepcopy(challenge)
        broken["parameters"]["order"] = 1
        self.assertFalse(ecc.verify(broken, result["answer"]))

    def test_malformed_inputs_return_false_without_exceptions(self):
        challenge = ecc.generate("ecdlp-toy", 8)
        for answer in (None, {}, [], 1, "1", {"scalar": -1}, {"scalar": 1.0}, {"scalar": ecc.TOY_CURVES[8].n}):
            self.assertFalse(ecc.verify(challenge, answer))
        for broken in (None, {}, [], {"track": "bad"}, {"track": {}, "parameters": {}, "instance": {}}):
            self.assertFalse(ecc.verify(broken, {"scalar": 1}))

    def test_generation_and_algorithm_parameter_validation(self):
        for track, bits in (("ecdlp-toy", 9), ("ecdlp-interval", 0), ("ecdsa-nonce-leak", 65), ("bad", 8), ("ecdlp-toy", True)):
            with self.assertRaises(ValueError):
                ecc.generate(track, bits)
        challenge = ecc.generate("ecdlp-interval", 8)
        with self.assertRaises(ValueError):
            ecc.solve(challenge, "pollard-rho", 1000)
        for budget in (-1, 1.5, True):
            with self.assertRaises(ValueError):
                ecc.solve(challenge, "bsgs", budget)


if __name__ == "__main__":
    unittest.main()
