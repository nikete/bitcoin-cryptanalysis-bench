"""Current-record reconciliation and evidence-safe forecast assembly.

These fixtures describe already normalized upstream observations. No network,
upstream source execution, or wall-clock performance measurement is involved.
"""
import copy
import gzip
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from observatory import sync


DAY = "2026-11-30"
STAMP = DAY + "T12:00:00+00:00"
BENCHMARK = "curve-benchmark"
SERIES = "curvesmash:secp256k1-ecdlp:time-log2"


def observation(name="claim-1", *, benchmark_id=BENCHMARK, series_id=SERIES,
                cohort_id="current", date="2026-11-20", value=125.0,
                status="ai-qualified", evidence="ai-reviewed-analytic-claim",
                project="curvesmash", details=None):
    rounds = series_id.endswith(":rounds")
    row = {
        "record_key": benchmark_id + ":" + series_id + ":" + name,
        "project": project, "benchmark_id": benchmark_id,
        "track": "sha256" if project == "hashsmash" else "secp256k1-ecdlp",
        "series_id": series_id, "cohort_id": cohort_id,
        "date": date, "evidence_available_at": date + "T08:00:00Z",
        "updated_at": date + "T09:00:00Z", "value": value,
        "direction": "higher" if rounds else "lower",
        "unit": "rounds" if rounds else "log2(target-group-operation-equivalents)",
        "metric": "rounds" if rounds else "time_log2", "metric_scale": "raw" if rounds else "log2",
        "status": status, "evidence_kind": evidence,
        "source": {"url": "https://example.test/claims/" + name, "submission_id": name},
        "details": details or {}, "raw_sha256": "a" * 64,
    }
    row["observation_id"] = sync.digest(row)
    return row


def challenge(benchmark_id=BENCHMARK, cohorts=("current",), project="curvesmash"):
    return {"benchmark_id": benchmark_id, "project": project,
            "current_cohort_ids": list(cohorts), "warnings": []}


def source(benchmark_id=BENCHMARK, *, success=True, complete=True, fetched_at=STAMP):
    return {"source_id": "source:" + benchmark_id, "benchmark_id": benchmark_id,
            "project": "curvesmash", "success": success, "complete": complete,
            "fetched_at": fetched_at, "api_url": "https://example.test/benchmarks/" + benchmark_id,
            "raw_sha256": "a" * 64, "raw_path": "raw/fixture.json.gz"}


def snapshot(rows, *, challenges=None, sources=None, errors=None):
    return {"observations": rows, "challenges": challenges or [challenge()],
            "sources": sources or [source()], "errors": errors or []}


def ledger(rows, *, challenges=None, sources=None):
    empty = {"schema": sync.SCHEMA, "observations": [], "challenges": [], "sources": [], "errors": []}
    with mock.patch.object(sync, "now", return_value=STAMP):
        return sync.merge_snapshot(empty, snapshot(rows, challenges=challenges, sources=sources), DAY)[0]


def view(*, view_id="curve", benchmark_id=BENCHMARK, series_id=SERIES,
         evidence="published", project="curvesmash", ceiling=None):
    rounds = series_id.endswith(":rounds")
    result = {"view_id": view_id, "benchmark_id": benchmark_id, "series_id": series_id,
              "project": project, "evidence_filter": evidence,
              "baseline_value": 0 if rounds else 128,
              "scenario_threshold": 64 if rounds else 80,
              "threshold_kind": "conditional-research-milestone",
              "threshold_label": "Explicit fixture milestone"}
    if ceiling is not None:
        result["cost_ceiling_log2"] = ceiling
    return result


def config(*views):
    return {"schema": "btc-observatory-config-v1", "sources": [],
            "views": list(views) or [view()], "assumptions": [],
            "forecast_policy": {"bootstrap_draws": 2, "grid_points": 3,
                                "sensitivity_windows_years": []}}


