"""Protocol tests with a fake executable; never calls a model or the real CLI."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import unittest


ROOT = Path(__file__).resolve().parents[1]
ADAPTER = ROOT / "examples" / "propose_codex.py"
SOURCE = "import json\nprint(json.dumps({'answer': None, 'metrics': {}}))\n"
REQUEST = {
    "schema": "btcbench-proposal-v1", "iteration": 1,
    "config": {"track": "ecdlp-interval", "bits": [16, 20, 24]},
    "incumbent_source": SOURCE, "incumbent_sha256": "a" * 64,
    "recent_trials": [], "development_suite": {"cases": []},
    "instructions": "Propose one candidate under the fixed task.",
}


@unittest.skipUnless(os.name == "posix", "fake executable and campaign process groups require POSIX")
class CodexAdapterTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)
        self.capture = self.directory / "capture.json"
        # A path containing a space checks that this is an executable argument,
        # not an interpolated shell command.
        self.fake = self.directory / "fake codex"
        self.fake.write_text("#!" + sys.executable + "\n" + textwrap.dedent(r'''
            import json
            import os
            from pathlib import Path
            import sys

            args = sys.argv[1:]
            schema = Path(args[args.index("--output-schema") + 1])
            response = Path(args[args.index("--output-last-message") + 1])
            capture = {"args": args, "prompt": sys.stdin.read(),
                       "schema": json.loads(schema.read_text()),
                       "schema_path": str(schema), "response_path": str(response),
                       "pgid": os.getpgrp(), "parent_pgid": os.getpgid(os.getppid())}
            Path(os.environ["BTCBENCH_FAKE_CAPTURE"]).write_text(json.dumps(capture))
            print("fake CLI stdout diagnostic")
            print("fake CLI stderr diagnostic", file=sys.stderr)
            mode = os.environ.get("BTCBENCH_FAKE_MODE", "valid")
            if mode == "exit":
                sys.exit(7)
            if mode == "missing":
                sys.exit(0)
            if mode == "invalid":
                response.write_text("not JSON")
                sys.exit(0)
            if mode == "oversized_response":
                response.write_bytes(b"x" * (524288 + 1))
                sys.exit(0)
            proposal = {"source": "import json\nprint(json.dumps({'answer': None, 'metrics': {}}))\n",
                        "hypothesis": "Test a concrete arithmetic improvement"}
            if mode == "wrong_type":
                proposal["source"] = 3
            if mode == "extra_key":
                proposal["score"] = 100
            if mode == "empty_source":
                proposal["source"] = "  "
            if mode == "large_source":
                proposal["source"] = "x" * 262145
            if mode == "empty_hypothesis":
                proposal["hypothesis"] = ""
            if mode == "large_hypothesis":
                proposal["hypothesis"] = "x" * 8193
            response.write_text(json.dumps(proposal))
        '''), encoding="utf-8")
        self.fake.chmod(0o755)

    def run_adapter(self, mode="valid", args=(), request=REQUEST, raw=None):
        env = {**os.environ, "BTCBENCH_FAKE_CAPTURE": str(self.capture), "BTCBENCH_FAKE_MODE": mode}
        return subprocess.run([sys.executable, str(ADAPTER), "--codex-bin", str(self.fake), *args],
                              input=raw if raw is not None else json.dumps(request),
                              text=True, capture_output=True, env=env, cwd=ROOT, timeout=15)

    def test_structured_request_clean_output_and_read_only_defaults(self):
        result = self.run_adapter()
        self.assertEqual(result.returncode, 0, result.stderr)
        proposal = json.loads(result.stdout)
        self.assertEqual(set(proposal), {"source", "hypothesis"})
        self.assertEqual(proposal["source"], SOURCE)
        self.assertEqual(len(result.stdout.splitlines()), 1)
        self.assertIn("stdout diagnostic", result.stderr)
        self.assertIn("stderr diagnostic", result.stderr)
        capture = json.loads(self.capture.read_text())
        args = capture["args"]
        self.assertEqual(args[:6], ["exec", "--sandbox", "read-only", "--ephemeral", "--color", "never"])
        self.assertEqual(args[-1], "-")
        self.assertNotIn("--model", args)
        self.assertNotIn("--profile", args)
        self.assertEqual(args[6:10], ["--output-schema", capture["schema_path"],
                                     "--output-last-message", capture["response_path"]])
        self.assertEqual(len(args), 11)
        self.assertFalse(any("bypass" in value or "dangerously" in value for value in args))
        self.assertNotIn("--config", args)
        self.assertEqual(capture["schema"]["required"], ["source", "hypothesis"])
        self.assertFalse(capture["schema"]["additionalProperties"])
        self.assertEqual(capture["schema"]["properties"]["source"]["type"], "string")
        self.assertEqual(json.loads(capture["prompt"].split("REQUEST_JSON:\n", 1)[1]), REQUEST)
        self.assertEqual(capture["pgid"], capture["parent_pgid"])
        self.assertFalse(Path(capture["schema_path"]).exists())
        self.assertFalse(Path(capture["response_path"]).exists())

    def test_explicit_model_and_profile_are_passed_as_arguments(self):
        result = self.run_adapter(args=["--model", "test-model", "--profile", "research"])
        self.assertEqual(result.returncode, 0, result.stderr)
        args = json.loads(self.capture.read_text())["args"]
        self.assertEqual(args[args.index("--model") + 1], "test-model")
        self.assertEqual(args[args.index("--profile") + 1], "research")

    def test_bad_requests_do_not_launch_codex(self):
        for raw in ("invalid JSON", "[]", '{"schema":"other"}',
                    json.dumps({**REQUEST, "incumbent_source": ""}),
                    json.dumps({**REQUEST, "config": []})):
            with self.subTest(raw=raw):
                result = self.run_adapter(raw=raw)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertIn("Codex proposer:", result.stderr)
                self.assertFalse(self.capture.exists())

    def test_nonzero_cli_status_is_an_adapter_failure(self):
        result = self.run_adapter(mode="exit")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn("status 7", result.stderr)
        self.assertIn("stderr diagnostic", result.stderr)

    def test_missing_and_invalid_final_responses_are_rejected(self):
        for mode, message in (("missing", "did not write"), ("invalid", "not valid JSON"),
                              ("oversized_response", "output limit"), ("wrong_type", "nonempty Python"),
                              ("extra_key", "exactly source and hypothesis"), ("empty_source", "nonempty Python"),
                              ("large_source", "256 KiB"), ("empty_hypothesis", "8192 characters"),
                              ("large_hypothesis", "8192 characters")):
            with self.subTest(mode=mode):
                result = self.run_adapter(mode=mode)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertIn(message, result.stderr)
                capture = json.loads(self.capture.read_text())
                self.assertFalse(Path(capture["schema_path"]).exists())
                self.assertFalse(Path(capture["response_path"]).exists())

    def test_missing_cli_has_clear_error(self):
        result = subprocess.run([sys.executable, str(ADAPTER), "--codex-bin", str(self.directory / "absent")],
                                input=json.dumps(REQUEST), text=True, capture_output=True, cwd=ROOT, timeout=15)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn("Could not launch Codex CLI", result.stderr)


if __name__ == "__main__":
    unittest.main()
