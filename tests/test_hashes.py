"""Independent vectors, boundary conditions, and witness-verifier tests."""

import copy
import hashlib
import random
import unittest

from btcbench import hashes


class SHA256Tests(unittest.TestCase):
    def test_fips_vectors(self):
        vectors = {
            b"": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            b"abc": "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
            b"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq":
                "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1",
        }
        for message, expected in vectors.items():
            with self.subTest(message=message):
                self.assertEqual(hashes.sha256_reference(message).hex(), expected)

    def test_padding_boundaries_against_hashlib(self):
        rng = random.Random(187)
        for length in (1, 7, 31, 32, 54, 55, 56, 57, 63, 64, 65, 79, 80, 119, 120, 127, 128, 129, 1000):
            message = rng.randbytes(length)
            with self.subTest(length=length):
                expected = hashlib.sha256(message).digest()
                self.assertEqual(hashes.sha256_reference(message), expected)
                expected_d = hashlib.sha256(expected).digest()
                self.assertEqual(hashes.sha256d(message, reference=True), expected_d)
                self.assertEqual(hashes.sha256d(message), expected_d)

    def test_genesis_header_and_byte_order(self):
        header = bytes.fromhex(
            "01000000"
            + "00" * 32
            + "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a"
            + "29ab5f49ffff001d1dac2b7c"
        )
        self.assertEqual(len(header), 80)
        digest = hashes.sha256d(header, reference=True)
        self.assertEqual(digest[::-1].hex(), "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f")
        challenge = hashes.generate("sha256d-pow", 32)
        challenge["instance"]["header_prefix_hex"] = header[:76].hex()
        answer = {"nonce": int.from_bytes(header[76:], "little")}
        self.assertTrue(hashes.verify(challenge, answer))
        # The raw digest begins 6fe2..., so a big-endian comparison would fail.
        self.assertGreater(int.from_bytes(digest, "big"), (1 << 224) - 1)

    def test_one_round_direct_computation(self):
        # Independent hand-expression of a single compression round and feed-forward.
        a, b, c, d, e, f, g, h = hashes.IV
        rot = lambda x, n: ((x >> n) | (x << (32 - n))) & 0xFFFFFFFF
        t1 = (h + (rot(e, 6) ^ rot(e, 11) ^ rot(e, 25))
              + ((e & f) ^ ((~e) & g)) + 0x428A2F98 + 0x61626380) & 0xFFFFFFFF
        t2 = ((rot(a, 2) ^ rot(a, 13) ^ rot(a, 22))
              + ((a & b) ^ (a & c) ^ (b & c))) & 0xFFFFFFFF
        working = ((t1 + t2) & 0xFFFFFFFF, a, b, c, (d + t1) & 0xFFFFFFFF, e, f, g)
        expected = b"".join(((x + y) & 0xFFFFFFFF).to_bytes(4, "big")
                            for x, y in zip(hashes.IV, working))
        self.assertEqual(hashes.sha256_reference(b"abc", 1), expected)

    def test_double_hash_never_truncates_inner(self):
        message = b"full inner digest, independently variable rounds"
        for inner, outer in ((1, 64), (64, 1), (8, 16), (17, 33), (64, 64)):
            with self.subTest(inner=inner, outer=outer):
                first = hashes.sha256_reference(message, inner)
                self.assertEqual(len(first), 32)
                expected = hashes.sha256_reference(first, outer)
                self.assertEqual(hashes.sha256d(message, inner, outer, reference=True), expected)

    def test_early_round_input_insensitivity_transfers_through_full_outer(self):
        # First-step compression sees only the first word. Later payload bytes
        # are genuinely unconstrained at this reduced-round endpoint.
        left = bytes(32)
        right = bytes(31) + b"\x01"
        suffix = bytes(16) + hashes.DOMAIN
        self.assertEqual(hashes.sha256_reference(left + suffix, 1),
                         hashes.sha256_reference(right + suffix, 1))
        self.assertEqual(hashes.sha256d(left + suffix, 1, 64),
                         hashes.sha256d(right + suffix, 1, 64))
        challenge = hashes.generate("sha256d-collision", 256, inner_rounds=1, outer_rounds=64)
        challenge["instance"]["salt_hex"] = bytes(16).hex()
        self.assertTrue(hashes.verify(challenge, {"left_hex": left.hex(), "right_hex": right.hex()}))
        self.assertNotEqual(hashes.sha256d(left + suffix), hashes.sha256d(right + suffix))

    def test_compress_matches_padded_message(self):
        padded = b"abc\x80" + bytes(52) + (24).to_bytes(8, "big")
        state = hashes.compress(padded)
        self.assertEqual(b"".join(x.to_bytes(4, "big") for x in state), hashlib.sha256(b"abc").digest())
        with self.assertRaises(ValueError):
            hashes.compress(bytes(63))

    def test_prefix_non_byte_aligned(self):
        digest = bytes.fromhex("abcd" + "00" * 30)
        self.assertEqual(hashes.prefix_bits(digest, 4), 0xA)
        self.assertEqual(hashes.prefix_bits(digest, 12), 0xABC)
        self.assertEqual(hashes.prefix_bits(digest, 13), 0x1579)

    def test_invalid_rounds(self):
        for rounds in (0, 65, -1, True, 3.5, None):
            with self.subTest(rounds=rounds), self.assertRaises(ValueError):
                hashes.sha256(b"x", rounds)


