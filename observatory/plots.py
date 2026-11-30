"""Publication-ready, deterministic plots of an observatory forecast bundle.

Matplotlib is an optional observatory dependency. This module does not alter or
pool metrics, fit models, query sources, or execute cryptographic workloads.
"""
from __future__ import annotations

from datetime import date
import math
from pathlib import Path
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import FixedLocator, FuncFormatter, PercentFormatter


YEAR_DAYS = 365.2425
MODELS = {
    "constant_rate": ("Rate", "#0072B2", "-"),
    "constant_acceleration": ("Acceleration", "#D55E00", "--"),
    "constant_jerk": ("Jerk", "#8064A2", "-."),
}
PRIMARY = ("secp_ai", "hash_rounds_ai", "quantum", "sha256d_preimage")
HISTORY = ("secp_ai", "hash_cost_ai", "hash_rounds_ai", "quantum")
STRICT_PAIRS = (("secp_ai", "secp_human"), ("hash_cost_ai", "hash_cost_human"),
                ("hash_rounds_ai", "hash_rounds_human"))
INK = "#163246"
MUTED = "#526779"
GRID = "#DCE5ED"


def _finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _day(value):
    if not isinstance(value, str):
        raise ValueError("Plot dates must be ISO YYYY-MM-DD strings")
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError("Plot dates must use YYYY-MM-DD")
    return parsed


def _normalize(forecast, value):
    baseline, threshold = forecast.get("baseline_value"), forecast.get("scenario_threshold")
    if not all(_finite(number) for number in (baseline, threshold, value)) or threshold == baseline:
        return None
    return (value - baseline) / (threshold - baseline)


def _text(value, width=82):
    if isinstance(value, dict):
        value = value.get("label", ", ".join(f"{key}: {item}" for key, item in value.items()))
    if isinstance(value, (list, tuple)):
        value = ", ".join(map(str, value))
    return textwrap.shorten(str(value or ""), width=width, placeholder="...")


def _value(value):
    if not _finite(value):
        return "unavailable"
    return f"{value:,.0f}" if abs(value - round(value)) < 1e-8 else f"{value:,.6g}"


def _crossing_label(scenario):
    crossing = scenario.get("point_estimate_crossing", {})
    status = crossing.get("status")
    years = crossing.get("years_to_threshold")
    if status == "already_reached":
        return "already at target"
    if status == "no_crossing":
        return "no finite crossing"
    if not _finite(years):
        return "target unspecified"
    if years < 1 / YEAR_DAYS:
        return "<1 day"
    if years < 1:
        return f"{years * YEAR_DAYS:.0f} days"
    if years < 100:
        return f"{years:.1f} years"
    if years < 1e6:
        return f"{years:,.0f} years"
    return f"{years:.2g} years"


def _stopped_curve(scenario, forecast):
    """Stop the displayed central trajectory at its exact first crossing."""
    crossing = scenario.get("point_estimate_crossing", {})
    stop = crossing.get("years_to_threshold")
    if not _finite(stop):
        stop = math.inf
    points = []
    maximum = 0.0
    for row in scenario.get("curve", []):
        x = row.get("years_ahead")
        y = row.get("progress_fraction")
        if y is None:
            y = _normalize(forecast, row.get("value"))
        if not _finite(x) or not _finite(y) or x < 0:
            continue
        maximum = max(maximum, x)
        if x < stop:
            points.append((x, y))
    if 0 < stop <= maximum:
        points.append((stop, 1.0))
    if stop == 0:
        return []
    return sorted(points)


def _history_values(view):
    forecast = view["forecast"]
    for row in [*forecast.get("observations", []), *forecast.get("frontier", []), *view.get("context_points", [])]:
        y = _normalize(forecast, row.get("value"))
        if _finite(y):
            yield y
    current = forecast.get("progress_fraction")
    if _finite(current):
        yield current


