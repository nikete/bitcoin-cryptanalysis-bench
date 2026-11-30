"""Upstream schema, evidence-tier, provenance and failure-boundary checks."""
import copy
import json
import tempfile
import unittest
from unittest import mock

from observatory import upstream


ECDSA = upstream.DEFAULT_TARGETS[0]["benchmark_id"]
CURVE = upstream.DEFAULT_TARGETS[1]["benchmark_id"]
HASH = upstream.DEFAULT_TARGETS[2]["benchmark_id"]


def benchmark(project="hashsmash"):
    bid = {"ecdsafail": ECDSA, "curvesmash": CURVE, "hashsmash": HASH}[project]
    return {"id": bid, "sourceUrl": sorted(upstream.PROJECT_REPOSITORIES[project])[-1],
            "trackName": {"ecdsafail": None, "curvesmash": "secp256k1-ecdlp", "hashsmash": "sha256"}[project],
            "activeEvaluationId": None if project == "ecdsafail" else "evaluator-1",
            "sourceRef": "a" * 40, "mode": "scalar" if project == "ecdsafail" else "pareto"}


def submission(project="hashsmash"):
    bid = benchmark(project)["id"]
    metrics = {"rounds": 39, "timeLog2": 110, "memoryLog2Bytes": 30,
               "familyId": "sha256", "targetProfile": "sha256-r39-prefix-v1",
               "attackClass": "ordinary-collision", "successProbability": .39,
               "humanAccepted": False, "costModelId": "work-v1",
               "scoringPolicyId": "time-memory-v1", "scoringPolicySha256": "1" * 64,
               "targetConfigSha256": "2" * 64, "judgeConfigSha256": "3" * 64}
    row = {"id": "submission-1", "benchmarkId": bid, "status": "review",
           "officialScore": 39, "officialMetrics": metrics, "evaluationId": "evaluator-1",
           "evaluatedCommitSha": "b" * 40, "evaluationSourceRef": "a" * 40,
           "createdAt": "2026-10-01T10:00:00Z", "updatedAt": "2026-10-02T10:00:00Z",
           "note": "NEVER_EXPORT_CLAIM_BODY_OR_INSTRUCTIONS",
           "evaluation": {"evaluationId": "evaluator-1", "validityVersionId": "validity-1",
               "publishedAt": "2026-10-02T10:00:00Z", "human": None,
               "scores": {"values": [39, 120], "evidence": {"evaluatorId": "evaluator-1", "policyVersionId": "policy-1",
                   "evaluatedAt": "2026-10-02T09:00:00Z", "commitSha": "b" * 40, "sourceRef": "a" * 40}},
               "validity": {"valid": True, "reason": "NEVER_EXPORT_CLAIM_BODY_OR_INSTRUCTIONS"}}}
    if project == "curvesmash":
        row["officialScore"] = 125.5
        row["officialMetrics"] = None
        row["evaluation"]["scores"]["values"] = [125.5]
    elif project == "ecdsafail":
        row.update(officialScore=16, officialMetrics={"qubits": 2, "toffoli": 8},
                   evaluationId=None, evaluation=None, status="accepted", promotionStatus="promoted",
                   scorePublishedAt="2026-10-02T10:00:00Z")
    return row


def normalize(project, rows, b=None, **kwargs):
    b = b or benchmark(project)
    return upstream.normalize_benchmark(b, rows, project, "f" * 64,
        "https://api.yukon.org/api/benchmarks/" + b["id"] + "/submissions", **kwargs)


