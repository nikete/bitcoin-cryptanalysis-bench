"""Readable, source-linked reports for the machine-readable observation ledger."""
from __future__ import annotations

from collections import Counter
import math
import os
from pathlib import Path
from urllib.parse import quote

from .sync import ROOT, write

NAMES = {"constant_rate": "Current rate", "constant_acceleration": "Constant acceleration",
         "constant_jerk": "Constant jerk"}


def escape(value):
    return str(value).replace("|", "/").replace("\n", " ").replace("<", "&lt;").replace(">", "&gt;")


def years(value):
    if value is None:
        return "∞"
    if value < 1 / 12:
        return f"{value * 365.2425:.1f} days"
    if value < 1:
        return f"{value * 12:.1f} months"
    return f"{value:,.2f} years"


def crossing(value):
    if value["status"] == "already_reached":
        return "Already at milestone"
    if value["years_to_threshold"] is None:
        return "No finite crossing"
    label = value.get("date") or ("year " + f"{value['calendar_year']:,.0f}")
    return label + " · " + years(value["years_to_threshold"])


def interval(model):
    boot = model["bootstrap"]
    values = boot["crossing_interval"]
    if not values["draws"]:
        return "Unidentified from this history (no bootstrap interval)"
    lower = "∞" if values["lower_unbounded"] else years(values["lower_years"])
    upper = "∞" if values["upper_unbounded"] else years(values["upper_years"])
    return f"{lower} — {upper}"


def _relative_link(target, document):
    relative = Path(os.path.relpath(Path(target).resolve(), Path(document).resolve().parent))
    return quote(relative.as_posix(), safe="/")