def _limits(view):
    values = [0.0, 1.0, *_history_values(view)]
    # Never clip real observations to 100%; the chosen threshold may already be passed.
    lower, upper = min(values), max(values)
    span = max(upper - lower, 1.0)
    return lower - 0.10 * span, upper + 0.17 * span


def _style_axis(ax, ylim):
    ax.set_facecolor("#F8FAFC")
    ax.grid(axis="y", color=GRID, linewidth=0.7, zorder=0)
    ax.grid(axis="x", color=GRID, linewidth=0.5, alpha=0.5, zorder=0)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#B5C4D0")
    ax.tick_params(colors=MUTED, labelsize=8.5, length=3)
    ax.set_ylim(*ylim)
    ax.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
    ax.axhline(1, color="#526779", linewidth=1.0, linestyle=(0, (4, 3)), zorder=1)
    ax.text(0.985, 1.01, "100% = explicit scenario target", transform=ax.get_yaxis_transform(),
            ha="right", va="bottom", color=MUTED, fontsize=7.4,
            bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.8, "pad": 1.5})


def _panel_title(ax, view, letter, snapshot_date=None):
    forecast = view["forecast"]
    title = _text(view.get("short_title") or view.get("title") or view["view_id"], 65)
    ax.set_title(f"{letter}  {title}", loc="left", color=INK, fontsize=11, fontweight="bold", pad=29)
    evidence = view.get("evidence_filter", "Selected evidence cohort")
    evidence = {"published": "Published / AI-qualified claims", "human": "Human-accepted claims",
                "executed": "Executed circuit scores; component only",
                "coverage-gap": "Coverage gap; zero pace is an explicit assumption"}.get(str(evidence), evidence)
    if snapshot_date is not None and _day(forecast["as_of"]) < snapshot_date:
        evidence = f"{_text(evidence, 46)} | STALE forecast anchor {forecast['as_of']}"
    ax.text(0, 1.10, _text(evidence, 100), transform=ax.transAxes,
            ha="left", va="bottom", fontsize=7.8, color=MUTED)
    scale = (f"Current {_value(forecast.get('current_value'))} | baseline {_value(forecast.get('baseline_value'))}"
             f" -> target {_value(forecast.get('scenario_threshold'))} {forecast.get('unit', '')}")
    ax.text(0, 1.035, _text(scale, 110), transform=ax.transAxes,
            ha="left", va="bottom", fontsize=7.8, color=MUTED)


def _markers(ax, view):
    forecast = view["forecast"]
    seen = []
    for marker in view.get("challenge_markers", []):
        value = marker.get("value")
        level = _normalize(forecast, value)
        if level is None or any(abs(level - previous) < 0.025 for previous in [1.0, *seen]):
            continue
        if not ax.get_ylim()[0] < level < ax.get_ylim()[1]:
            continue
        seen.append(level)
        ax.axhline(level, color="#8EA1AE", linewidth=0.7, linestyle=":", zorder=1)
        label = f"{_text(marker.get('label', 'Challenge'), 40)}: {_value(value)}"
        ax.text(0.985, level, label, transform=ax.get_yaxis_transform(), ha="right", va="bottom",
                fontsize=7.4, color=MUTED, bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.85, "pad": 1.2})