class ReconciliationTests(unittest.TestCase):
    def test_unchanged_snapshot_and_new_fetch_hash_do_not_create_revisions(self):
        first = observation()
        previous = ledger([first])
        repeated = copy.deepcopy(first)
        repeated["raw_sha256"] = "b" * 64
        incoming = snapshot([repeated], sources=[source(fetched_at="2026-12-01T10:00:00Z")])
        current, events = sync.merge_snapshot(previous, incoming, "2026-12-01")
        self.assertEqual(events, [])
        self.assertEqual(current["refresh_changes"], {})
        self.assertEqual(current["observations"][0]["observation_id"], first["observation_id"])
        self.assertEqual(current["sources"][0]["last_successful_at"], "2026-12-01T10:00:00Z")

    def test_rejection_revises_record_and_removes_it_from_forecast(self):
        first = observation()
        previous = ledger([first])
        rejected = observation(status="rejected", date="2026-11-25")
        current, events = sync.merge_snapshot(previous, snapshot([rejected]), DAY)
        self.assertEqual([e["kind"] for e in events], ["revised"])
        self.assertEqual(events[0]["previous"], first)
        self.assertEqual(current["observations"], [rejected])
        before = sync.build_forecasts(previous, config())["views"][0]
        after = sync.build_forecasts(current, config())["views"][0]
        self.assertEqual(before["selected_observation_ids"], [first["observation_id"]])
        self.assertEqual(after["selected_observation_ids"], [])
        self.assertEqual(after["forecast"]["current_value"], 128)
        self.assertEqual(sync.build_transfers(current)["frontier_improvements"], [])

    def test_complete_source_withdraws_missing_record_only_in_its_scope(self):
        retained = observation("retained")
        missing = observation("withdraw-me")
        unrelated = observation("other", benchmark_id="unrefreshed-benchmark")
        previous = ledger([retained, missing, unrelated], sources=[source(), source("unrefreshed-benchmark")],
                          challenges=[challenge(), challenge("unrefreshed-benchmark")])
        current, events = sync.merge_snapshot(previous, snapshot([retained]), DAY)
        self.assertEqual({r["record_key"] for r in current["observations"]},
                         {retained["record_key"], unrelated["record_key"]})
        self.assertEqual([e["kind"] for e in events], ["withdrawn"])
        self.assertEqual(events[0]["previous"], missing)

    def test_failed_or_partial_source_quarantines_all_scope_updates(self):
        first = observation()
        previous = ledger([first])
        rejected = observation(status="rejected", date="2026-11-25", cohort_id="new-policy")
        added = observation("partial-new-row", cohort_id="new-policy")
        for success, complete in ((False, False), (True, False)):
            with self.subTest(success=success, complete=complete):
                incoming = snapshot([rejected, added], challenges=[challenge(cohorts=("new-policy",))],
                    sources=[source(success=success, complete=complete, fetched_at="2026-12-01T10:00:00Z")],
                    errors=[{"benchmark_id": BENCHMARK, "error": "incomplete fixture"}])
                current, events = sync.merge_snapshot(previous, incoming, "2026-12-01")
                self.assertEqual(current["observations"], previous["observations"])
                self.assertEqual(current["challenges"], previous["challenges"])
                self.assertEqual(events, [])
                self.assertEqual(current["status"], "partial")
                self.assertEqual(current["sources"][0]["last_successful_at"], STAMP)
                result = sync.build_forecasts(current, config())["views"][0]
                self.assertEqual(result["selected_observation_ids"], [first["observation_id"]])
                self.assertEqual(result["forecast"]["as_of"], DAY)
                self.assertFalse(result["source_data_complete"])
                self.assertTrue(any("stale" in text for text in result["warnings"]))

    def test_duplicate_record_keys_are_rejected_before_publication(self):
        row = observation()
        with self.assertRaisesRegex(ValueError, "Duplicate record"):
            sync.merge_snapshot(ledger([]), snapshot([row, copy.deepcopy(row)]), DAY)


