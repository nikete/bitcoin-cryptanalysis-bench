"""Check a structural solver through the same protocol used by contributors."""

import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

from btcbench import hashes, protocol
from examples.early_round_collision import solve


class EarlyRoundCollisionTests(unittest.TestCase):
    def test_full_output_collision_survives_full_outer(self):
        challenge = protocol.generate("sha256d-collision", 256, inner_rounds=4, outer_rounds=64)
        result = solve(challenge, 2)
        self.assertIsNotNone(result["answer"])
        self.assertTrue(protocol.verify(challenge, result["answer"]))
        self.assertEqual(result["metrics"]["sha256d_evaluations"], 2)
        self.assertEqual(result["metrics"]["compression_calls"], 4)
        self.assertEqual(result["metrics"]["round_steps"], 136)

    def test_all_supported_round_counts_and_payload_insensitivity(self):
        for rounds in range(1, 8):
            with self.subTest(rounds=rounds):
                challenge = protocol.generate("sha256d-collision", 256, inner_rounds=rounds, outer_rounds=64)
                result = solve(challenge, 2)
                self.assertIsNotNone(result["answer"])
                self.assertTrue(protocol.verify(challenge, result["answer"]))
                left = bytes.fromhex(result["answer"]["left_hex"])
                right = bytes.fromhex(result["answer"]["right_hex"])
                self.assertEqual(left[:28], right[:28])
                self.assertNotEqual(left[28:], right[28:])
                suffix = bytes.fromhex(challenge["instance"]["salt_hex"]) + hashes.DOMAIN
                self.assertEqual(hashes.sha256(left + suffix, rounds), hashes.sha256(right + suffix, rounds))
                self.assertNotEqual(hashes.sha256(left + suffix, 64), hashes.sha256(right + suffix, 64))

    def test_unsupported_rounds_are_unsolved(self):
        for rounds in (8, 16, 32, 64):
            with self.subTest(rounds=rounds):
                challenge = protocol.generate("sha256d-collision", 256, inner_rounds=rounds, outer_rounds=64)
                result = solve(challenge, 100)
                self.assertIsNone(result["answer"])
                self.assertEqual(result["metrics"]["sha256d_evaluations"], 0)

    def test_budget_and_other_tracks_are_unsolved(self):
        challenge = protocol.generate("sha256d-collision", 256, inner_rounds=4, outer_rounds=64)
        for budget in (0, 1, True, "2", None):
            self.assertIsNone(solve(challenge, budget)["answer"])
        for track in ("sha256d-preimage", "sha256d-second-preimage", "sha256d-pow"):
            self.assertIsNone(solve(protocol.generate(track, 8, inner_rounds=4), 100)["answer"])

    def test_malformed_or_unsealed_challenges_are_unsolved(self):
        for challenge in (None, {}, [], {"track": "sha256d-collision", "parameters": []}):
            self.assertIsNone(solve(challenge, 2)["answer"])
        challenge = protocol.generate("sha256d-collision", 256, inner_rounds=4, outer_rounds=64)
        changed = copy.deepcopy(challenge)
        changed["instance"]["salt_hex"] = "00" * 16
        self.assertIsNone(solve(changed, 2)["answer"])
        self.assertIsNone(solve(hashes.generate("sha256d-collision", 256, inner_rounds=4), 2)["answer"])

    def test_external_stdio_protocol(self):
        root = Path(__file__).resolve().parents[1]
        challenge = protocol.generate("sha256d-collision", 256, inner_rounds=4, outer_rounds=64)
        request = {"protocol_version": 1, "challenge": challenge, "budget": 2}
        completed = subprocess.run(
            [sys.executable, str(root / "examples" / "early_round_collision.py")],
            input=json.dumps(request), text=True, capture_output=True, check=True,
            cwd=root, timeout=10,
        )
        result = json.loads(completed.stdout)
        self.assertTrue(protocol.verify(challenge, result["answer"]))
        self.assertEqual(completed.stderr, "")
        self.assertEqual(result["metrics"]["sha256d_evaluations"], 2)


if __name__ == "__main__":
    unittest.main()
