"""Adversarial bookkeeping checks independent of solver implementation details."""

import copy
import unittest
from unittest.mock import patch

from btcbench import ecc
from btcbench.leaderboard import summarize
from btcbench.protocol import RESULT_SCHEMA, SUITE_SCHEMA, digest, generate
from btcbench.runner import audit_results


def report_fixture():
    # Distinct known targets make every failure in these tests deterministic.
    with patch.object(ecc.secrets, "randbelow", side_effect=[0, 1]):
        cases = [generate("ecdlp-toy", 8), generate("ecdlp-toy", 8)]
    suite = {"schema": SUITE_SCHEMA, "name": "audit-fixture", "repeats": 2,
             "cases": cases, "suite_id": digest(cases)}
    records = [
        {"case_id": c["case_id"], "track": c["track"], "parameters": c["parameters"],
         "solver": "fixture", "status": "solved", "verified": True,
         "wall_seconds": 0.1, "answer": {"scalar": i + 1},
         "declared_metrics": {"group_additions": i + 1}}
        for i, c in enumerate(cases)
    ]
    return {"schema": RESULT_SCHEMA, "suite": suite, "records": records,
            "settings": {"budget": 100, "timeout_seconds": 1, "memory_mb": 128},
            "trial_plan": [{"case_id": c["case_id"], "solver": "fixture"} for c in cases],
            "harness_sha256": "test-fixture", "machine": {"cpu": "test", "python": "test", "system": "test"}}


class AuditBoundaryTests(unittest.TestCase):
    def test_valid_fixture_and_wrong_witness(self):
        report = report_fixture()
        self.assertEqual(audit_results(report)["valid_solutions"], 2)
        report["records"][0]["answer"]["scalar"] = 0
        with self.assertRaises(ValueError):
            audit_results(report)

    def test_deleted_trial_is_rejected(self):
        report = report_fixture()
        report["records"].pop()
        with self.assertRaises(ValueError):
            audit_results(report)

    def test_cherry_picked_plan_cannot_rank_as_complete_cell(self):
        report = report_fixture()
        report["records"].pop()
        report["trial_plan"].pop()
        # This is a syntactically consistent local partial run, not full coverage.
        audit_results(report)
        row = summarize([report])[0]["rows"][0]
        self.assertFalse(row["rankable"])
        self.assertEqual((row["solved"], row["expected"], row["attempted"]), (1, 2, 1))
        self.assertAlmostEqual(row["par2_seconds"], 1.05)
        self.assertIsNone(row["declared_work_per_success"])

    def test_failure_cost_is_not_discarded(self):
        report = report_fixture()
        record = report["records"][1]
        record.update(status="unsolved", verified=False, answer=None, wall_seconds=0.01)
        record["declared_metrics"]["group_additions"] = 99
        row = summarize([report])[0]["rows"][0]
        self.assertEqual(row["solved"], 1)
        self.assertEqual(row["declared_work_per_success"], 100)
        self.assertAlmostEqual(row["par2_seconds"], 1.05)

    def test_duplicate_rows_and_reports_rejected(self):
        report = report_fixture()
        duplicate = copy.deepcopy(report)
        duplicate["records"].append(copy.deepcopy(duplicate["records"][0]))
        with self.assertRaises(ValueError):
            audit_results(duplicate)
        with self.assertRaises(ValueError):
            summarize([report, copy.deepcopy(report)])

    def test_nonfinite_negative_and_boolean_time_rejected(self):
        for value in (-1, float("nan"), float("inf"), True):
            with self.subTest(value=value):
                report = report_fixture()
                report["records"][0]["wall_seconds"] = value
                with self.assertRaises(ValueError):
                    audit_results(report)

    def test_unusable_declared_counts_never_become_score(self):
        for value in (-1, float("nan"), float("inf"), True, "0", None):
            with self.subTest(value=value):
                report = report_fixture()
                report["records"][0]["declared_metrics"]["group_additions"] = value
                self.assertIsNone(summarize([report])[0]["rows"][0]["declared_work_per_success"])

    def test_different_verifier_versions_do_not_share_ranking(self):
        first = report_fixture()
        second = copy.deepcopy(first)
        second["harness_sha256"] = "different-verifier"
        self.assertEqual(len(summarize([first, second])), 2)

    def test_content_tampering_requires_new_suite_identity(self):
        report = report_fixture()
        report["suite"]["cases"][0]["instance"]["public_key"][0] += 1
        with self.assertRaises(ValueError):
            audit_results(report)


if __name__ == "__main__":
    unittest.main()