def _observations(ax, view, coordinate, *, history=False):
    forecast = view["forecast"]
    raw = forecast.get("observations", [])
    dense = len(raw) > 200
    for rows, style in ((raw, {"s": 8 if dense else 17, "marker": "o", "color": "#768C9B",
                              "alpha": 0.17 if dense else 0.45, "zorder": 4, "linewidths": 0}),
                        (view.get("context_points", []), {"s": 29, "marker": "x", "color": "#87929C", "alpha": 0.75, "zorder": 4})):
        points = [(coordinate(row["date"]), _normalize(forecast, row.get("value"))) for row in rows]
        points = [(x, y) for x, y in points if y is not None]
        if points:
            ax.scatter([point[0] for point in points], [point[1] for point in points], **style)
    frontier = forecast.get("frontier", [])
    points = [(coordinate(row["date"]), _normalize(forecast, row.get("value")), row) for row in frontier]
    points = [(x, y, row) for x, y, row in points if y is not None]
    if points:
        xs, ys = [point[0] for point in points], [point[1] for point in points]
        # A step at the known publication time, not a fitted interpolation.
        as_of = coordinate(forecast["as_of"])
        if xs[-1] < as_of:
            xs, ys = [*xs, as_of], [*ys, ys[-1]]
        ax.step(xs, ys, where="post", color=INK, linewidth=1.4, zorder=5)
        empirical = [(x, y) for x, y, row in points if row.get("kind") == "published"]
        baseline = [(x, y) for x, y, row in points if row.get("kind") != "published"]
        if empirical:
            ax.scatter(*zip(*empirical), s=27, color=INK, edgecolor="white", linewidth=0.6, zorder=6)
        if baseline:
            ax.scatter(*zip(*baseline), s=30, marker="s", facecolor="white", edgecolor=INK, linewidth=1.0, zorder=6)
    current = forecast.get("progress_fraction")
    if current is None:
        current = _normalize(forecast, forecast.get("current_value"))
    if _finite(current):
        ax.scatter([coordinate(forecast["as_of"])], [current], s=57, marker="D",
                   facecolor=INK, edgecolor="white", linewidth=0.8, zorder=8)


def _summary(ax, view, snapshot_date=None):
    forecast = view["forecast"]
    parts = []
    for name, (label, _, _) in MODELS.items():
        scenario = forecast.get("scenarios", {}).get(name, {})
        parts.append(f"{label}: {_crossing_label(scenario)}")
    line = " | ".join(parts)
    if snapshot_date is not None and _day(forecast["as_of"]) < snapshot_date:
        line = f"From {forecast['as_of']}: " + line
    fallback = any(scenario.get("status") == "fallback" for scenario in forecast.get("scenarios", {}).values())
    note = "Unidentified derivatives set to zero; scenarios may coincide." if fallback else _text(view.get("claim_scope", "Conditional metric scenarios only."), 104)
    ax.text(0, -0.255, textwrap.fill(line, width=94), transform=ax.transAxes,
            ha="left", va="top", fontsize=7.6, color=INK, linespacing=1.4)
    ax.text(0, -0.37, note, transform=ax.transAxes, ha="left", va="top", fontsize=7.3, color=MUTED)


def _empty(ax, view_id, letter):
    _style_axis(ax, (-0.1, 1.2))
    ax.set_title(f"{letter}  {view_id.replace('_', ' ')}", loc="left", fontsize=11, fontweight="bold", color=INK, pad=29)
    ax.text(0.5, 0.45, "Series unavailable in this snapshot", transform=ax.transAxes,
            ha="center", va="center", color=MUTED, fontsize=10)
    ax.set_xticks([])


