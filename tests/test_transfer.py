"""Semantic transfer gates: external claims must never masquerade as local runs."""
import copy
import math
import unittest

from observatory.transfer import assess_transfer, derive_observations


def observation(project, track, metric, value, unit, **details):
    return {
        "project": project, "benchmark_id": "test-benchmark", "track": track,
        "series_id": f"{project}:{track}:{metric}", "cohort_id": "protected-v1",
        "date": "2026-11-30T12:00:00Z", "value": value, "unit": unit,
        "direction": "+" if metric == "rounds" else "-", "status": "accepted",
        "evidence_kind": "human-reviewed-analytic-claim",
        "source": {"url": "https://example.org/result", "repo": "https://github.com/example/repo",
                   "commit": "a" * 40, "submission_id": "one", "evaluation_id": "eval-v1"},
        "details": details,
    }


class TransferPolicyTests(unittest.TestCase):
    def sha(self):
        return observation("hashsmash", "sha256", "rounds", 38, "rounds",
                           model="classical", property="collision", rounds=38,
                           standard_iv=True, full_output=True,
                           message_domain="arbitrary finite complete messages")

    def curve(self):
        return observation("curvesmash", "secp256k1-ecdlp", "time_log2", 120,
                           "log2(target-group-operation equivalents)",
                           model="classical", property="ecdlp", curve="secp256k1",
                           target_scope="unrestricted-production", success=0.39)

    def quantum(self):
        row = observation("ecdsafail", "secp256k1-point-addition", "qubit_toffoli_product",
                          1_000_000_000, "logical-qubits * executed-Toffoli",
                          model="quantum", property="point-addition", curve="secp256k1", interface="classical-offset")
        row.update(status="evaluated", evidence_kind="executed-circuit-evaluator")
        return row

    def test_complete_inner_collision_lifts_only_its_domain_and_rounds(self):
        result = assess_transfer(self.sha())
        self.assertEqual(result["route"], "benchmark-extension")
        self.assertEqual(result["related_local_tracks"], ["sha256d-collision"])
        self.assertFalse(result["local_leaderboard_eligible"])
        self.assertFalse(result["production_claim"])
        derived, = result["derived_observations"]
        self.assertEqual(derived["value"], 38)
        self.assertEqual(derived["details"]["outer_rounds"], 64)
        self.assertEqual(derived["details"]["message_domain"], "arbitrary finite complete messages")
        self.assertFalse(derived["details"]["local_message_domain_compatible"])
        self.assertEqual(derived["evidence_kind"], "human-reviewed-analytic-claim")
        self.assertEqual(derive_observations(derived), [])

    def test_free_start_truncated_compression_preimage_and_invalid_rounds_do_not_lift(self):
        variants = [dict(standard_iv=False), dict(full_output=False), dict(compression_only=True),
                    dict(attack_class="near-collision"), dict(output_bits=128),
                    dict(property="preimage"), dict(rounds=0), dict(rounds=65), dict(rounds=True)]
        for change in variants:
            with self.subTest(change=change):
                row = self.sha()
                row["details"].update(change)
                self.assertEqual(derive_observations(row), [])
        row = self.sha()
        del row["details"]["standard_iv"]
        self.assertEqual(derive_observations(row), [])

    def test_time_memory_metric_is_not_silently_double_hash_work(self):
        row = self.sha()
        row.update(series_id="hashsmash:sha256:normalized_time_memory_log2", value=60,
                   unit="normalized time-memory log2")
        self.assertEqual(derive_observations(row), [])

    def test_full_round_coverage_does_not_establish_practical_attack(self):
        row = self.sha()
        row["details"]["rounds"] = row["value"] = 64
        derived, = derive_observations(row)
        self.assertTrue(derived["details"]["full_round_primitive_coverage"])
        self.assertFalse(derived["practical_attack_established"])
        self.assertEqual(derived["details"]["threshold_kind"], "round-coverage-only")

    def test_accepted_production_classical_bound_preserves_cost_scope(self):
        row = self.curve()
        result = assess_transfer(row)
        self.assertTrue(result["production_claim"])
        self.assertEqual(result["production_claim_kind"], "reviewed-analytical-bound")
        self.assertFalse(result["practical_attack_established"])
        derived, = result["derived_observations"]
        self.assertEqual((derived["value"], derived["unit"]), (row["value"], row["unit"]))
        self.assertEqual(derived["details"]["scenario_threshold"], 80)
        self.assertEqual(derived["source"], row["source"])

    def test_interval_toy_other_curves_and_low_success_do_not_create_full_secp_bound(self):
        for change in (dict(target_scope="interval"), dict(curve="P-256"), dict(success=0.1)):
            with self.subTest(change=change):
                row = self.curve()
                row["details"].update(change)
                self.assertEqual(derive_observations(row), [])
        row = self.curve()
        row["track"] = "p256-ecdlp"
        self.assertEqual(derive_observations(row), [])

    def test_ai_review_and_rejection_are_not_human_acceptance(self):
        for row in (self.sha(), self.curve()):
            for status, evidence in (("review", "ai-reviewed-analytic-claim"),
                                     ("rejected", "rejected-analytic-claim")):
                row.update(status=status, evidence_kind=evidence)
                result = assess_transfer(row)
                self.assertFalse(result["metric_import_eligible"])
                self.assertEqual(result["derived_observations"], [])

    def test_quantum_component_has_no_full_shor_or_classical_threshold(self):
        result = assess_transfer(self.quantum())
        self.assertTrue(result["metric_import_eligible"])
        self.assertEqual(result["related_local_tracks"], [])
        self.assertFalse(result["production_claim"])
        derived, = result["derived_observations"]
        self.assertEqual(derived["details"]["scenario_threshold"], 100_000_000)
        self.assertIsNone(derived["details"]["full_attack_threshold"])
        self.assertEqual(derived["details"]["interface"], "classical-offset")
        row = self.quantum()
        row["series_id"] = "ecdsafail:secp256k1-point-addition:qubits"
        self.assertEqual(derive_observations(row), [])
        for change in (dict(property="full-shor"), dict(curve="P-256")):
            row = self.quantum()
            row["details"].update(change)
            self.assertEqual(derive_observations(row), [])

    def test_adapter_metric_aliases_preserve_logarithmic_units_and_thresholds(self):
        row = self.quantum()
        row.update(metric="log2-qubit-toffoli", series_id="ecdsafail:point-add:log2-qubit-toffoli",
                   value=math.log2(1_000_000_000), unit="log2(qubits * Toffoli)")
        row["details"]["qubit_toffoli_product"] = 1_000_000_000
        derived, = derive_observations(row)
        self.assertEqual(derived["value"], row["value"])
        self.assertEqual(derived["details"]["scenario_threshold"], math.log2(100_000_000))
        self.assertEqual(derived["details"]["component_budget_qubit_toffoli"], 100_000_000)
        row.update(metric="qubit_toffoli_product", metric_scale="log2")
        self.assertEqual(derive_observations(row)[0]["value"], row["value"])
        row["unit"] = "qubits * Toffoli"
        self.assertEqual(derive_observations(row), [])
        row = self.curve()
        row["series_id"] = "curvesmash:secp256k1-ecdlp:time-log2"
        row["details"].pop("success")
        row["details"]["required_success_probability"] = 0.39
        derived, = derive_observations(row)
        self.assertNotIn("success", derived["details"])
        self.assertEqual(derived["details"]["required_success_probability"], 0.39)

    def test_pinned_artifact_routes_to_review_and_preserves_licenses(self):
        row = self.curve()
        row["license"] = {"spdx": "Apache-2.0", "notice_path": "NOTICE"}
        row["attribution"] = {"author": "Research contributor", "changes": "none"}
        row["details"]["artifacts"] = [{"kind": "solver-source", "url": "https://example.org/solver.py",
                                        "sha256": "b" * 64, "license": row["license"]}]
        before = copy.deepcopy(row)
        result = assess_transfer(row)
        self.assertEqual(result["route"], "executable-candidate-review")
        self.assertTrue(result["code_import_requires_review"])
        self.assertFalse(result["local_leaderboard_eligible"])
        self.assertEqual(result["license"], row["license"])
        self.assertEqual(result["derived_observations"][0]["attribution"], row["attribution"])
        self.assertEqual(row, before)
        row["details"]["artifacts"][0].pop("sha256")
        self.assertEqual(assess_transfer(row)["candidate_artifacts"], [])

    def test_fetch_time_is_not_progress_but_revision_changes_identity(self):
        row = self.quantum()
        first = assess_transfer(row)
        row["fetched_at"] = "2026-12-01T00:00:00Z"
        self.assertEqual(assess_transfer(row)["observation_id"], first["observation_id"])
        row["source"]["evaluation_id"] = "eval-v2"
        self.assertNotEqual(assess_transfer(row)["observation_id"], first["observation_id"])
        self.assertNotEqual(derive_observations(row)[0]["cohort_id"], row["cohort_id"])

    def test_derived_identity_and_provenance_never_reuse_parent_observation_id(self):
        row = self.sha()
        row.update(observation_id="upstream-observation-123", record_key="service:benchmark:submission:evaluation")
        derived, = derive_observations(row)
        self.assertNotEqual(derived["observation_id"], row["observation_id"])
        self.assertEqual(derived["id"], derived["observation_id"])
        self.assertEqual(derived["parent_observation_id"], row["observation_id"])
        self.assertEqual(derived["details"]["derivation"]["source_observation_id"], row["observation_id"])
        self.assertTrue(derived["record_key"].startswith(row["record_key"] + ":"))
        self.assertEqual(derived["direction"], "higher")
        self.assertEqual(derive_observations(row)[0]["observation_id"], derived["observation_id"])
        self.assertEqual(derive_observations(derived), [])
        self.assertEqual(derive_observations(self.curve())[0]["direction"], "lower")

    def test_unrecognized_or_incomplete_rows_stay_observations(self):
        row = observation("other", "unknown", "score", 1, "unknown")
        result = assess_transfer(row)
        self.assertFalse(result["metric_import_eligible"])
        self.assertEqual(result["derived_observations"], [])
        row = self.curve()
        row["value"] = True
        self.assertFalse(assess_transfer(row)["metric_import_eligible"])
        for bad in (None, [], {"details": []}, {"source": "url"}):
            with self.assertRaises(ValueError):
                assess_transfer(bad)


if __name__ == "__main__":
    unittest.main()
