#!/usr/bin/env python3
"""Write an exact, dependency-free SVG of measured ECC operation scaling.

Usage:
    python scripts/plot_scaling.py results/baselines.json --output docs/SCALING.svg

Reports are audited through btcbench.leaderboard.summarize before plotting.
Different suites, machines, limits, or harness versions remain separate cohorts;
use --cohort PREFIX when passing reports from more than one cohort. Only cells
with all required trials present and successful receive a numerical data point.
The separate exclusion rail has no operation-count interpretation.
"""

from __future__ import annotations

import argparse
import html
import json
import math
from pathlib import Path
import sys
import textwrap

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from btcbench.leaderboard import summarize  # noqa: E402


STYLE = {
    "brute-force": {"color": "#b45309", "label": "Brute force", "shape": "square"},
    "bsgs": {"color": "#2563eb", "label": "Baby-step giant-step", "shape": "circle"},
    "pollard-rho": {"color": "#7c3aed", "label": "Pollard rho", "shape": "triangle"},
}
TRACKS = ("ecdlp-toy", "ecdlp-interval")


def escape(value) -> str:
    return html.escape(str(value), quote=True)


def tag_text(x: float, y: float, value: str, css: str = "body", anchor: str = "start") -> str:
    return f'<text x="{x:.2f}" y="{y:.2f}" class="{css}" text-anchor="{anchor}">{escape(value)}</text>'


def marker(x: float, y: float, solver: str, title: str = "", size: float = 5) -> str:
    style = STYLE[solver]
    attrs = f'fill="{style["color"]}" stroke="#fff" stroke-width="1.3"'
    label = f"<title>{escape(title)}</title>" if title else ""
    if style["shape"] == "circle":
        return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{size:.2f}" {attrs}>{label}</circle>'
    if style["shape"] == "square":
        return f'<rect x="{x-size:.2f}" y="{y-size:.2f}" width="{2*size:.2f}" height="{2*size:.2f}" rx="1" {attrs}>{label}</rect>'
    return f'<polygon points="{x:.2f},{y-size-1:.2f} {x-size-1:.2f},{y+size:.2f} {x+size+1:.2f},{y+size:.2f}" {attrs}>{label}</polygon>'


def x_value(row: dict) -> float:
    params = row["parameters"]
    if row["track"] == "ecdlp-toy":
        order = params.get("order")
        if type(order) is not int or order < 2:
            raise ValueError("Toy rows need a valid actual subgroup order")
        return math.log2(order)
    return float(params["bits"])


def inclusion(row: dict) -> tuple[bool, str]:
    if row["attempted"] != row["expected"] or not row["rankable"]:
        return False, f'{row["attempted"]}/{row["expected"]} trials recorded'
    if row["solved"] != row["expected"]:
        return False, f'{row["solved"]}/{row["expected"]} solved'
    value = row["declared_work_per_success"]
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or value <= 0:
        return False, "no positive finite operation count"
    return True, ""


def ticks(low: float, high: float, target: int = 6) -> list[float]:
    span = max(high - low, 1)
    step = max(1, math.ceil(span / target))
    start, stop = math.floor(low / step) * step, math.ceil(high / step) * step
    if start == stop:
        stop += step
    return [float(value) for value in range(start, stop + step, step)]