def _progress_panel(ax, view, letter, as_of, horizon, ylim=None):
    forecast = view["forecast"]
    _style_axis(ax, ylim or _limits(view))
    _panel_title(ax, view, letter, as_of)
    ax.set_xscale("symlog", linthresh=0.10, linscale=0.7, base=10)
    coordinate = lambda when: (_day(when) - as_of).days / YEAR_DAYS
    anchor_offset = coordinate(forecast["as_of"])
    history_x = [coordinate(row["date"]) for row in [*forecast.get("frontier", []), *forecast.get("observations", []), *view.get("context_points", [])]]
    left = min([-0.25, *history_x])
    left *= 1.18
    ax.set_xlim(left, horizon)
    ticks = [value for value in (-1000, -100, -10, -1, -0.1, 0, 0.1, 1, 10, 100, 1000, 10000, 100000)
             if left <= value <= horizon]
    ax.xaxis.set_major_locator(FixedLocator(ticks))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: "now" if value == 0 else
                                              f"{value:.1f}" if abs(value) < 1 else f"{value:,.0f}"))
    ax.minorticks_off()
    ax.axvline(0, color="#8EA1AE", linewidth=0.8, linestyle=":", zorder=1)
    _observations(ax, view, coordinate)
    for name, (_, color, style) in MODELS.items():
        scenario = forecast.get("scenarios", {}).get(name, {})
        rows = scenario.get("curve", [])
        bx, lower, upper = [], [], []
        for row in rows:
            x = row.get("years_ahead")
            lo, hi = row.get("progress_lower"), row.get("progress_upper")
            if lo is None or hi is None:
                raw = [_normalize(forecast, row.get(key)) for key in ("lower", "upper")]
                if all(value is not None for value in raw):
                    lo, hi = sorted(raw)
            if all(_finite(value) for value in (x, lo, hi)) and x >= 0:
                bx.append(x + anchor_offset)
                lower.append(max(ax.get_ylim()[0], min(1.0, lo)))
                upper.append(max(ax.get_ylim()[0], min(1.0, hi)))
        if bx:
            ax.fill_between(bx, lower, upper, color=color, alpha=0.11, linewidth=0, zorder=2)
        points = _stopped_curve(scenario, forecast)
        if points:
            ax.plot([x + anchor_offset for x, _ in points], [y for _, y in points],
                    color=color, linestyle=style, linewidth=1.8, zorder=3)
    _markers(ax, view)
    _summary(ax, view, as_of)
    ax.set_xlabel("Years from snapshot (signed symlog scale)", fontsize=8.3, color=MUTED, labelpad=5)


def _history_panel(ax, view, letter, as_of):
    forecast = view["forecast"]
    anchor = _day(forecast["as_of"])
    # Detail view follows actual publications rather than an arbitrarily old
    # declared reference baseline. Older references remain in the main plot.
    raw = forecast.get("observations", [])
    dates = [_day(row["date"]) for row in raw]
    if not dates:
        dates = [_day(row["date"]) for row in forecast.get("frontier", [])]
    dates = dates or [anchor]
    start, end = min(dates), max(dates)
    if (anchor - end).days <= max(90, (end - start).days):
        end = max(end, anchor)
    span = max((end - start).days, 1)
    pad = max(2, span * 0.05)
    xmin = max(date.min.toordinal(), start.toordinal() - pad)
    xmax = min(date.max.toordinal(), end.toordinal() + pad)
    visible = dict(view, context_points=[row for row in view.get("context_points", [])
                                        if xmin <= _day(row["date"]).toordinal() <= xmax])
    _style_axis(ax, _limits(visible))
    _panel_title(ax, view, letter, as_of)
    coordinate = lambda when: mdates.date2num(_day(when))
    _observations(ax, view, coordinate, history=True)
    ax.set_xlim(mdates.date2num(date.fromordinal(math.floor(xmin))), mdates.date2num(date.fromordinal(math.ceil(xmax))))
    for name, (_, color, style) in MODELS.items():
        fitted = forecast.get("scenarios", {}).get(name, {}).get("fitted_points", [])
        points = [(coordinate(row["date"]), _normalize(forecast, row.get("fitted_value"))) for row in fitted]
        points = [(x, y) for x, y in points if y is not None]
        if len(points) > 1:
            ax.plot(*zip(*points), color=color, linestyle=style, linewidth=1.1, alpha=0.7, zorder=3)
    locator = mdates.AutoDateLocator(minticks=3, maxticks=6)
    ax.xaxis.set_major_locator(locator)
    ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
    ax.set_xlabel("Publication date", fontsize=8.3, color=MUTED, labelpad=5)
    _markers(ax, view)
    context_outside = sum(not start <= _day(row["date"]) <= end for row in view.get("context_points", []))
    records = forecast.get("record_dates", len(forecast.get("frontier", [])))
    note = f"{len(raw)} reported entries; {records} record dates. Dots are observations; colored traces are fitted values."
    if context_outside:
        note += f" {context_outside} context point(s) outside this detail window."
    ax.text(0, -0.255, textwrap.fill(note, width=98), transform=ax.transAxes,
            ha="left", va="top", fontsize=7.6, color=INK, linespacing=1.4)
    ax.text(0, -0.37, _text(view.get("claim_scope", "One exact metric cohort; context is excluded from fitting."), 104),
            transform=ax.transAxes, ha="left", va="top", fontsize=7.3, color=MUTED)


