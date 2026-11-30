import json
import os
import sys
import time
import unittest
from unittest.mock import patch

from btcbench.protocol import digest, generate, SUITE_SCHEMA
from btcbench.runner import audit_results, execute, run_suite
from btcbench.suites import make_suite


class ProcessBoundaryTests(unittest.TestCase):
    def test_json_protocol_and_environment_allowlist(self):
        code = "import json,os,sys; x=json.load(sys.stdin); print(json.dumps({'answer':None,'metrics':{'echo':x['budget'],'secret':os.getenv('BTCBENCH_TEST_SECRET')}}))"
        with patch.dict(os.environ, {"BTCBENCH_TEST_SECRET": "do-not-forward"}):
            result = execute([sys.executable, "-c", code], {"budget": 3}, 2)
        self.assertEqual(result["process_status"], "completed")
        self.assertEqual(result["response"]["metrics"], {"echo": 3, "secret": None})

    def test_invalid_protocol_and_nonfinite_json(self):
        for text in ("not-json", "[]", '{"answer":null,"metrics":NaN}', '{"metrics":{}}'):
            result = execute([sys.executable, "-c", f"print({text!r})"], {}, 2)
            self.assertEqual(result["process_status"], "protocol-error")

    def test_crash_and_missing_executable(self):
        result = execute([sys.executable, "-c", "raise RuntimeError('fixture crash')"], {}, 2)
        self.assertEqual(result["process_status"], "error")
        result = execute(["/this-fixture-executable-does-not-exist"], {}, 2)
        self.assertEqual(result["process_status"], "error")

    def test_wall_timeout(self):
        started = time.monotonic()
        result = execute([sys.executable, "-c", "import time; time.sleep(60)"], {}, .1)
        self.assertEqual(result["process_status"], "timeout")
        self.assertLess(time.monotonic() - started, 3)

    @unittest.skipUnless(sys.platform.startswith("linux"), "Linux output resource limit")
    def test_output_flood_is_bounded(self):
        result = execute([sys.executable, "-c", "import sys; sys.stdout.write('x' * 2000000)"], {}, 2)
        self.assertIn(result["process_status"], ("error", "protocol-error"))
        self.assertLess(len(result["diagnostic"]), 2049)

    def test_false_claim_checked_outside_solver(self):
        case = generate("ecdlp-interval", 8)
        suite = {"schema": SUITE_SCHEMA, "name": "fixture", "cases": [case], "suite_id": digest([case])}
        command = [sys.executable, "-c", "print('{\"answer\":{\"scalar\":0},\"verified\":true}')"]
        result = run_suite(suite, command=command, solver_name="false-claim")
        self.assertEqual(result["records"][0]["status"], "invalid")
        self.assertEqual(audit_results(result)["valid_solutions"], 0)


class SuiteSamplingTests(unittest.TestCase):
    def test_repeated_toy_draw_is_resampled(self):
        first = generate("sha256d-collision", 8)
        second = generate("sha256d-collision", 8)
        with patch("btcbench.suites.cells", return_value=[("sha256d-collision", 8, {})]):
            with patch("btcbench.suites.generate", side_effect=[first, first, second]):
                suite = make_suite("smoke", 2)
        self.assertEqual(len({c["case_id"] for c in suite["cases"]}), 2)

    def test_finite_target_space_repeat_limit(self):
        for repeats in (0, 139, True):
            with self.assertRaises(ValueError):
                make_suite("smoke", repeats)


if __name__ == "__main__":
    unittest.main()