class ForecastSelectionTests(unittest.TestCase):
    def test_current_human_view_does_not_fall_back_to_old_accepted_policy(self):
        old = observation("old-human", cohort_id="old", status="accepted",
                          evidence="human-reviewed-analytic-claim", date="2026-10-25", value=120)
        current = observation("current-ai", value=124)
        data = ledger([old, current], challenges=[challenge(cohorts=("current",))])
        result = sync.build_forecasts(data, config(view(evidence="human")))["views"][0]
        self.assertEqual(result["forecast"]["cohort_id"], "current")
        self.assertEqual(result["selected_observation_ids"], [])
        self.assertEqual([point["source_id"] for point in result["context_points"]], [old["observation_id"]])
        self.assertEqual(result["forecast"]["current_value"], 128)
        for scenario in result["forecast"]["scenarios"].values():
            self.assertEqual(scenario["coefficients"], {"rate": 0, "acceleration": 0, "jerk": 0})
            self.assertIsNone(scenario["point_estimate_crossing"]["years_to_threshold"])

    def test_strict_human_view_excludes_better_ai_claim_in_same_cohort(self):
        human = observation("human", status="accepted", evidence="human-reviewed-analytic-claim", value=125)
        ai = observation("ai", date="2026-11-22", value=100)
        data = ledger([human, ai])
        outputs = sync.build_forecasts(data, config(view(view_id="human", evidence="human"),
                                                   view(view_id="published")))["views"]
        self.assertEqual(outputs[0]["selected_observation_ids"], [human["observation_id"]])
        self.assertEqual(outputs[0]["forecast"]["current_value"], 125)
        self.assertEqual(set(outputs[1]["selected_observation_ids"]),
                         {human["observation_id"], ai["observation_id"]})
        self.assertEqual(outputs[1]["forecast"]["current_value"], 100)

    def test_round64_at_birthday_cost_does_not_cross_fixed_budget(self):
        series_id = "hashsmash:sha256:rounds"
        rows = [observation("cheap-r39", series_id=series_id, project="hashsmash", value=39,
                            details={"normalized_time_memory_log2": 94}),
                observation("expensive-r64", series_id=series_id, project="hashsmash", value=64,
                            date="2026-11-25", details={"normalized_time_memory_log2": 128})]
        result = sync.build_forecasts(ledger(rows), config(view(series_id=series_id,
            project="hashsmash", ceiling=100)))["views"][0]
        self.assertEqual(result["selected_observation_ids"], [rows[0]["observation_id"]])
        self.assertEqual(result["forecast"]["current_value"], 39)
        self.assertEqual(result["forecast"]["direction"], "higher")
        self.assertTrue(all(s["point_estimate_crossing"]["date"] is None
                            for s in result["forecast"]["scenarios"].values()))

    def test_unknown_or_nonfinite_cost_cannot_satisfy_round_budget(self):
        series_id = "hashsmash:sha256:rounds"
        good = observation("good", series_id=series_id, value=39, details={"normalized_time_memory_log2": 100})
        data = ledger([good])
        for i, bad in enumerate((None, float("nan"), float("inf"), "90", True)):
            # Inject after fixture hashing: canonical storage also rejects NaN,
            # but this specifically verifies the selection boundary.
            row = observation("bad-" + str(i), series_id=series_id, value=64)
            row["details"]["normalized_time_memory_log2"] = bad
            data["observations"].append(row)
        with mock.patch.object(sync, "digest", return_value="fixture-digest"):
            result = sync.build_forecasts(data, config(view(series_id=series_id, ceiling=100)))["views"][0]
        self.assertEqual(result["selected_observation_ids"], [good["observation_id"]])

    def test_metric_specific_cohorts_and_exact_benchmark_are_kept_separate(self):
        cost39 = "hashsmash:sha256:r39:normalized-time-memory-log2"
        cost40 = "hashsmash:sha256:r40:normalized-time-memory-log2"
        rows = [observation("r39", series_id=cost39, cohort_id="r39-target", value=94),
                observation("r40", series_id=cost40, cohort_id="r40-target", date="2026-11-29", value=90),
                observation("same-series-other-benchmark", benchmark_id="other-benchmark",
                            series_id=cost39, cohort_id="unrelated", date="2026-11-30", value=85)]
        data = ledger(rows, challenges=[challenge("other-benchmark", ("unrelated",)),
                    challenge(cohorts=("r39-target", "r40-target"))],
                    sources=[source(), source("other-benchmark")])
        results = sync.build_forecasts(data, config(view(view_id="r39", series_id=cost39),
                                                  view(view_id="r40", series_id=cost40)))["views"]
        for result, row in zip(results, rows):
            self.assertEqual(result["selected_observation_ids"], [row["observation_id"]])
            self.assertEqual(result["forecast"]["cohort_id"], row["cohort_id"])
            self.assertEqual(result["challenge"]["benchmark_id"], BENCHMARK)

    def test_ambiguous_benchmark_without_explicit_selection_fails_closed(self):
        rows = [observation(), observation("other", benchmark_id="other-benchmark")]
        data = ledger(rows, sources=[source(), source("other-benchmark")])
        chosen = view()
        del chosen["benchmark_id"]
        with self.assertRaisesRegex(ValueError, "exactly one benchmark_id"):
            sync.build_forecasts(data, config(chosen))


