"""Controller lifecycle tests with real solvers and deterministic timing fixtures.

The timing wrapper changes ONLY elapsed-time fields after real subprocess
execution and independent verification. Its synthetic speedups are test inputs,
not performance results; no test depends on noisy measured timing improvement.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from btcbench import research
from btcbench.runner import audit_results


ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "research/solver.py"
ADAPTER = ROOT / "examples/propose_candidate.py"


def read(path):
    return json.loads(Path(path).read_text())


@unittest.skipUnless(os.name == "posix", "Research controller uses POSIX file locks")
class ResearchCampaignTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.directory = self.root / "campaign"
        self.initial = research.initialize(
            self.directory, BASELINE, track="ecdlp-interval", bits=(2,),
            repeats=3, confirmation_repeats=3, timeout=2, budget=10000, memory_mb=256,
        )
        self.initial_sha = self.initial["incumbent_sha256"]

    def new_source(self, label):
        path = self.root / (label + ".py")
        path.write_text(BASELINE.read_text() + "\n# Controller test: " + label + "\n")
        return path

    def deterministic_timing(self, reject_confirmation=False):
        original = research.run_suite

        def run(suite, **kwargs):
            report = original(suite, **kwargs)
            role = kwargs["solver_name"]
            phase = kwargs.get("submission", {}).get("phase")
            elapsed = 0.4 if role == "incumbent" else 0.1
            if reject_confirmation and phase == "confirmation" and role == "candidate":
                elapsed = 0.8
            for record in report["records"]:
                record["wall_seconds"] = elapsed
            return report

        return patch.object(research, "run_suite", side_effect=run)

    def test_initialization_freezes_real_baseline_and_replayable_cases(self):
        status = research.status(self.directory)
        self.assertEqual(status["experiments_started"], 0)
        self.assertEqual(status["experiments_finished"], 0)
        self.assertTrue(status["harness_unchanged"])
        self.assertTrue(status["machine_unchanged"])
        frozen = Path(status["incumbent_path"])
        self.assertEqual(frozen.read_bytes(), BASELINE.read_bytes())
        self.assertEqual(hashlib.sha256(frozen.read_bytes()).hexdigest(), self.initial_sha)
        baseline = read(self.directory / "baseline.json")
        self.assertEqual(audit_results(baseline)["valid_solutions"], 3)
        self.assertEqual(baseline["suite"]["suite_id"], status["config"]["development_suite_id"])
        self.assertEqual(len(research._events(self.directory)), 1)
        self.assertIn("trial\tcandidate\tdecision", (self.directory / "results.tsv").read_text())

    def test_duplicate_source_is_logged_without_evaluation_or_promotion(self):
        with patch.object(research, "_phase", side_effect=AssertionError("Duplicate must not be timed")):
            result = research.evaluate(self.directory, BASELINE, "Unchanged source must not enter a timing lottery")
        self.assertEqual(result["decision"], "duplicate")
        self.assertIsNone(result["development"])
        self.assertIsNone(result["confirmation"])
        state = research.status(self.directory)
        self.assertEqual(state["incumbent_sha256"], self.initial_sha)
        self.assertEqual((state["experiments_started"], state["experiments_finished"], state["kept"]), (1, 1, 0))
        self.assertFalse((self.directory / "trials/0001/development").exists())

    def test_wrong_witness_cannot_win_with_a_self_declared_verified_flag(self):
        wrong = self.root / "wrong.py"
        wrong.write_text("import json\nprint(json.dumps({'answer': {'scalar': 0}, 'verified': True, 'metrics': {}}))\n")
        result = research.evaluate(self.directory, wrong, "A false scalar must fail independent verification")
        self.assertEqual(result["decision"], "discard")
        self.assertIn("invalid witness", result["reason"])
        self.assertIsNone(result["confirmation"])
        report = read(self.directory / "trials/0001/development/candidate.json")
        self.assertEqual(len(report["records"]), 3)
        self.assertTrue(all(record["status"] == "invalid" and not record["verified"] for record in report["records"]))
        self.assertEqual(audit_results(report)["valid_solutions"], 0)
        self.assertEqual(research.status(self.directory)["incumbent_sha256"], self.initial_sha)

    def test_keep_requires_paired_development_and_disjoint_fresh_confirmation(self):
        source = self.new_source("keep")
        candidate_sha = hashlib.sha256(source.read_bytes()).hexdigest()
        original_suite = research._suite
        generated = []

        def fresh(config, repeats, excluded=()):
            self.assertTrue((self.directory / "candidates" / (candidate_sha + ".py")).is_file())
            self.assertTrue((self.directory / "trials/0001/development/summary.json").is_file())
            generated.append(set(excluded))
            return original_suite(config, repeats, excluded)

        with self.deterministic_timing(), patch.object(research, "_suite", side_effect=fresh):
            result = research.evaluate(self.directory, source, "Exercise promotion with controlled timing inputs")
        self.assertEqual(result["decision"], "keep")
        self.assertEqual(result["development"]["speedup"], 4.0)
        self.assertEqual(result["confirmation"]["speedup"], 4.0)
        development = read(self.directory / "trials/0001/development/suite.json")
        confirmation = read(self.directory / "trials/0001/confirmation/suite.json")
        dev_ids = {case["case_id"] for case in development["cases"]}
        fresh_ids = {case["case_id"] for case in confirmation["cases"]}
        self.assertEqual(generated, [dev_ids])
        self.assertTrue(dev_ids.isdisjoint(fresh_ids))
        self.assertNotEqual(development["suite_id"], confirmation["suite_id"])
        for phase in ("development", "confirmation"):
            for role in ("incumbent", "candidate"):
                report = read(self.directory / "trials/0001" / phase / (role + ".json"))
                self.assertEqual(audit_results(report)["valid_solutions"], 3)
            orders = read(self.directory / "trials/0001" / phase / "order.json")
            self.assertEqual(len(orders), 3)
            self.assertEqual(orders[0]["order"], list(reversed(orders[1]["order"])))
            self.assertEqual(orders[0]["order"], orders[2]["order"])
        state = research.status(self.directory)
        self.assertEqual(state["incumbent_sha256"], candidate_sha)
        self.assertEqual(state["kept"], 1)
        self.assertIn("keep", research.render_report(self.directory))

    def test_confirmation_regression_discards_even_after_development_pass(self):
        source = self.new_source("confirmation_regression")
        with self.deterministic_timing(reject_confirmation=True):
            result = research.evaluate(self.directory, source, "Exercise an apparent gain that fails fresh confirmation")
        self.assertTrue(result["development"]["passes"])
        self.assertFalse(result["confirmation"]["passes"])
        self.assertEqual(result["decision"], "discard")
        self.assertTrue(result["reason"].startswith("Confirmation:"))
        self.assertEqual(research.status(self.directory)["incumbent_sha256"], self.initial_sha)

    def test_auto_adapter_obeys_experiment_cap_and_uses_updated_incumbent(self):
        source = self.new_source("static_proposal")
        command = [sys.executable, str(ADAPTER), "--candidate", str(source), "--hypothesis", "Static adapter lifecycle test"]
        with self.deterministic_timing():
            result = research.auto(self.directory, command, max_experiments=2, max_seconds=30, proposer_timeout=3)
        self.assertEqual(result["experiments"], 2)
        self.assertEqual(result["decisions"], ["keep", "duplicate"])
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["state"]["kept"], 1)
        self.assertEqual(result["state"]["experiments_finished"], 2)
        events = research._events(self.directory)
        self.assertEqual(events[-1]["kind"], "auto_finished")
        self.assertEqual(events[-1]["evaluated"], 2)
        starts = [event for event in events if event["kind"] == "trial_started"]
        self.assertEqual(starts[1]["incumbent_sha256"], starts[0]["candidate_sha256"])
        self.assertTrue(all(event["proposal_seconds"] > 0 for event in starts))
        self.assertFalse((self.directory / "trials/0002/development").exists())

    def test_auto_records_adapter_errors_and_stops_before_charging_a_retry(self):
        commands = (
            [sys.executable, "-c", "print('not JSON')"],
            [sys.executable, "-c", "print('{\"source\": 1, \"hypothesis\": \"bad\"}')"],
            [sys.executable, "-c", "raise RuntimeError('adapter fixture failed')"],
            [sys.executable, "-c", "import time; time.sleep(10)"],
        )
        for command in commands:
            with self.subTest(command=command):
                result = research.auto(self.directory, command, max_experiments=3,
                                       max_seconds=10, proposer_timeout=0.1)
                self.assertEqual(result["experiments"], 0)
                self.assertEqual(len(result["errors"]), 1)
                self.assertEqual(result["state"]["incumbent_sha256"], self.initial_sha)
                self.assertEqual(result["state"]["experiments_started"], 0)
        events = research._events(self.directory)
        self.assertEqual(sum(event["kind"] == "proposal_failed" for event in events), len(commands))
        self.assertEqual(sum(event["kind"] == "auto_finished" for event in events), len(commands))

    def test_auto_stops_at_time_allowance_before_starting_a_proposer(self):
        with patch.object(research, "_propose", side_effect=AssertionError("No time for a complete trial")):
            result = research.auto(self.directory, [sys.executable, "unused.py"],
                                   max_experiments=3, max_seconds=0.01, proposer_timeout=1)
        self.assertEqual(result["experiments"], 0)
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["state"]["experiments_started"], 0)

    def test_interruption_preserves_partial_evidence_and_resumes_without_promotion(self):
        source = self.new_source("interrupted")

        def interrupt_after_one_record(_):
            raise KeyboardInterrupt("controller interruption fixture")

        with self.assertRaises(KeyboardInterrupt):
            research.evaluate(self.directory, source, "Interrupted candidate must not be promoted", progress=interrupt_after_one_record)
        state = research.status(self.directory)
        self.assertEqual(state["pending"], ["0001"])
        self.assertEqual(state["incumbent_sha256"], self.initial_sha)
        partial = self.directory / "trials/0001/development/partial.json"
        before = partial.read_bytes()
        self.assertEqual(sum(len(rows) for rows in read(partial)["records"].values()), 1)
        result = research.evaluate(self.directory, BASELINE, "Resume using the unchanged incumbent")
        self.assertEqual(result["decision"], "duplicate")
        state = research.status(self.directory)
        self.assertEqual(state["pending"], [])
        self.assertEqual(state["experiments_finished"], 2)
        self.assertEqual([row["decision"] for row in state["recent"]], ["interrupted", "duplicate"])
        self.assertEqual(state["incumbent_sha256"], self.initial_sha)
        self.assertEqual(partial.read_bytes(), before)

    def test_changed_harness_configuration_and_frozen_source_are_rejected(self):
        with patch.object(research, "source_digest", return_value="0" * 64):
            with self.assertRaisesRegex(ValueError, "Trusted harness changed"):
                research.evaluate(self.directory, BASELINE, "Changed harness is a different campaign")
            self.assertFalse(research.status(self.directory)["harness_unchanged"])
        config_path = self.directory / "config.json"
        original = config_path.read_text()
        config = json.loads(original)
        config["budget"] += 1
        config_path.write_text(json.dumps(config))
        with self.assertRaisesRegex(ValueError, "configuration changed"):
            research.status(self.directory)
        config_path.write_text(original)
        frozen = Path(self.initial["incumbent_path"])
        frozen.chmod(0o644)
        frozen.write_text(frozen.read_text() + "\n# Changed after freezing\n")
        with self.assertRaisesRegex(ValueError, "Frozen candidate was modified"):
            research.evaluate(self.directory, BASELINE, "Do not trust a modified snapshot")
        self.assertEqual(research.status(self.directory)["experiments_started"], 0)


class StaticProposalAdapterTests(unittest.TestCase):
    def test_one_request_one_response_and_schema_validation(self):
        command = [sys.executable, str(ADAPTER), "--candidate", str(BASELINE), "--hypothesis", "No API needed"]
        result = subprocess.run(command, input=json.dumps({"schema": "btcbench-proposal-v1", "iteration": 1}),
                                text=True, capture_output=True, timeout=3)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"source": BASELINE.read_text(), "hypothesis": "No API needed"})
        result = subprocess.run(command, input="{}", text=True, capture_output=True, timeout=3)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