class UpstreamNormalizationTests(unittest.TestCase):
    def test_hash_pareto_first_objective_is_rounds_not_cost(self):
        rows, _, errors = normalize("hashsmash", [submission()])
        self.assertEqual(errors, [])
        by_metric = {row["metric"]: row for row in rows}
        self.assertEqual(by_metric["rounds"]["value"], 39)
        self.assertEqual(by_metric["time_log2"]["value"], 110)
        self.assertEqual(by_metric["normalized_time_memory_log2"]["value"], 120)
        self.assertEqual(by_metric["rounds"]["details"]["normalized_time_memory_log2"], 120)
        self.assertTrue(by_metric["rounds"]["details"]["full_output"])
        self.assertNotIn("NEVER_EXPORT", json.dumps(rows))

    def test_human_acceptance_overrides_stale_metric_and_is_not_backdated(self):
        row = submission()
        row["status"] = "accepted"
        row["evaluation"]["human"] = {"decision": "accept", "reviewedAt": "2026-10-15T12:00:00Z"}
        rows, _, errors = normalize("hashsmash", [row])
        self.assertFalse(errors)
        self.assertTrue(all(r["status"] == "accepted" and r["date"] == "2026-10-15" for r in rows))
        self.assertTrue(all(r["evidence_kind"] == "human-reviewed-analytic-claim" for r in rows))
        self.assertEqual(rows[0]["source"]["score_published_at"], "2026-10-02T10:00:00Z")
        historical, _, _ = normalize("hashsmash", [row], as_of="2026-10-10")
        self.assertEqual(historical, [])

    def test_human_rejection_overrides_valid_ai_score(self):
        row = submission()
        row["evaluation"]["human"] = {"decision": "reject", "reviewedAt": "2026-10-15T12:00:00Z"}
        rows, _, _ = normalize("hashsmash", [row])
        self.assertTrue(all(r["status"] == "rejected" for r in rows))
        self.assertTrue(all(r["date"] == "2026-10-15" for r in rows))
        without, _, _ = normalize("hashsmash", [row], include_rejected=False)
        self.assertEqual(without, [])

    def test_content_ids_ignore_fetch_snapshot_but_track_status_revisions(self):
        row = submission("curvesmash")
        initial, _, _ = normalize("curvesmash", [row])
        other_raw, _, _ = upstream.normalize_benchmark(benchmark("curvesmash"), [row], "curvesmash", "0" * 64,
            "https://api.yukon.org/api/benchmarks/" + CURVE + "/submissions")
        self.assertEqual(initial[0]["observation_id"], other_raw[0]["observation_id"])
        row["evaluation"]["human"] = {"decision": "accept", "reviewedAt": "2026-10-15T12:00:00Z"}
        accepted, _, _ = normalize("curvesmash", [row])
        self.assertEqual(initial[0]["record_key"], accepted[0]["record_key"])
        self.assertNotEqual(initial[0]["observation_id"], accepted[0]["observation_id"])

    def test_cohort_depends_on_evaluator_not_candidate_or_repository_head(self):
        row = submission("curvesmash")
        first, _, _ = normalize("curvesmash", [row])
        row["evaluatedCommitSha"] = "c" * 40
        row["evaluationSourceRef"] = "d" * 40
        second, _, _ = normalize("curvesmash", [row])
        self.assertEqual(first[0]["cohort_id"], second[0]["cohort_id"])
        row["evaluationId"] = "evaluator-2"
        third, _, _ = normalize("curvesmash", [row])
        self.assertNotEqual(first[0]["cohort_id"], third[0]["cohort_id"])

    def test_missing_curve_success_is_not_invented_from_required_threshold(self):
        rows, _, _ = normalize("curvesmash", [submission("curvesmash")])
        self.assertIsNone(rows[0]["details"]["success"])
        self.assertEqual(rows[0]["details"]["required_success_probability"], .39)
        self.assertEqual(rows[0]["status"], "ai-qualified")

    def test_circuit_nonimprovement_is_evaluated_not_a_failed_mathematical_claim(self):
        row = submission("ecdsafail")
        row.update(status="rejected", promotionStatus=None, rejectionReason="score did not improve current best")
        rows, challenge, errors = normalize("ecdsafail", [row])
        self.assertFalse(errors)
        self.assertEqual(rows[0]["status"], "evaluated")
        self.assertEqual(rows[0]["value"], 4.0)
        self.assertEqual(rows[0]["metric_scale"], "log2")
        self.assertTrue(challenge["warnings"])
        self.assertEqual(rows[0]["details"]["upstream_status"], "rejected")

    def test_baseline_uses_catalog_provenance_and_opening_date(self):
        b = benchmark("ecdsafail")
        b.update(baselineScore=32, baselineMetrics={"qubits": 4, "toffoli": 8},
                 openedAt="2026-05-30T07:19:21Z", updatedAt="2026-11-30T10:00:00Z")
        rows, _, _ = normalize("ecdsafail", [], b=b, catalog_raw_sha256="9" * 64)
        self.assertEqual(rows[0]["raw_sha256"], "9" * 64)
        self.assertEqual(rows[0]["source"]["url"], "https://api.yukon.org/api/benchmarks")
        self.assertEqual(rows[0]["date"], "2026-05-30")
        self.assertEqual(rows[0]["value"], 5.0)

    def test_missing_timestamp_and_nonfinite_metric_are_reported(self):
        row = submission("curvesmash")
        row["evaluation"]["publishedAt"] = None
        row["evaluation"]["scores"]["evidence"]["evaluatedAt"] = None
        rows, _, errors = normalize("curvesmash", [row])
        self.assertEqual(rows, [])
        self.assertEqual(len(errors), 1)
        row = submission()
        row["officialMetrics"]["timeLog2"] = float("inf")
        rows, _, errors = normalize("hashsmash", [row])
        self.assertEqual(rows, [])
        self.assertEqual(len(errors), 1)

    def test_duplicate_identity_is_not_silently_overwritten(self):
        row = submission()
        with self.assertRaisesRegex(ValueError, "unique"):
            normalize("hashsmash", [row, copy.deepcopy(row)])

    def test_hash_round_65_and_negative_work_are_invalid(self):
        for field, value in (("rounds", 65), ("timeLog2", -1), ("memoryLog2Bytes", -1)):
            with self.subTest(field=field):
                row = submission()
                row["officialMetrics"][field] = value
                if field == "rounds":
                    row["officialMetrics"]["targetProfile"] = "sha256-r65-prefix-v1"
                    row["evaluation"]["scores"]["values"][0] = 65
                rows, _, errors = normalize("hashsmash", [row])
                self.assertEqual(rows, [])
                self.assertEqual(len(errors), 1)

    def test_challenge_exposes_live_admission_and_source_dates(self):
        b = benchmark()
        b.update(submissionAdmission={"acceptedRoundCounts": [39, 40]},
                 openedAt="2026-10-12T05:43:11Z", createdAt="2026-10-12T05:41:57Z")
        _, challenge, _ = normalize("hashsmash", [], b=b)
        self.assertEqual(challenge["admission"], {"acceptedRoundCounts": [39, 40]})
        self.assertEqual(challenge["opened_at"], "2026-10-12T05:43:11Z")

    def test_hash_raw_round_series_has_one_family_cohort_but_costs_are_separate(self):
        a = submission()
        b = copy.deepcopy(a)
        b["id"] = "submission-2"
        b["officialMetrics"].update(rounds=40, targetProfile="sha256-r40-prefix-v1", targetConfigSha256="4" * 64)
        b["evaluation"]["scores"]["values"] = [40, 120]
        rows, _, errors = normalize("hashsmash", [a, b])
        self.assertFalse(errors)
        rounds = [r for r in rows if r["metric"] == "rounds"]
        self.assertEqual(rounds[0]["cohort_id"], rounds[1]["cohort_id"])
        costs = [r for r in rows if r["metric"] == "normalized_time_memory_log2"]
        self.assertNotEqual(costs[0]["series_id"], costs[1]["series_id"])


