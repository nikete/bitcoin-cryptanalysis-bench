"""Artifact and scientific-label checks, without pixel snapshots or live feeds."""
from copy import deepcopy
from datetime import date
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from observatory.forecast import forecast_series

try:
    from observatory.plots import MODELS, YEAR_DAYS, _normalize, _progress_panel, _stopped_curve, plt, render_all
except ImportError:
    render_all = None


def bundle():
    data = {"series_id": "synthetic", "cohort_id": "synthetic-only", "metric_version": "test-v1",
            "unit": "log2 work", "direction": "lower", "baseline_value": 128,
            "scenario_threshold": 80,
            "observations": [{"date": "2025-01-01", "value": 126, "source_id": "a"},
                             {"date": "2026-01-01", "value": 122, "source_id": "b"}]}
    result = forecast_series(data, as_of="2026-01-01",
                             policy={"bootstrap_draws": 0, "grid_points": 11, "plot_years": 10000})
    view = {"view_id": "secp_ai", "short_title": "Synthetic exact cohort", "evidence_filter": "published",
            "claim_scope": "Synthetic plotting fixture, not a cryptanalysis result.", "forecast": result,
            "context_points": [{"date": "2024-01-01", "value": 127,
                                "evidence_kind": "context", "cohort_id": "different"}],
            "challenge_markers": [{"label": "Fixture challenge", "value": 112}], "warnings": []}
    human = deepcopy(view)
    human.update(view_id="secp_human", evidence_filter="human")
    return {"as_of": "2026-01-01", "updated_at": "2026-01-01T00:00:00Z",
            "views": [view, human], "assumptions": ["Synthetic test data"]}


@unittest.skipIf(render_all is None, "Optional matplotlib observatory dependency is not installed")
class PlotTests(unittest.TestCase):
    def test_normalization_preserves_direction_and_unclipped_actual_records(self):
        lower = {"baseline_value": 128, "scenario_threshold": 80}
        self.assertEqual(_normalize(lower, 104), 0.5)
        self.assertEqual(_normalize(lower, 140), -0.25)
        self.assertEqual(_normalize(lower, 68), 1.25)
        self.assertEqual(_normalize({"baseline_value": 0, "scenario_threshold": 64}, 32), 0.5)
        self.assertIsNone(_normalize({"baseline_value": 0, "scenario_threshold": None}, 32))

    def test_displayed_line_stops_at_exact_crossing_not_next_grid_point(self):
        scenario = {"point_estimate_crossing": {"years_to_threshold": 2.5},
                    "curve": [{"years_ahead": x, "progress_fraction": y}
                              for x, y in ((0, 0.5), (1, 0.7), (10, 2.5), (100, 20.5))]}
        self.assertEqual(_stopped_curve(scenario, {}), [(0, 0.5), (1, 0.7), (2.5, 1.0)])
        scenario["point_estimate_crossing"]["years_to_threshold"] = None
        self.assertEqual(len(_stopped_curve(scenario, {})), 4)
        scenario["point_estimate_crossing"]["years_to_threshold"] = 0
        self.assertEqual(_stopped_curve(scenario, {}), [])

    def test_invalid_snapshot_rejected_before_outputs_are_written(self):
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "outputs"
            data = bundle()
            data["views"][1]["view_id"] = "secp_ai"
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                render_all(data, destination)
            self.assertFalse(destination.exists())
            data = bundle()
            data["views"][0]["forecast"]["as_of"] = "2026-01-02"
            with self.assertRaisesRegex(ValueError, "as_of"):
                render_all(data, destination)
            self.assertFalse(destination.exists())

    def test_stale_source_paths_keep_the_old_anchor_instead_of_inventing_stasis(self):
        data = bundle()
        data["as_of"] = "2026-02-01"
        forecast = data["views"][0]["forecast"]
        for scenario in forecast["scenarios"].values():
            for point in scenario["curve"]:
                point.update(progress_lower=point["progress_fraction"] - 0.05,
                             progress_upper=point["progress_fraction"] + 0.05)
        offset = -31 / YEAR_DAYS
        fig, ax = plt.subplots()
        try:
            _progress_panel(ax, data["views"][0], "A", date(2026, 2, 1), 10000)
            for name, (_, color, _) in MODELS.items():
                path = next(line for line in ax.lines if line.get_color() == color)
                self.assertAlmostEqual(path.get_xdata()[0], offset)
                expected_end = forecast["scenarios"][name]["point_estimate_crossing"]["years_to_threshold"] + offset
                self.assertAlmostEqual(path.get_xdata()[-1], expected_end)
            current = next(collection for collection in ax.collections if collection.get_zorder() == 8)
            self.assertAlmostEqual(float(current.get_offsets()[0, 0]), offset)
            bands = [collection for collection in ax.collections if collection.get_zorder() == 2]
            self.assertEqual(len(bands), 3)
            for band in bands:
                self.assertAlmostEqual(min(vertex[0] for vertex in band.get_paths()[0].vertices), offset)
            text = " ".join(artist.get_text() for artist in ax.texts)
            self.assertIn("STALE forecast anchor 2026-01-01", text)
            self.assertIn("From 2026-01-01:", text)
        finally:
            plt.close(fig)
        with tempfile.TemporaryDirectory() as temporary:
            paths = render_all(data, temporary)
            self.assertIn("STALE forecast anchor 2026-01-01", Path(paths["progress"]["svg"]).read_text())

    def test_exports_are_deterministic_and_keep_units_assumptions_and_context(self):
        with tempfile.TemporaryDirectory() as temporary:
            data = bundle()
            original = deepcopy(data)
            first = render_all(data, Path(temporary) / "first")
            second = render_all(data, Path(temporary) / "second")
            self.assertEqual(data, original)
            self.assertEqual(set(first), {"progress", "history", "sensitivity"})
            for name in first:
                svg = Path(first[name]["svg"])
                png = Path(first[name]["png"])
                self.assertTrue(svg.is_absolute())
                self.assertEqual(svg.read_bytes(), Path(second[name]["svg"]).read_bytes())
                self.assertTrue(png.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))
                root = ET.fromstring(svg.read_text())
                content = " ".join(root.itertext())
                self.assertIn("baseline 128 -> target 80 log2 work", content)
                self.assertIn("Synthetic exact cohort", content)
                self.assertIn("Fixture challenge: 112", content)
                self.assertIn("Context: other cohort", content)
                self.assertIn("not a probability of breaking Bitcoin", content)
                self.assertIn("zero-width bands are uncalibrated", content)
            progress = Path(first["progress"]["svg"]).read_text()
            self.assertIn("90% conditional bootstrap bands", progress)
            self.assertIn("signed symlog scale", progress)
            self.assertIn("-0.1", progress)
            self.assertIn("Human-accepted claims", Path(first["sensitivity"]["svg"]).read_text())


if __name__ == "__main__":
    unittest.main()
