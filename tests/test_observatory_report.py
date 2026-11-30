"""Report links follow configured destinations without changing upstream URLs."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import re
import tempfile
import unittest
from unittest import mock
from urllib.parse import unquote, urlsplit

from observatory import cli
from observatory.sync import ROOT, write


class ReportTests(unittest.TestCase):
    def test_custom_destinations_resolve_from_each_report(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary).resolve()
            config = directory / "settings" / "scenario.json"
            snapshot = directory / "snapshot.json"
            data = directory / "custom data"
            output = directory / "custom figures"
            report = directory / "reports" / "overview.md"
            write(config, {
                "schema": "btc-observatory-config-v1", "sources": [], "assumptions": [],
                "views": [{"view_id": "fixture", "series_id": "fixture", "title": "Fixture",
                           "short_title": "Fixture", "claim_scope": "Synthetic link test.",
                           "evidence_filter": "published", "baseline_value": 128,
                           "scenario_threshold": 80, "threshold_kind": "conditional-research-milestone",
                           "threshold_label": "Explicit fixture milestone"}],
                "forecast_policy": {"bootstrap_draws": 0, "grid_points": 3,
                                    "sensitivity_windows_years": []},
            })
            write(snapshot, {"observations": [], "sources": [], "challenges": [], "errors": []})
            for name in ("progress", "history", "sensitivity"):
                write(output / (name + ".svg"), "<svg/>")
            with mock.patch.object(cli, "_draw") as draw, redirect_stdout(StringIO()):
                result = cli.main(["refresh", "--snapshot", str(snapshot), "--config", str(config),
                                   "--data-dir", str(data), "--output", str(output), "--report", str(report),
                                   "--as-of", "2026-11-30", "--no-plots"])
            self.assertEqual(result, 0)
            draw.assert_not_called()
            local_targets, external_urls = {}, set()
            for document in (report, output / "estimates.md"):
                local_targets[document] = set()
                for href in re.findall(r"\[[^\]]+\]\(([^)]+)\)", document.read_text()):
                    if urlsplit(href).scheme:
                        external_urls.add(href)
                        continue
                    target = (document.parent / unquote(href)).resolve()
                    self.assertTrue(target.is_file(), f"Broken link in {document}: {href}")
                    self.assertNotIn(" ", href)
                    local_targets[document].add(target)
            self.assertEqual(local_targets[report], {
                output / "estimates.md", *(output / (name + ".svg") for name in ("progress", "history", "sensitivity")),
                *(data / name for name in ("current.json", "observations.json.gz", "forecasts.json",
                                          "transfers.json.gz", "revisions.jsonl.gz")),
                config, ROOT / "RESEARCH_RESULTS.md", ROOT / "docs/FORECAST_METHOD.md",
                ROOT / "docs/TRANSFER_POLICY.md", ROOT / "docs/OBSERVATORY_SOURCES.md",
            })
            self.assertEqual(local_targets[output / "estimates.md"], {report, ROOT / "docs/FORECAST_METHOD.md"})
            self.assertEqual(external_urls, {"https://www.yukon.org/curvesmash?track=secp256k1-ecdlp",
                                             "https://www.yukon.org/hashsmash", "https://ecdsa.fail/"})


if __name__ == "__main__":
    unittest.main()