class UpstreamCollectionTests(unittest.TestCase):
    def test_failed_or_paginated_feed_cannot_replace_previous_complete_snapshot(self):
        catalog = {"benchmarks": [benchmark("ecdsafail"), benchmark("curvesmash")]}
        manifest = {"fetched_at": "2026-11-30T12:00:00Z", "raw_sha256": "f" * 64,
                    "raw_path": "raw/test.json.gz", "api_url": "https://api.yukon.org/api/benchmarks", "bytes": 100}

        def fake_fetch(url, *args):
            if url.endswith("/api/benchmarks"):
                return catalog, manifest
            if ECDSA in url:
                return {"submissions": [submission("ecdsafail")]}, {**manifest, "api_url": url}
            return {"submissions": [submission("curvesmash")], "nextCursor": "another-page"}, {**manifest, "api_url": url}

        config = {"sources": [{"targets": upstream.DEFAULT_TARGETS[:2]}]}
        with tempfile.TemporaryDirectory() as cache, mock.patch.object(upstream, "_fetch_json", side_effect=fake_fetch):
            result = upstream.collect(config, cache)
        manifests = {m.get("benchmark_id"): m for m in result["sources"]}
        self.assertTrue(manifests[ECDSA]["success"] and manifests[ECDSA]["complete"])
        self.assertFalse(manifests[CURVE]["success"] or manifests[CURVE]["complete"])
        self.assertEqual(len(result["errors"]), 1)
        self.assertTrue(all(row["project"] == "ecdsafail" for row in result["observations"]))

    def test_public_fetch_allowlist_cannot_be_used_for_code_or_private_endpoints(self):
        for url in ("http://api.yukon.org/api/benchmarks", "https://localhost/api/benchmarks",
                    "https://api.yukon.org/yukon/install.sh", "https://api.yukon.org/api/benchmarks/../secrets",
                    "https://api.yukon.org/api/benchmarks?token=secret"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                upstream._check_url(url)
        upstream._check_url("https://api.yukon.org/api/benchmarks/" + ECDSA + "/submissions")


if __name__ == "__main__":
    unittest.main()
