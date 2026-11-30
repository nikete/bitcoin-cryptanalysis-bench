"""Independent checks of promotion boundaries and interruption recovery."""
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from btcbench import research
from btcbench.protocol import RESULT_SCHEMA, SUITE_SCHEMA, digest, generate, solve


def paired_reports(bits=(8, 12), repeats=3):
    cases = []
    seen = set()
    for level in bits:
        for _ in range(repeats):
            case = generate("ecdlp-interval", level)
            while case["case_id"] in seen:
                case = generate("ecdlp-interval", level)
            seen.add(case["case_id"])
            cases.append(case)
    suite = {"schema": SUITE_SCHEMA, "cases": cases, "suite_id": digest(cases)}
    reports = []
    for role in ("incumbent", "candidate"):
        records = []
        for case in cases:
            answer = solve(case, "bsgs", 100000)["answer"]
            records.append({"case_id": case["case_id"], "track": case["track"],
                            "parameters": case["parameters"], "solver": role,
                            "status": "solved", "verified": True,
                            "wall_seconds": 1.0, "answer": answer})
        reports.append({"schema": RESULT_SCHEMA, "suite": suite,
                        "settings": {"timeout_seconds": 10.0, "budget": 100000},
                        "machine": {"cpu": "synthetic-timing-unit-test"},
                        "harness_sha256": "synthetic",
                        "trial_plan": [{"case_id": c["case_id"], "solver": role} for c in cases],
                        "records": records})
    config = {"max_cell_regression": 1.05, "min_speedup": 1.05,
              "bootstrap_samples": 400, "bootstrap_percentile": 0.05}
    return *reports, config


def mark_unsolved(record, status="unsolved", wall=0.01):
    record.update(status=status, verified=False, answer=None, wall_seconds=wall)


class ResearchPromotionAudit(unittest.TestCase):
    def test_strong_overall_speedup_cannot_hide_cell_regression(self):
        incumbent, candidate, config = paired_reports()
        for record in candidate["records"][:3]:
            record["wall_seconds"] = 2.0
        for record in candidate["records"][3:]:
            record["wall_seconds"] = 0.1
        summary = research.compare(incumbent, candidate, config)
        self.assertGreater(summary["speedup"], 2.0)
        self.assertFalse(summary["passes"])
        self.assertIn("per-cell", summary["reason"])

    def test_more_total_solutions_cannot_hide_lost_cell_solutions(self):
        incumbent, candidate, config = paired_reports()
        mark_unsolved(incumbent["records"][3])
        mark_unsolved(incumbent["records"][4])
        mark_unsolved(candidate["records"][0])
        summary = research.compare(incumbent, candidate, config)
        self.assertTrue(summary["more_solved"])
        self.assertFalse(summary["passes"])
        self.assertIn("fewer cases", summary["reason"])

    def test_incumbent_crash_does_not_count_as_candidate_win(self):
        incumbent, candidate, config = paired_reports()
        mark_unsolved(incumbent["records"][0], status="error")
        for record in candidate["records"]:
            record["wall_seconds"] = 0.1
        summary = research.compare(incumbent, candidate, config)
        self.assertTrue(summary["more_solved"])
        self.assertFalse(summary["passes"])
        self.assertIn("crash", summary["reason"])

    def test_fast_null_answers_do_not_win_against_timeouts(self):
        incumbent, candidate, config = paired_reports()
        for record in incumbent["records"]:
            mark_unsolved(record, status="timeout", wall=10.0)
        for record in candidate["records"]:
            mark_unsolved(record, wall=0.00001)
        summary = research.compare(incumbent, candidate, config)
        self.assertEqual(summary["speedup"], 1.0)
        self.assertFalse(summary["passes"])

    def test_bad_witness_cannot_be_promoted_on_claimed_speed(self):
        incumbent, candidate, config = paired_reports()
        candidate["records"][0]["answer"] = {}
        for record in candidate["records"]:
            record["wall_seconds"] = 0.1
        with self.assertRaisesRegex(ValueError, "verification"):
            research.compare(incumbent, candidate, config)

    def test_different_resource_caps_cannot_be_compared(self):
        incumbent, candidate, config = paired_reports()
        candidate["settings"] = {**candidate["settings"], "timeout_seconds": 1.0}
        with self.assertRaisesRegex(ValueError, "matching settings"):
            research.compare(incumbent, candidate, config)

    def test_bootstrap_retains_pairing_in_high_variance_cases(self):
        incumbent, candidate, config = paired_reports(repeats=5)
        # Instance difficulty varies by four orders of magnitude, but the
        # candidate is exactly twice as fast on every matching instance.
        # Unpaired resampling would invent substantial instance-mix noise.
        for index, (old, new) in enumerate(zip(incumbent["records"], candidate["records"])):
            old["wall_seconds"] = 10 ** ((index % 5) - 4)
            new["wall_seconds"] = old["wall_seconds"] / 2
        summary = research.compare(incumbent, candidate, config)
        self.assertTrue(summary["passes"])
        self.assertAlmostEqual(summary["paired_bootstrap_lower"], 2.0)