def _legend(fig, *, history=False):
    handles = [Line2D([], [], color=INK, marker="o", markersize=4, linewidth=1.1, label="Published record frontier"),
               Line2D([], [], color="#87929C", marker="x", linestyle="none", markersize=5, label="Context: other cohort"),
               Line2D([], [], color=INK, marker="D", linestyle="none", markersize=5, label="Current value / baseline")]
    handles.extend(Line2D([], [], color=color, linestyle=style, linewidth=1.8,
                          label=label + (" fit" if history else " scenario")) for label, color, style in MODELS.values())
    if not history:
        handles.append(Patch(facecolor="#8296AD", alpha=0.2, label="90% conditional bootstrap bands"))
    handles.append(Line2D([], [], color=INK, marker="s", markerfacecolor="white", linestyle="none", markersize=5,
                          label="Declared/assumed baseline"))
    fig.legend(handles=handles, loc="center", bbox_to_anchor=(0.5, 0.105), ncol=4, frameon=False,
               fontsize=8.5, labelcolor=MUTED, handlelength=2.8, columnspacing=2.0, handletextpad=0.6)


def _figure_title(fig, title, bundle, subtitle):
    fig.suptitle(title, x=0.07, y=0.975, ha="left", color=INK, fontsize=20, fontweight="bold")
    fig.text(0.07, 0.935, f"Snapshot {bundle['as_of']} | {subtitle}", ha="left", va="top", fontsize=10, color=MUTED)
    fetched = _text(bundle.get("updated_at", bundle["as_of"]), 40)
    caption = ("0% is the declared baseline; 100% is an explicit metric target, not a probability of breaking Bitcoin. "
               "Shading is conditional and clipped at target/axes; central curves stop at their first crossing.\n"
               "Absent bands mean insufficient residual history; zero-width bands are uncalibrated, not certainty.")
    fig.text(0.07, 0.045, caption, ha="left", va="top", fontsize=8.2, color=MUTED, wrap=True)
    fig.text(0.07, 0.023, f"Source snapshot updated {fetched}. Definitions and limitations: docs/FORECAST_METHOD.md and the observatory report.",
             ha="left", va="top", fontsize=7.6, color=MUTED)


def _save(fig, directory, name):
    paths = {"svg": str((directory / f"{name}.svg").resolve()), "png": str((directory / f"{name}.png").resolve())}
    fig.savefig(paths["svg"], format="svg", metadata={"Date": None, "Creator": "Bitcoin Cryptanalysis Bench Observatory"}, facecolor="white")
    fig.savefig(paths["png"], format="png", dpi=180, metadata={"Software": "Bitcoin Cryptanalysis Bench Observatory"}, facecolor="white")
    plt.close(fig)
    return paths