def render(cohort: dict) -> str:
    rows = [r for r in cohort["rows"] if r["track"] in TRACKS and r["solver"] in STYLE]
    if not rows:
        raise ValueError("This cohort has no supported ECC baseline rows")
    included, excluded = [], []
    for row in rows:
        ok, reason = inclusion(row)
        (included if ok else excluded).append((row, reason))
    excluded_descriptions = []
    for row, reason in excluded:
        track = "toy" if row["track"] == "ecdlp-toy" else "interval"
        excluded_descriptions.append(f'{track} bits={row["parameters"]["bits"]}, {STYLE[row["solver"]]["label"]}: {reason}')
    if excluded_descriptions:
        exclusion_lines = textwrap.wrap("Excluded cells: " + "; ".join(excluded_descriptions) + ".", width=158)
    else:
        exclusion_lines = ["Excluded cells: none; every displayed cell contains all required successful trials."]
    source_name = str(cohort["suite_name"])
    if len(source_name) > 90:
        source_name = source_name[:87] + "..."
    successful_trial_counts = [r["expected"] for r, _ in included]
    trials = (str(min(successful_trial_counts)) if len(set(successful_trial_counts)) == 1
              else f'{min(successful_trial_counts)}–{max(successful_trial_counts)}') if successful_trial_counts else "0"
    footer = [
        f"Measured trials per plotted cell: {trials}. Suite: {source_name}. Cohort: {cohort['id'][:12]}.",
        "Points are log₂ of arithmetic mean additions. Lines join measured successful points only; no fitted exponent or extrapolation.",
        "Reference counters include setup and internal checks. Work counts are declared; witnesses are independently reverified.",
        "These empirical, local baseline measurements and tiny samples do not establish asymptotic scaling or a production Bitcoin weakness.",
    ] + exclusion_lines
    width, height = 1280, 690 + 20 * len(footer)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        '<title id="title">Empirical elliptic-curve scaling</title>',
        '<desc id="desc">Two panels compare measured native group additions for synthetic toy-group and secp256k1 interval discrete logarithms. Only complete all-success parameter cells are plotted; failed or incomplete cells appear on a separate exclusion rail. No asymptotic fit or production attack is claimed.</desc>',
        '<style>text{font-family:system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;fill:#15263b}.title{font-size:29px;font-weight:700}.subtitle{font-size:15px;fill:#475569}.panel{font-size:20px;font-weight:650}.body{font-size:13px}.tick{font-size:12px;fill:#475569}.axis{font-size:14px;font-weight:550}.note{font-size:12px;fill:#475569}.rail{font-size:11px;fill:#64748b}</style>',
        f'<rect width="{width}" height="{height}" fill="#f8fafc"/>',
        tag_text(50, 48, "Empirical elliptic-curve scaling", "title"),
        tag_text(50, 77, "Native group additions, including setup · complete successful cells only · lower is better", "subtitle"),
    ]
    for solver, x in zip(STYLE, (58, 252, 533)):
        parts.append(marker(x, 109, solver))
        parts.append(tag_text(x + 14, 114, STYLE[solver]["label"]))
    parts += [
        '<path d="M 784 104 L 794 114 M 784 114 L 794 104" stroke="#64748b" stroke-width="2"/>',
        tag_text(804, 114, "Excluded cell (separate rail)", "note"),
    ]
    y_top, y_bottom = 198.0, 543.0
    y_values = [math.log2(row["declared_work_per_success"]) for row, _ in included]
    y_ticks = ticks(min(y_values, default=0) - 0.3, max(y_values, default=1) + 0.3)
    y_min, y_max = y_ticks[0], y_ticks[-1]
    sy = lambda value: y_bottom - (value - y_min) / (y_max - y_min) * (y_bottom - y_top)
    for panel_index, track in enumerate(TRACKS):
        left = 87.0 + panel_index * 629
        right = left + 470
        panel_rows = [r for r in rows if r["track"] == track]
        x_values = [x_value(r) for r in panel_rows]
        x_ticks = ticks(min(x_values, default=0) - 0.15, max(x_values, default=1) + 0.15)
        x_min, x_max = x_ticks[0], x_ticks[-1]
        sx = lambda value: left + (value - x_min) / (x_max - x_min) * (right - left)
        title = "Toy prime-order curves" if track == "ecdlp-toy" else "Real secp256k1, bounded interval"
        subtitle = "Ordinary y² = x³ + 7; exact subgroup orders" if track == "ecdlp-toy" else "Only the unknown scalar interval is reduced"
        parts += [
            f'<rect x="{left-38:.1f}" y="138" width="552" height="510" rx="12" fill="#fff" stroke="#e2e8f0"/>',
            tag_text(left, 166, title, "panel"), tag_text(left, 187, subtitle, "note"),
        ]
        for value in y_ticks:
            y = sy(value)
            parts.append(f'<path d="M {left:.2f} {y:.2f} H {right:.2f}" stroke="#e2e8f0" stroke-width="1"/>')
            parts.append(tag_text(left - 10, y + 4, f"{value:g}", "tick", "end"))
        for value in x_ticks:
            x = sx(value)
            parts.append(f'<path d="M {x:.2f} {y_top:.2f} V {y_bottom:.2f}" stroke="#eef2f7" stroke-width="1"/>')
            parts.append(tag_text(x, y_bottom + 19, f"{value:g}", "tick", "middle"))
        parts.append(f'<path d="M {left:.2f} {y_top:.2f} V {y_bottom:.2f} H {right:.2f}" fill="none" stroke="#94a3b8" stroke-width="1.2"/>')
        ylabel = "log₂(mean group additions)"
        parts.append(f'<text transform="translate({left-40:.2f},{(y_top+y_bottom)/2:.2f}) rotate(-90)" class="axis" text-anchor="middle">{escape(ylabel)}</text>')
        xlabel = "log₂(actual subgroup order n)" if track == "ecdlp-toy" else "Unknown interval bits: log₂(interval width)"
        parts.append(tag_text((left + right) / 2, 622, xlabel, "axis", "middle"))
        rail_y = 585.0
        parts.append(f'<path d="M {left:.2f} {rail_y:.2f} H {right:.2f}" stroke="#cbd5e1" stroke-dasharray="3 4"/>')
        parts.append(tag_text(left, rail_y + 15, "exclusions (no y-value)", "rail"))
        for solver_index, solver in enumerate(STYLE):
            series = sorted((r for r in panel_rows if r["solver"] == solver), key=x_value)
            previous = None
            for row in series:
                ok, reason = inclusion(row)
                x = sx(x_value(row))
                if not ok:
                    # A separate rail is explicitly nonnumeric: never assign a
                    # fabricated operation count to a failure or missing trial.
                    y = rail_y + (solver_index - 1) * 7
                    color = STYLE[solver]["color"]
                    parts.append(f'<path d="M {x-4:.2f} {y-4:.2f} L {x+4:.2f} {y+4:.2f} M {x-4:.2f} {y+4:.2f} L {x+4:.2f} {y-4:.2f}" stroke="{color}" stroke-width="2"><title>{escape(STYLE[solver]["label"] + ": " + reason)}</title></path>')
                    previous = None  # Never draw a bridge across excluded cells.
                    continue
                y = sy(math.log2(row["declared_work_per_success"]))
                if previous is not None:
                    parts.append(f'<path d="M {previous[0]:.2f} {previous[1]:.2f} L {x:.2f} {y:.2f}" fill="none" stroke="{STYLE[solver]["color"]}" stroke-width="1.6" opacity="0.65"/>')
                title = (f'{STYLE[solver]["label"]}: {row["label"]}; '
                         f'{row["declared_work_per_success"]:,.2f} mean group additions; '
                         f'{row["solved"]}/{row["expected"]} trials solved')
                parts.append(marker(x, y, solver, title))
                previous = x, y
        if not any(inclusion(r)[0] for r in panel_rows):
            parts.append(tag_text((left + right) / 2, (y_top + y_bottom) / 2, "No complete successful cells", "note", "middle"))
    for i, line in enumerate(footer):
        parts.append(tag_text(50, 680 + 20 * i, line, "note"))
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("reports", nargs="+", type=Path)
    parser.add_argument("--output", type=Path, default=Path("docs/SCALING.svg"))
    parser.add_argument("--cohort", help="Exact ID or unambiguous ID prefix; required when reports span cohorts")
    args = parser.parse_args()
    try:
        reports = [json.loads(path.read_text(), parse_constant=lambda v: (_ for _ in ()).throw(ValueError(f"Nonfinite JSON: {v}"))) for path in args.reports]
        cohorts = summarize(reports)  # Independently verifies every claimed solution.
        if args.cohort:
            cohorts = [c for c in cohorts if c["id"].startswith(args.cohort)]
        if len(cohorts) != 1:
            candidates = ", ".join(c["id"][:12] for c in cohorts) or "none"
            raise ValueError(f"Select one cohort with --cohort; matching cohorts: {candidates}")
        svg = render(cohorts[0])
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(svg)
        print(f"Wrote {args.output} from audited cohort {cohorts[0]['id'][:12]}")
        return 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"plot_scaling: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