class PersistenceTests(unittest.TestCase):
    def test_interrupted_publication_recovers_one_coherent_commit(self):
        # Stop after each of the three published-file replacements, including
        # the old failure window between replacing the archive and manifest.
        for interrupted_after in (1, 2, 3):
            with self.subTest(interrupted_after=interrupted_after), tempfile.TemporaryDirectory() as directory:
                path = Path(directory)
                first = observation()
                prior = ledger([first])
                sync.persist_ledger(path, prior, [{"kind": "added", "record_key": first["record_key"],
                                                   "observation_id": first["observation_id"]}])
                replacement = observation(value=120, date="2026-11-25")
                current, events = sync.merge_snapshot(prior, snapshot([replacement]), DAY)
                replace = sync.os.replace
                published = []

                def interrupted_replace(src, dst):
                    result = replace(src, dst)
                    if Path(src).parent == path / ".ledger-transaction" and Path(dst).parent == path:
                        published.append(Path(dst).name)
                        if len(published) == interrupted_after:
                            raise RuntimeError("simulated process interruption")
                    return result

                with mock.patch.object(sync.os, "replace", side_effect=interrupted_replace):
                    with self.assertRaisesRegex(RuntimeError, "simulated"):
                        sync.persist_ledger(path, current, events)
                self.assertTrue((path / ".ledger-transaction" / "intent.json").is_file())
                recovered = sync.load_ledger(path)
                self.assertEqual(recovered["observations"], [replacement])
                self.assertEqual(recovered["observations_sha256"], sync.digest([replacement]))
                self.assertEqual(recovered["observation_count"], 1)
                history = gzip.decompress((path / "revisions.jsonl.gz").read_bytes()).splitlines()
                self.assertEqual(len(history), 2)
                self.assertEqual(sync.load_ledger(path), recovered)
                self.assertEqual({p.name for p in path.iterdir()},
                                 {"current.json", "observations.json.gz", "revisions.jsonl.gz"})

    def test_interrupted_preparation_retains_previous_commit_and_retry_cleans_staging(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            prior = ledger([observation()])
            sync.persist_ledger(path, prior, [])
            before = {name: (path / name).read_bytes() for name in sync._LEDGER_FILES}
            current, events = sync.merge_snapshot(prior, snapshot([observation(value=120)]), DAY)
            original_write = sync.write

            def interrupted_write(target, *args, **kwargs):
                if Path(target).name == "intent.json":
                    raise RuntimeError("simulated preparation interruption")
                return original_write(target, *args, **kwargs)

            with mock.patch.object(sync, "write", side_effect=interrupted_write):
                with self.assertRaisesRegex(RuntimeError, "simulated"):
                    sync.persist_ledger(path, current, events)
            self.assertEqual(sync.load_ledger(path)["observations"], prior["observations"])
            self.assertEqual({name: (path / name).read_bytes() for name in sync._LEDGER_FILES}, before)
            sync.persist_ledger(path, current, events)
            self.assertEqual(sync.load_ledger(path)["observations"], current["observations"])
            self.assertFalse((path / ".ledger-transaction").exists())
            self.assertEqual(len(gzip.decompress((path / "revisions.jsonl.gz").read_bytes()).splitlines()), 1)

    def test_corrupt_pending_transaction_stops_before_further_publication(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            prior = ledger([observation()])
            sync.persist_ledger(path, prior, [])
            current, events = sync.merge_snapshot(prior, snapshot([observation(value=120)]), DAY)
            replace = sync.os.replace

            def interrupted_replace(src, dst):
                if Path(dst) == path / "observations.json.gz":
                    raise RuntimeError("simulated interruption before archive publication")
                return replace(src, dst)

            with mock.patch.object(sync.os, "replace", side_effect=interrupted_replace):
                with self.assertRaisesRegex(RuntimeError, "simulated"):
                    sync.persist_ledger(path, current, events)
            (path / ".ledger-transaction" / "observations.json.gz").write_bytes(b"corrupt staged archive")
            before = {name: (path / name).read_bytes() for name in sync._LEDGER_FILES}
            with self.assertRaisesRegex(ValueError, "incomplete or corrupt"):
                sync.load_ledger(path)
            self.assertEqual({name: (path / name).read_bytes() for name in sync._LEDGER_FILES}, before)

    def test_compressed_archive_corruption_is_detected_by_manifest_digest(self):
        data = ledger([observation()])
        with tempfile.TemporaryDirectory() as directory:
            sync.persist_ledger(directory, data, [])
            archive = Path(directory) / "observations.json.gz"
            changed = sync.read_json(archive)
            changed[0]["value"] = 42
            sync.write(archive, changed, compact=True)
            with self.assertRaisesRegex(ValueError, "does not match"):
                sync.load_ledger(directory)

    def test_snapshot_refresh_and_offline_rebuild_are_identical(self):
        incoming = snapshot([observation("early", date="2026-11-01", value=127),
                             observation("late", date="2026-11-20", value=125)])
        settings = config()
        with tempfile.TemporaryDirectory() as directory, mock.patch.object(sync, "collect") as collect:
            with mock.patch.object(sync, "now", return_value=STAMP):
                first, forecasts, transfers = sync.refresh(settings, directory, Path(directory) / "cache",
                    as_of=DAY, snapshot=incoming)
            collect.assert_not_called()
            persisted = sync.load_ledger(directory)
            self.assertEqual(persisted["observations"], first["observations"])
            self.assertEqual(sync.build_forecasts(persisted, settings), forecasts)
            self.assertEqual(sync.build_transfers(persisted), transfers)
            self.assertEqual(sync.read_json(Path(directory) / "forecasts.json"), forecasts)
            self.assertEqual(sync.read_json(Path(directory) / "transfers.json.gz"), transfers)
            history = (Path(directory) / "revisions.jsonl.gz").read_bytes()
            self.assertEqual(len(gzip.decompress(history).splitlines()), 2)
            with mock.patch.object(sync, "now", return_value="2026-11-30T13:00:00+00:00"):
                again, _, _ = sync.refresh(settings, directory, Path(directory) / "cache",
                    as_of=DAY, snapshot=incoming)
            self.assertEqual(again["refresh_changes"], {})
            self.assertEqual((Path(directory) / "revisions.jsonl.gz").read_bytes(), history)


if __name__ == "__main__":
    unittest.main()