class HashChallengeTests(unittest.TestCase):
    def fixed_challenge(self, track, bits=5, **options):
        challenge = hashes.generate(track, bits, **options)
        if track == "sha256d-pow":
            challenge["instance"]["header_prefix_hex"] = bytes(76).hex()
            return challenge
        challenge["instance"]["salt_hex"] = bytes(16).hex()
        if track in ("sha256d-preimage", "sha256d-second-preimage"):
            reference = (73).to_bytes(32, "little")
            p = challenge["parameters"]
            digest = hashes.sha256d(reference + bytes(16) + hashes.DOMAIN,
                                    p["inner_rounds"], p["outer_rounds"])
            challenge["instance"]["target_hex"] = hashes.prefix_bits(digest, bits).to_bytes((bits + 7) // 8, "big").hex()
            if track == "sha256d-second-preimage":
                challenge["instance"]["reference_hex"] = reference.hex()
        return challenge

    def test_all_baselines_and_metrics(self):
        for track in hashes.TRACKS:
            with self.subTest(track=track):
                challenge = self.fixed_challenge(track)
                algorithm = hashes.ALGORITHMS[track][0]
                result = hashes.solve(challenge, algorithm, 4096)
                self.assertIsNotNone(result["answer"])
                self.assertTrue(hashes.verify(challenge, result["answer"]))
                m = result["metrics"]
                self.assertLessEqual(m["sha256d_evaluations"], 4096)
                blocks = 3 if track == "sha256d-pow" else 2
                self.assertEqual(m["compression_calls"], blocks * m["sha256d_evaluations"])
                self.assertEqual(m["round_steps"], 64 * m["compression_calls"])

    def test_reduced_round_baselines(self):
        for track in hashes.TRACKS:
            for inner, outer in ((8, 64), (64, 8), (8, 8)):
                with self.subTest(track=track, inner=inner, outer=outer):
                    challenge = self.fixed_challenge(track, bits=3, inner_rounds=inner, outer_rounds=outer)
                    result = hashes.solve(challenge, hashes.ALGORITHMS[track][0], 1000)
                    self.assertIsNotNone(result["answer"])
                    self.assertTrue(hashes.verify(challenge, result["answer"]))
                    expected_per_hash = inner * (2 if track == "sha256d-pow" else 1) + outer
                    self.assertEqual(result["metrics"]["round_steps"],
                                     expected_per_hash * result["metrics"]["sha256d_evaluations"])

    def test_zero_budget_and_setup_is_charged(self):
        for track in hashes.TRACKS:
            c = self.fixed_challenge(track)
            result = hashes.solve(c, hashes.ALGORITHMS[track][0], 0)
            self.assertIsNone(result["answer"])
            self.assertEqual(result["metrics"]["sha256d_evaluations"], 0)
        c = self.fixed_challenge("sha256d-second-preimage")
        result = hashes.solve(c, "enumerate", 1)
        self.assertIsNone(result["answer"])
        self.assertEqual(result["metrics"]["sha256d_evaluations"], 1)
        self.assertEqual(result["metrics"]["candidates"], 0)

    def test_equal_messages_are_not_collision_or_second_preimage(self):
        c = self.fixed_challenge("sha256d-collision")
        payload = bytes(32).hex()
        self.assertFalse(hashes.verify(c, {"left_hex": payload, "right_hex": payload}))
        c = self.fixed_challenge("sha256d-second-preimage")
        self.assertFalse(hashes.verify(c, {"payload_hex": c["instance"]["reference_hex"]}))

    def test_second_preimage_target_cannot_be_forged(self):
        c = self.fixed_challenge("sha256d-second-preimage", bits=256)
        payload = bytes(32)
        c["instance"]["target_hex"] = hashes.sha256d(payload + bytes(16) + hashes.DOMAIN).hex()
        self.assertFalse(hashes.verify(c, {"payload_hex": payload.hex()}))

    def test_verifier_rejects_bad_inputs(self):
        c = self.fixed_challenge("sha256d-pow")
        for answer in ({"nonce": True}, {"nonce": -1}, {"nonce": 1 << 32}, {"nonce": "1"}, None, {}, []):
            with self.subTest(answer=answer):
                self.assertFalse(hashes.verify(c, answer))
        for challenge in (None, {}, [], {"track": []}, {"track": "sha256d-pow", "parameters": None}):
            self.assertFalse(hashes.verify(challenge, {}))
        c = self.fixed_challenge("sha256d-preimage")
        for payload in ("", "00", "gg" * 32, " " * 64, 5, None):
            self.assertFalse(hashes.verify(c, {"payload_hex": payload}))
        bad = copy.deepcopy(c)
        bad["parameters"]["bits"] = True
        self.assertFalse(hashes.verify(bad, {}))

    def test_target_and_domain_parameters_are_binding(self):
        c = self.fixed_challenge("sha256d-pow", bits=256)
        c["parameters"]["target_hex"] = "ff" * 32
        self.assertFalse(hashes.verify(c, {"nonce": 0}))
        c = self.fixed_challenge("sha256d-preimage")
        c["parameters"]["domain_hex"] = "00" * 7
        self.assertFalse(hashes.verify(c, {"payload_hex": bytes(32).hex()}))

    def test_freshness_and_no_planted_witness_disclosure(self):
        a = hashes.generate("sha256d-preimage", 16)
        b = hashes.generate("sha256d-preimage", 16)
        self.assertNotEqual(a["instance"]["salt_hex"], b["instance"]["salt_hex"])
        self.assertEqual(set(a["instance"]), {"salt_hex", "target_hex"})

    def test_invalid_generation_options(self):
        for bits in (0, 257, True, 1.5):
            with self.assertRaises(ValueError):
                hashes.generate("sha256d-preimage", bits)
        with self.assertRaises(ValueError):
            hashes.generate("sha256d-preimage", 8, seed="would leak the witness")


if __name__ == "__main__":
    unittest.main()