def render_reports(bundle, ledger, transfers, output_dir, report_path, *, data_dir=None, config_path=None):
    output_dir, report_path = Path(output_dir), Path(report_path)
    data_dir = Path(data_dir) if data_dir is not None else ROOT / "observatory/data"
    config_path = Path(config_path) if config_path is not None else ROOT / "observatory/config.json"
    detail_path = output_dir / "estimates.md"

    def link(label, target):
        return f"[{label}]({_relative_link(target, report_path)})"

    tick = chr(96)
    main = ["# Bitcoin Cryptanalysis Observatory", "",
            "**A complementary live aggregator of upstream research, with explicit conditional milestone clocks.**", "",
            f"Data checked: **{ledger['updated_at']}**. Scenario anchor: **{bundle['as_of']}** (UTC publication-day resolution). "
            f"Snapshot status: **{ledger['status']}**.", "",
            "Upstream improvements flow into the observation ledger, compatible frontiers, transfer queue and forecasts. "
            "The original projects retain credit and authority over their results. Local benchmark scores require separate execution and verification.", "",
            "## Live conditional estimates", "",
            "Each row names its own success predicate and budget. A finite crossing is what continued fitted progress "
            "would imply under that model. It is not a calibrated probability or prediction of a practical Bitcoin compromise. "
            "AI-qualified and human-accepted evidence are deliberately separate.", "",
            "| Series / evidence | Current metric | Rate continuation | Acceleration continuation | Jerk continuation |",
            "|---|---:|---|---|---|"]
    for view in bundle["views"]:
        f = view["forecast"]
        estimates = [crossing(f["scenarios"][name]["point_estimate_crossing"]) for name in NAMES]
        label = view["short_title"] + " · target: " + view["threshold_label"]
        if f["as_of"] != bundle["as_of"]:
            label += " · stale source anchor: " + f["as_of"]
        main.append("| " + " | ".join([escape(label), f"{f['current_value']:.6g}",
                                       *map(escape, estimates)]) + " |")
    main.extend(["", "Metric definitions, exact thresholds, 90% conditional bootstrap intervals, source versions, "
                 f"record counts, coefficients and window sensitivity are in {link('the detailed estimates', detail_path)}.", "",
                 "!" + link("Progress and conditional projections", output_dir / "progress.svg"), "",
                 "The horizontal axis is time relative to the scenario date, compressed outside ±0.1 year to show "
                 "decades and millennia. Each panel's vertical scale closes its own explicitly stated metric gap. "
                 "Shading is a conditional block-bootstrap band where identifiable; sparse histories have no invented error bars.", "",
                 "## Historical observations and current challenges", "",
                 "!" + link("Observed upstream histories", output_dir / "history.svg"), "",
                 "| Upstream | Target currently aggregated | Evidence and transfer |",
                 "|---|---|---|",
                 "| [CurveSmash](https://www.yukon.org/curvesmash?track=secp256k1-ecdlp) | Full-size secp256k1 ECDLP | Reviewed analytical work bounds; the current AI cohort and older human acceptance stay separate |",
                 "| [HashSmash](https://www.yukon.org/hashsmash) | SHA-256 full-output collisions; admitted rounds 39–64 | Cost at fixed rounds, and maximum rounds under a fixed cost ceiling; valid full inner collisions lift only on the same input domain |",
                 "| [ECDSA.Fail](https://ecdsa.fail/) | Reversible secp256k1 point addition | Simulated logical-qubit/Toffoli component scores; full Shor and physical hardware remain outside the metric |", "",
                 "Our local 16/20/24-bit interval experiments and four-inner-round SHA256d control remain "
                 f"{link('execution tests', ROOT / 'RESEARCH_RESULTS.md')}. "
                 "Their difficulty labels do not measure progress toward unrestricted key recovery or a full-round preimage.", "",
                 "!" + link("Sensitivity to evidence selection", output_dir / "sensitivity.svg"), "",
                 "This comparison separates exploratory and human-accepted evidence. History-window sensitivity appears in the detailed estimate tables.", "",
                 "## What updates automatically", "",
                 f"The current archive contains **{len(ledger['observations']):,} observations**. "
                 f"The transfer queue retains **{len(transfers['frontier_improvements']):,} attributed frontier improvements** "
                 "across the recorded cohorts. AI claims remain visible; only appropriately qualified evidence receives mathematical transfers.", "",
                 "A scheduled GitHub workflow checks the public feeds every six hours and rebuilds these figures. "
                 "Complete source snapshots supersede earlier statuses, including withdrawals; source failures preserve prior records and show staleness. "
                 "This workflow never runs upstream solver code.", "",
                 f"Machine-readable files: {link('current source manifest', data_dir / 'current.json')}, "
                 f"{link('compressed observation ledger', data_dir / 'observations.json.gz')}, "
                 f"{link('forecasts', data_dir / 'forecasts.json')}, "
                 f"{link('compressed transfer queue', data_dir / 'transfers.json.gz')}, "
                 f"and {link('revision history', data_dir / 'revisions.jsonl.gz')}.", "",
                 "## Assumptions you can change", ""])
    main.extend("- " + escape(assumption) for assumption in bundle["assumptions"])
    main.extend(["", f"The settings are in {link('observatory/config.json', config_path)}. "
                 f"Methods and limitations are documented in {link('FORECAST_METHOD.md', ROOT / 'docs/FORECAST_METHOD.md')}, "
                 f"{link('TRANSFER_POLICY.md', ROOT / 'docs/TRANSFER_POLICY.md')}, "
                 f"and {link('OBSERVATORY_SOURCES.md', ROOT / 'docs/OBSERVATORY_SOURCES.md')}.", "",
                 "## Reproduce or refresh", "", tick * 3 + "bash",
                 "python3 -m pip install -r requirements-observatory.txt",
                 "python3 -m observatory refresh",
                 "# Rebuild from the committed snapshot, without network access:",
                 "python3 -m observatory build",
                 "# Recheck archive identities and reproduce the saved forecasts:",
                 "python3 -m observatory check", tick * 3, ""])
    write(report_path, "\n".join(main))
    detail = ["# Detailed conditional estimates", "",
              f"Scenario anchor: **{bundle['as_of']}**. [Overview]({_relative_link(report_path, detail_path)}) · "
              f"[Assumptions and bootstrap method]({_relative_link(ROOT / 'docs/FORECAST_METHOD.md', detail_path)}).", "",
              "Crossing intervals are conditional 90% bootstrap sensitivity intervals, not calibrated security-event probabilities. "
              "Infinite upper endpoints retain noncrossing resamples. No interval is reported when the dated increments cannot identify it. "
              "Every scenario is still shown, including zero-pace and lower-order fallbacks.", ""]
    for view in bundle["views"]:
        f = view["forecast"]
        assumed_note = " (includes the assumed baseline; no empirical record)" if not f["observations"] else ""
        detail.extend(["## " + view["title"], "", view["claim_scope"], "",
                       f"**Milestone:** {view['threshold_label']}.",
                       f"**Forecast anchor:** {f['as_of']}; durations and bootstrap ranges below are measured from this date.",
                       f"**Metric:** {f['unit']}; current **{f['current_value']:.9g}**; normalization baseline **{f['baseline_value']:.9g}**.",
                       f"**History:** {len(f['observations'])} selected observations, {f['publication_days']} publication days, "
                       f"{f['record_dates']} frontier dates{assumed_note}, {f['fit_record_dates']} frontier dates in the fit window.",
                       f"**Cohort:** {tick}{f['cohort_id']}{tick}. **Evidence:** {view['evidence_filter']}.", "",
                       "| Scenario | Effective order | Milestone crossing | 90% bootstrap range from anchor | Noncrossing draws |",
                       "|---|---:|---|---|---:|"])
        for name in NAMES:
            model = f["scenarios"][name]
            dist = model["bootstrap"]["crossing_interval"]
            detail.append(f"| {NAMES[name]} | {model['effective_degree']} | {crossing(model['point_estimate_crossing'])} | "
                          f"{interval(model)} | {dist['noncrossing_draws']}/{dist['draws']} |")
        detail.extend(["", "Derivatives are in oriented metric units per year, year² and year³. Positive means progress. "
                       "Each model estimates its own derivatives; these are different continuation assumptions.", "",
                       "| Scenario | Rate | Acceleration | Jerk | Rolling predictions | Model MAE | Linear MAE | Persistence MAE | Reliability |",
                       "|---|---:|---:|---:|---:|---:|---:|---:|---|"])
        for name in NAMES:
            model = f["scenarios"][name]
            c, validation = model["coefficients"], model["rolling_validation"]
            mae = f"{validation['mae']:.6g}" if validation["mae"] is not None else "Unavailable"
            linear = f"{validation['linear_mae']:.6g}" if validation["linear_mae"] is not None else "Unavailable"
            persistence = f"{validation['persistence_mae']:.6g}" if validation["persistence_mae"] is not None else "Unavailable"
            detail.append(f"| {NAMES[name]} | {c['rate']:.6g} | {c['acceleration']:.6g} | {c['jerk']:.6g} | "
                          f"{validation['predictions']} | {mae} | {linear} | {persistence} | {model['reliability']} |")
        detail.extend(["", "### Window sensitivity", "",
                       "| History window | Rate | Acceleration | Jerk |", "|---|---|---|---|"])
        for sensitivity in f["window_sensitivity"]:
            window = sensitivity["window_years"]
            label = "All history" if window is None else f"{window * 365.2425:.0f} days"
            estimates = [crossing(sensitivity["scenarios"][name]["point_estimate_crossing"]) for name in NAMES]
            detail.append("| " + " | ".join([label, *estimates]) + " |")
        warnings = list(dict.fromkeys([*view["warnings"], *f["warnings"]]))
        detail.extend(["", "### Interpretation limits", ""])
        detail.extend("- " + escape(warning) for warning in warnings)
        for name in NAMES:
            model = f["scenarios"][name]
            if model["warnings"]:
                detail.append("- **" + NAMES[name] + ":** " + "; ".join(model["warnings"]) + ".")
        detail.append("")
    write(detail_path, "\n".join(detail))