def render_all(bundle, output_dir):
    """Write progress/history and optional evidence-sensitivity PNG+SVG charts.

    The returned mapping is {figure_name: {svg: absolute_path, png: absolute_path}}.
    All information is taken from the supplied snapshot; no sources are fetched.
    """
    if not isinstance(bundle, dict) or not isinstance(bundle.get("views"), list):
        raise ValueError("A plot bundle must contain a views list")
    as_of = _day(bundle.get("as_of"))
    views = {}
    for view in bundle["views"]:
        if not isinstance(view, dict) or not isinstance(view.get("view_id"), str) or not isinstance(view.get("forecast"), dict):
            raise ValueError("Each view must have view_id and forecast")
        if view["view_id"] in views:
            raise ValueError("Duplicate view_id in plot bundle")
        if _day(view["forecast"].get("as_of")) > as_of:
            raise ValueError("Forecast as_of is after the bundle snapshot date")
        views[view["view_id"]] = view
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    horizon = max([10.0, *[min(10000.0, view["forecast"].get("policy", {}).get("plot_years", 10)) for view in views.values()]])
    theme = {"font.family": "DejaVu Sans", "font.size": 9, "svg.fonttype": "none",
             "svg.hashsalt": "btcbench-observatory-v1", "axes.unicode_minus": False,
             "figure.facecolor": "white", "savefig.facecolor": "white", "path.simplify": False}
    paths = {}
    with matplotlib.rc_context(theme):
        fig, axes = plt.subplots(2, 2, figsize=(15, 11))
        fig.subplots_adjust(left=0.07, right=0.97, top=0.865, bottom=0.255, wspace=0.20, hspace=0.72)
        for index, (ax, view_id) in enumerate(zip(axes.flat, PRIMARY)):
            if view_id in views:
                _progress_panel(ax, views[view_id], chr(65 + index), as_of, horizon)
            else:
                _empty(ax, view_id, chr(65 + index))
        axes[0, 0].set_ylabel("Progress to the stated threshold", color=MUTED, fontsize=9)
        axes[1, 0].set_ylabel("Progress to the stated threshold", color=MUTED, fontsize=9)
        _figure_title(fig, "Published cryptanalysis progress: three extrapolations", bundle,
                      "Exact metric cohorts | historical records + conditional future paths")
        _legend(fig)
        paths["progress"] = _save(fig, directory, "progress")

        fig, axes = plt.subplots(2, 2, figsize=(15, 11))
        fig.subplots_adjust(left=0.07, right=0.97, top=0.865, bottom=0.255, wspace=0.20, hspace=0.72)
        for index, (ax, view_id) in enumerate(zip(axes.flat, HISTORY)):
            if view_id in views:
                _history_panel(ax, views[view_id], chr(65 + index), as_of)
            else:
                _empty(ax, view_id, chr(65 + index))
        axes[0, 0].set_ylabel("Progress to the stated threshold", color=MUTED, fontsize=9)
        axes[1, 0].set_ylabel("Progress to the stated threshold", color=MUTED, fontsize=9)
        _figure_title(fig, "The historical evidence behind the extrapolations", bundle,
                      "Actual publication dates | current record and fitted historical values")
        _legend(fig, history=True)
        paths["history"] = _save(fig, directory, "history")

        if any(right in views for _, right in STRICT_PAIRS):
            fig, axes = plt.subplots(3, 2, figsize=(15, 14.5))
            fig.subplots_adjust(left=0.07, right=0.97, top=0.87, bottom=0.20, wspace=0.20, hspace=0.76)
            for row, pair in enumerate(STRICT_PAIRS):
                available = [views[key] for key in pair if key in views]
                limits = [_limits(view) for view in available]
                common = (min(lo for lo, _ in limits), max(hi for _, hi in limits)) if limits else (-0.1, 1.2)
                for col, view_id in enumerate(pair):
                    letter = chr(65 + row * 2 + col)
                    if view_id in views:
                        _progress_panel(axes[row, col], views[view_id], letter, as_of, horizon, common)
                    else:
                        _empty(axes[row, col], view_id, letter)
                axes[row, 0].set_ylabel("Progress to the stated threshold", color=MUTED, fontsize=9)
            _figure_title(fig, "Evidence selection changes the scenario", bundle,
                          "Left: exploratory AI-qualified cohort | right: stricter human-accepted cohort")
            _legend(fig)
            paths["sensitivity"] = _save(fig, directory, "sensitivity")
    return paths