class ResearchRecoveryAudit(unittest.TestCase):
    def test_interruption_before_start_event_does_not_poison_next_trial(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            baseline = root / "baseline.py"
            candidate = root / "candidate.py"
            baseline.write_text('print(\'{"answer": null}\')\n')
            candidate.write_text('# different candidate\nprint(\'{"answer": null}\')\n')
            campaign = root / "campaign"
            research.initialize(campaign, baseline, bits=(8,), repeats=3,
                                confirmation_repeats=3, timeout=1.0)
            real_append = research._append

            def interrupted_append(directory, **event):
                if event["kind"] == "trial_started":
                    raise KeyboardInterrupt("simulated interruption before durable start")
                return real_append(directory, **event)

            with mock.patch.object(research, "_append", side_effect=interrupted_append):
                with self.assertRaises(KeyboardInterrupt):
                    research.evaluate(campaign, candidate, "Test crash boundary")

            rejected = {"passes": False, "reason": "controlled rejection", "speedup": 1.0}
            with mock.patch.object(research, "_phase", return_value=rejected):
                decision = research.evaluate(campaign, candidate, "Retry after interruption")
            self.assertEqual(decision["decision"], "discard")
            self.assertEqual(research.status(campaign)["experiments_finished"], 1)

    def test_existing_orphan_trial_directory_is_preserved_and_skipped(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            baseline = root / "baseline.py"
            candidate = root / "candidate.py"
            baseline.write_text('print(\'{"answer": null}\')\n')
            candidate.write_text('# different candidate\nprint(\'{"answer": null}\')\n')
            campaign = root / "campaign"
            research.initialize(campaign, baseline, bits=(8,), repeats=3,
                                confirmation_repeats=3, timeout=1.0)
            orphan = campaign / "trials" / "0001"
            orphan.mkdir(parents=True)
            evidence = orphan / "evidence.txt"
            evidence.write_text("retained partial research")
            rejected = {"passes": False, "reason": "controlled rejection", "speedup": 1.0}
            with mock.patch.object(research, "_phase", return_value=rejected):
                decision = research.evaluate(campaign, candidate, "Continue around orphan")
            self.assertEqual(decision["trial"], "0002")
            self.assertEqual(evidence.read_text(), "retained partial research")

    def test_modified_snapshot_is_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            sha = research._snapshot(root, 'print(\'{"answer": null}\')\n')
            path = root / "candidates" / (sha + ".py")
            path.chmod(0o644)
            path.write_text("print('changed')\n")
            with self.assertRaisesRegex(ValueError, "modified"):
                research._candidate(root, sha)


if __name__ == "__main__":
    unittest.main()
