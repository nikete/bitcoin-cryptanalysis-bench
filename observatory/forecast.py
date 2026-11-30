"""Conditional extrapolations of one explicitly comparable published frontier.

No attack is executed here. These scenarios extrapolate reported scalar metrics,
not the probability of a Bitcoin break. The module uses only the standard library.
See docs/FORECAST_METHOD.md for identifiability and bootstrap assumptions.
"""
from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache
import hashlib
import json
import math
import random


YEAR_DAYS = 365.2425
SCHEMA = "btcbench-frontier-forecast-v1"
MODELS = {"constant_rate": 1, "constant_acceleration": 2, "constant_jerk": 3}
DEFAULT_POLICY = {
    "window_years": 20.0,
    "horizon_years": 10000.0,
    "plot_years": 10.0,
    "grid_points": 81,
    "bootstrap_draws": 1000,
    "bootstrap_block_intervals": 3,
    "min_bootstrap_intervals": 6,
    "band_level": 0.90,
    "seed": 0,
    "min_validation_predictions": 3,
    "as_of_plateau": True,
    "sensitivity_windows_years": [5.0, 10.0, 20.0, None],
}


def _number(value, name, *, nonnegative=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    if nonnegative and value < 0:
        raise ValueError(f"{name} must be nonnegative")
    return float(value)


def _date(value, name):
    if not isinstance(value, str):
        raise ValueError(f"{name} must be an ISO YYYY-MM-DD date")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be an ISO YYYY-MM-DD date") from exc
    if parsed.isoformat() != value:
        raise ValueError(f"{name} must use YYYY-MM-DD")
    return parsed


def _policy(overrides):
    supplied = {} if overrides is None else dict(overrides)
    if set(supplied) - set(DEFAULT_POLICY):
        raise ValueError("Unknown forecast policy fields: " + ", ".join(sorted(set(supplied) - set(DEFAULT_POLICY))))
    result = {**DEFAULT_POLICY, **supplied}
    for key in ("window_years", "horizon_years", "plot_years"):
        if key == "window_years" and result[key] is None:
            continue
        if _number(result[key], key) <= 0:
            raise ValueError(f"{key} must be positive")
    for key, low, high in (("grid_points", 2, 1000), ("bootstrap_draws", 0, 5000),
                           ("bootstrap_block_intervals", 1, 1000), ("min_bootstrap_intervals", 2, 1000),
                           ("min_validation_predictions", 1, 1000)):
        if type(result[key]) is not int or not low <= result[key] <= high:
            raise ValueError(f"{key} must be an integer in {low}..{high}")
    if not 0 < _number(result["band_level"], "band_level") < 1:
        raise ValueError("band_level must lie strictly between zero and one")
    if type(result["seed"]) is not int or type(result["as_of_plateau"]) is not bool:
        raise ValueError("seed must be an integer and as_of_plateau a boolean")
    windows = result["sensitivity_windows_years"]
    if not isinstance(windows, (list, tuple)) or len(windows) > 10:
        raise ValueError("sensitivity_windows_years must contain at most ten windows")
    for window in windows:
        if window is not None and _number(window, "sensitivity window") <= 0:
            raise ValueError("Sensitivity windows must be positive or null (all history)")
    result["sensitivity_windows_years"] = list(windows)
    return result


def _history(series, as_of, sign):
    observations = series.get("observations", [])
    if not isinstance(observations, list):
        raise ValueError("observations must be a list")
    rows = []
    for index, row in enumerate(observations):
        if not isinstance(row, dict):
            raise ValueError("Each observation must be an object")
        when = _date(row.get("date"), f"observation {index} date")
        if when > as_of:
            raise ValueError("An observation is dated after as_of")
        for key in ("cohort_id", "metric_version", "unit", "direction"):
            if key in row and row[key] != series[key]:
                raise ValueError(f"Cannot mix observation {key} values in one forecast")
        rows.append({"date": when.isoformat(), "value": _number(row.get("value"), "observation value", nonnegative=True),
                     "source_id": str(row.get("source_id", f"unspecified:{index}")), "kind": "published"})
    rows.sort(key=lambda row: (row["date"], row["source_id"], row["value"]))
    dated = list(rows)
    if series.get("baseline_date") is not None:
        when = _date(series["baseline_date"], "baseline_date")
        if when > as_of:
            raise ValueError("baseline_date is after as_of")
        dated.append({"date": when.isoformat(), "value": series["baseline_value"],
                      "source_id": str(series.get("baseline_source_id", "declared-baseline")), "kind": "declared_baseline"})
    by_day = {}
    for row in dated:
        by_day.setdefault(row["date"], []).append(row)
    frontier, best = [], -math.inf
    for day, entries in sorted(by_day.items()):
        winner = max(entries, key=lambda row: sign * row["value"])
        value = winner["value"]
        if sign * value > best:
            frontier.append({"date": day, "value": value, "kind": winner["kind"],
                             "source_ids": sorted({row["source_id"] for row in entries if row["value"] == value})})
            best = sign * value
    return rows, frontier, len(by_day)


def _window(frontier, as_of, years):
    if not frontier or years is None:
        return list(frontier)
    cutoff = as_of.toordinal() - years * YEAR_DAYS
    selected = [row for row in frontier if _date(row["date"], "date").toordinal() >= cutoff]
    earlier = [row for row in frontier if _date(row["date"], "date").toordinal() < cutoff]
    if selected and earlier:
        selected.insert(0, earlier[-1])  # One preceding record defines the first interval.
    return selected or frontier[-1:]


def _poly(coefficients, x):
    value = 0.0
    for coefficient in reversed(coefficients):
        value = value * x + coefficient
    return value


@lru_cache(maxsize=256)
def _qr_design(xs, degree):
    """Cache the fixed-date design shared by all bootstrap draws."""
    columns = [[x ** power for x in xs] for power in range(degree + 1)]
    q, r = [], [[0.0] * (degree + 1) for _ in range(degree + 1)]
    for j, column in enumerate(columns):
        v = list(column)
        for _ in range(2):
            for i, basis in enumerate(q):
                projection = math.fsum(a * b for a, b in zip(basis, v))
                r[i][j] += projection
                v = [a - projection * b for a, b in zip(v, basis)]
        norm = math.sqrt(math.fsum(value * value for value in v))
        if norm <= 1e-10:
            raise ValueError("Ill-conditioned publication dates")
        r[j][j] = norm
        q.append([value / norm for value in v])
    return q, r


def _least_squares(xs, ys, degree):
    """Reorthogonalized QR on a scaled degree<=3 Vandermonde matrix."""
    q, r = _qr_design(tuple(xs), degree)
    rhs = [math.fsum(a * b for a, b in zip(basis, ys)) for basis in q]
    coefficients = [0.0] * (degree + 1)
    for i in reversed(range(degree + 1)):
        coefficients[i] = (rhs[i] - math.fsum(r[i][j] * coefficients[j] for j in range(i + 1, degree + 1))) / r[i][i]
    tolerance = 1e-12 * max(max(map(abs, coefficients)), max(map(abs, ys)), 1e-12)
    return [0.0 if abs(value) < tolerance else value for value in coefficients]


def _fit(records, as_of, requested_degree, sign, plateau, include_fitted=True):
    current = records[-1]["value"]
    points = [dict(row) for row in records]
    if plateau and points[-1]["date"] < as_of.isoformat():
        points.append({"date": as_of.isoformat(), "value": current, "kind": "as_of_plateau", "source_ids": []})
    degree = min(requested_degree, max(0, len(records) - 1))
    times = [(_date(row["date"], "date") - as_of).days / YEAR_DAYS for row in points]
    scale = max(max(map(abs, times)), 1 / YEAR_DAYS)
    ys = [sign * (row["value"] - current) for row in points]
    while True:
        try:
            scaled = _least_squares([t / scale for t in times], ys, degree) if degree else [math.fsum(ys) / len(ys)]
            coefficients = [value / scale ** power for power, value in enumerate(scaled)]
            if not all(math.isfinite(value) for value in coefficients):
                raise ValueError("Non-finite polynomial coefficients")
            break
        except (ValueError, ArithmeticError):
            if degree == 0:
                coefficients = [0.0]
                break
            degree -= 1
    coefficients += [0.0] * (4 - len(coefficients))
    fitted = [{**row, "fitted_value": current + sign * _poly(coefficients, t)} for row, t in zip(points, times)] if include_fitted else []
    # Forecasts are anchored at the known current frontier, not a fitted level.
    future = [0.0, *coefficients[1:]]
    return {"degree": degree, "polynomial": coefficients, "future": future, "offset": current,
            "fitted_points": fitted, "record_dates": len(records)}


def _turning_points(coefficients):
    c = list(coefficients) + [0.0] * (4 - len(coefficients))
    a, b, d = 3 * c[3], 2 * c[2], c[1]
    if a == 0:
        roots = [-d / b] if b else []
    else:
        discriminant = b * b - 4 * a * d
        if discriminant < 0:
            return []
        root = math.sqrt(discriminant)
        q = -0.5 * (b + math.copysign(root, b))
        roots = [q / a, d / q] if q else [-b / (2 * a)]
    return sorted({root for root in roots if math.isfinite(root) and root > 0})


def _frontier_gain(coefficients, years):
    candidates = [0.0, _poly(coefficients, years)]
    candidates.extend(_poly(coefficients, t) for t in _turning_points(coefficients) if t <= years)
    return max(candidates)


def _gain_series(coefficients, grid):
    turns = [(t, _poly(coefficients, t)) for t in _turning_points(coefficients)]
    return [max([0.0, _poly(coefficients, years), *[value for t, value in turns if t <= years]]) for years in grid]


def _crossing_years(coefficients, remaining):
    """Earliest nonnegative polynomial crossing, including finite positive humps.

    Positive-leading polynomials are bracketed beyond the plotting horizon.
    Infinity means no crossing, rather than a horizon-censored finite root.
    """
    if remaining <= 0:
        return 0.0
    c = list(coefficients)
    while len(c) > 1 and c[-1] == 0:
        c.pop()
    if len(c) == 1:
        return math.inf
    if len(c) == 2:
        return remaining / c[1] if c[1] > 0 else math.inf
    left = 0.0
    for right in _turning_points(c):
        if _poly(c, right) >= remaining:
            break
        left = right
    else:
        if c[-1] <= 0:
            return math.inf
        right = max(1.0, 2 * left + 1.0)
        for _ in range(1024):
            if _poly(c, right) >= remaining:
                break
            right *= 2
            if not math.isfinite(right):
                raise OverflowError("Crossing exceeds numeric range")
        else:
            raise OverflowError("Could not bracket a finite crossing")
    for _ in range(100):
        middle = left + (right - left) / 2
        if _poly(c, middle) >= remaining:
            right = middle
        else:
            left = middle
    return right


def _future_date(as_of, years):
    if not math.isfinite(years):
        return None
    try:
        return (as_of + timedelta(days=math.ceil(years * YEAR_DAYS))).isoformat()
    except (ValueError, OverflowError):
        return None


def _crossing(years, as_of, horizon, missing_threshold=False):
    if missing_threshold:
        return {"status": "unsupported_threshold", "years_to_threshold": None, "date": None,
                "calendar_year": None, "within_horizon": False, "censored_at_horizon": False}
    finite = math.isfinite(years)
    current_year = as_of.year + (as_of - date(as_of.year, 1, 1)).days / YEAR_DAYS
    return {"status": ("already_reached" if years == 0 else "reached" if years <= horizon else
                        "beyond_horizon" if finite else "no_crossing"),
            "years_to_threshold": years if finite else None,
            "date": _future_date(as_of, years), "calendar_year": current_year + years if finite else None,
            "within_horizon": years <= horizon, "censored_at_horizon": finite and years > horizon,
            "unbounded": not finite}


def _quantile(values, q):
    """Nearest-rank quantile preserves infinite noncrossing draws."""
    ordered = sorted(values)
    return ordered[max(0, min(len(ordered) - 1, math.ceil(q * len(ordered)) - 1))]


def crossing_interval(years, *, level=0.90, horizon_years=10000.0):
    """Summarize crossing draws without discarding infinite noncrossers."""
    if not years:
        return {"lower_years": None, "upper_years": None, "lower_unbounded": False,
                "upper_unbounded": False, "draws": 0, "noncrossing_draws": 0, "censored_draws": 0}
    if not 0 < level < 1 or any(math.isnan(value) or value < 0 for value in years):
        raise ValueError("Invalid crossing distribution or interval level")
    tail = (1 - level) / 2
    lower, upper = _quantile(years, tail), _quantile(years, 1 - tail)
    return {"level": level, "lower_years": lower if math.isfinite(lower) else None,
            "upper_years": upper if math.isfinite(upper) else None,
            "lower_unbounded": not math.isfinite(lower), "upper_unbounded": not math.isfinite(upper),
            "lower_censored_at_horizon": math.isfinite(lower) and lower > horizon_years,
            "upper_censored_at_horizon": math.isfinite(upper) and upper > horizon_years,
            "draws": len(years), "noncrossing_draws": sum(math.isinf(value) for value in years),
            "censored_draws": sum(math.isfinite(value) and value > horizon_years for value in years),
            "within_horizon_draws": sum(value <= horizon_years for value in years),
            "interpretation": "Conditional resampling frequencies, not probabilities of a Bitcoin break"}


def _rolling_validation(frontier, requested_degree, sign, policy):
    errors, linear_errors, persistence_errors = [], [], []
    for i in range(requested_degree + 1, len(frontier)):
        origin = _date(frontier[i - 1]["date"], "date")
        train = _window(frontier[:i], origin, policy["window_years"])
        if len(train) < requested_degree + 1:
            continue
        candidate = _fit(train, origin, requested_degree, sign, False, False)
        linear = _fit(train, origin, 1, sign, False, False)
        if candidate["degree"] != requested_degree:
            continue
        years = (_date(frontier[i]["date"], "date") - origin).days / YEAR_DAYS
        observed_gain = sign * (frontier[i]["value"] - train[-1]["value"])
        errors.append(abs(_frontier_gain(candidate["future"], years) - observed_gain))
        linear_errors.append(abs(_frontier_gain(linear["future"], years) - observed_gain))
        persistence_errors.append(abs(observed_gain))
    mean = lambda values: math.fsum(values) / len(values) if values else None
    mae, linear_mae = mean(errors), mean(linear_errors)
    return {"predictions": len(errors), "mae": mae, "linear_mae": linear_mae,
            "persistence_mae": mean(persistence_errors),
            "enough_holdouts": len(errors) >= policy["min_validation_predictions"],
            "beats_linear": mae < linear_mae if errors else None,
            "interpretation": "Next published record at its observed date; not a model of discovery arrival times"}


def _bootstrap(records, fitted, degree, as_of, sign, grid, remaining, policy, seed):
    intervals = len(records) - 1
    result = {"method": "moving-block residual-rate bootstrap on publication intervals",
              "calibrated": False, "requested_draws": policy["bootstrap_draws"], "draws": 0,
              "publication_intervals": intervals, "block_intervals": policy["bootstrap_block_intervals"],
              "band_level": policy["band_level"], "crossing_interval": crossing_interval([]),
              "assumptions": ["Exact cohort and reported metrics are accepted as input",
                              "Publication dates and model order are conditioned on",
                              "Centered recent increment-rate residuals are locally stationary within blocks",
                              "Shape-constrained synthetic increments preserve a record frontier",
                              "Unobserved breakthroughs and structural model error are not sampled"]}
    if not policy["bootstrap_draws"] or intervals < max(policy["min_bootstrap_intervals"], degree + 1):
        result.update(status="insufficient_intervals" if policy["bootstrap_draws"] else "disabled",
                      warning="No calibrated uncertainty is available; a scenario is not certainty")
        return result, None
    times = [(_date(row["date"], "date") - as_of).days / YEAR_DAYS for row in records]
    spans = [b - a for a, b in zip(times, times[1:])]
    expected = [_poly(fitted["polynomial"], b) - _poly(fitted["polynomial"], a) for a, b in zip(times, times[1:])]
    observed = [sign * (b["value"] - a["value"]) for a, b in zip(records, records[1:])]
    residuals = [(actual - predicted) / span for actual, predicted, span in zip(observed, expected, spans)]
    center = math.fsum(residuals) / len(residuals)
    residuals = [value - center for value in residuals]
    spread = max(residuals) - min(residuals)
    degenerate = spread <= 1e-10 * max(1.0, max(map(abs, residuals)))
    rng = random.Random(seed)
    block = min(policy["bootstrap_block_intervals"], intervals)
    curves, crossings = [[] for _ in grid], []
    for _ in range(policy["bootstrap_draws"]):
        sampled = []
        while len(sampled) < intervals:
            start = rng.randrange(intervals - block + 1)
            sampled.extend(residuals[start:start + block])
        synthetic = [dict(records[0])]
        value = records[0]["value"]
        for index, row in enumerate(records[1:]):
            gain = max(0.0, expected[index] + sampled[index] * spans[index])
            value += sign * gain
            synthetic.append({**row, "value": value})
        draw = _fit(synthetic, as_of, degree, sign, policy["as_of_plateau"], False)
        for column, gain in zip(curves, _gain_series(draw["future"], grid)):
            column.append(records[-1]["value"] + sign * gain)
        if remaining is not None:
            crossings.append(_crossing_years(draw["future"], remaining))
    tail = (1 - policy["band_level"]) / 2
    bands = [(_quantile(column, tail), _quantile(column, 1 - tail)) for column in curves]
    result.update(draws=policy["bootstrap_draws"], status="degenerate_no_variation" if degenerate else "conditional",
                  crossing_interval=crossing_interval(crossings, level=policy["band_level"], horizon_years=policy["horizon_years"]),
                  warning=("Residual resampling is degenerate; zero width does not imply certainty" if degenerate else
                           "Conditional bootstrap sensitivity only; coverage is not established for cryptanalytic progress"))
    return result, bands


def _finite(value):
    return value if math.isfinite(value) else None


def forecast_series(series, *, as_of, policy=None):
    """Return three inspectable scenarios for one versioned metric cohort.

    Required series fields: series_id, cohort_id, metric_version, direction,
    unit, baseline_value, observations. Supply scenario_threshold (or threshold)
    for crossing estimates. A dated known baseline can identify a two-point rate.
    All dates refer to publication/evidence dates, not repeated scrape dates.
    """
    if not isinstance(series, dict):
        raise ValueError("series must be an object")
    series = dict(series)
    for key in ("series_id", "cohort_id", "metric_version", "unit"):
        if not isinstance(series.get(key), str) or not series[key].strip():
            raise ValueError(f"{key} must be an explicit nonempty string")
    if series.get("direction") not in ("higher", "lower"):
        raise ValueError("direction must be higher or lower")
    sign = 1 if series["direction"] == "higher" else -1
    baseline = series["baseline_value"] = _number(series.get("baseline_value"), "baseline_value", nonnegative=True)
    threshold = series.get("scenario_threshold", series.get("threshold"))
    if threshold is not None:
        threshold = _number(threshold, "scenario_threshold", nonnegative=True)
        if sign * (threshold - baseline) <= 0:
            raise ValueError("scenario_threshold must advance beyond baseline_value in the declared direction")
    if "scenario_threshold" in series and "threshold" in series and series["threshold"] != threshold:
        raise ValueError("Conflicting threshold aliases")
    as_of = _date(as_of, "as_of")
    policy = _policy(policy)
    raw, frontier, publication_days = _history(series, as_of, sign)
    warnings = ["Extrapolations of a selected metric and threshold; not probabilities or dates of a Bitcoin break"]
    if not frontier:
        frontier = [{"date": as_of.isoformat(), "value": baseline, "kind": "assumed_current_baseline", "source_ids": []}]
        warnings.append("No dated observations: current value defaults to the stated baseline and progress rate to zero")
    current = frontier[-1]["value"]
    gap = None if threshold is None else sign * (threshold - baseline)
    progress = lambda value: None if gap is None else sign * (value - baseline) / gap
    selected = _window(frontier, as_of, policy["window_years"])
    if threshold is None:
        warnings.append("No explicit scenario threshold supplied; crossing and normalized progress are unsupported")
    if len(selected) < 4:
        warnings.append("Sparse record dates: unidentifiable acceleration/jerk coefficients are set to zero")
    stale = (as_of - _date(frontier[-1]["date"], "date")).days / YEAR_DAYS
    if stale > 0:
        warnings.append("A single as-of plateau boundary represents the published frontier; it is not an independent record")
    horizon = policy["horizon_years"]
    plot = min(policy["plot_years"], horizon)
    grid = [math.expm1(math.log1p(plot * YEAR_DAYS) * i / (policy["grid_points"] - 1)) / YEAR_DAYS
            for i in range(policy["grid_points"])]
    remaining = None if threshold is None else sign * (threshold - current)
    scenarios = {}
    for name, degree in MODELS.items():
        fitted = _fit(selected, as_of, degree, sign, policy["as_of_plateau"])
        coefficients = fitted["future"]
        validation = _rolling_validation(frontier, degree, sign, policy)
        flags = []
        if fitted["degree"] < degree:
            flags.append(f"Only degree {fitted['degree']} is identifiable; higher derivatives are explicitly zero")
        if not validation["enough_holdouts"]:
            flags.append("Insufficient rolling-origin validation; this scenario lacks held-out support")
        elif degree > 1 and not validation["beats_linear"]:
            flags.append("Higher-order model did not beat the linear model on the available rolling origins")
        if validation["enough_holdouts"] and validation["mae"] > validation["persistence_mae"]:
            flags.append("Rolling-origin error exceeds persistence; the scenario has no demonstrated predictive advantage over an unchanged frontier")
        if coefficients[1] < 0:
            flags.append("Fitted initial pace is negative; the plotted record envelope plateaus until a new maximum")
        seed_text = json.dumps([policy["seed"], series["series_id"], series["metric_version"], name])
        seed = int.from_bytes(hashlib.sha256(seed_text.encode()).digest()[:8], "big")
        bootstrap, bands = _bootstrap(selected, fitted, degree, as_of, sign, grid, remaining, policy, seed)
        years = math.inf if remaining is None else _crossing_years(coefficients, remaining)
        curve = []
        for index, t in enumerate(grid):
            value = current + sign * _frontier_gain(coefficients, t)
            low, high = bands[index] if bands else (None, None)
            fractions = sorted([progress(low), progress(high)]) if bands and gap else [None, None]
            curve.append({"years_ahead": t, "date": _future_date(as_of, t), "value": _finite(value),
                          "progress_fraction": _finite(progress(value)) if gap else None,
                          "lower": _finite(low) if low is not None else None,
                          "upper": _finite(high) if high is not None else None,
                          "progress_lower": _finite(fractions[0]) if fractions[0] is not None else None,
                          "progress_upper": _finite(fractions[1]) if fractions[1] is not None else None})
        scenarios[name] = {"requested_degree": degree, "effective_degree": fitted["degree"],
                           "status": "estimated" if fitted["degree"] == degree else "fallback",
                           "fallback_reason": flags[0] if fitted["degree"] < degree else None,
                           "reliability": "low" if flags else "conditionally_supported", "warnings": flags,
                           "coefficients": {"rate": coefficients[1], "acceleration": 2 * coefficients[2], "jerk": 6 * coefficients[3]},
                           "coefficient_units": f"oriented {series['unit']} per year, year^2, year^3",
                           "fitted_points": fitted["fitted_points"], "rolling_validation": validation,
                           "point_estimate_crossing": _crossing(years, as_of, horizon, threshold is None),
                           "curve": curve, "bootstrap": bootstrap}
    sensitivity = []
    for window in policy["sensitivity_windows_years"]:
        records = _window(frontier, as_of, window)
        models = {}
        for name, degree in MODELS.items():
            fitted = _fit(records, as_of, degree, sign, policy["as_of_plateau"], False)
            years = math.inf if remaining is None else _crossing_years(fitted["future"], remaining)
            models[name] = {"effective_degree": fitted["degree"], "record_dates": len(records),
                            "point_estimate_crossing": _crossing(years, as_of, horizon, threshold is None)}
        sensitivity.append({"window_years": window, "scenarios": models})
    return {"schema": SCHEMA, **{key: series[key] for key in ("series_id", "cohort_id", "metric_version", "direction", "unit")},
            "as_of": as_of.isoformat(), "baseline_value": baseline, "scenario_threshold": threshold,
            "threshold_label": series.get("threshold_label", "Explicit scenario threshold"),
            "threshold_kind": series.get("threshold_kind", "conditional_metric_proxy"),
            "current_value": current, "progress_fraction": progress(current), "policy": policy,
            "observations": raw, "frontier": [{**row, "progress_fraction": progress(row["value"])} for row in frontier],
            "publication_days": publication_days, "record_dates": len(frontier), "fit_record_dates": len(selected),
            "years_since_latest_record": stale, "warnings": warnings, "scenarios": scenarios,
            "window_sensitivity": sensitivity,
            "uncertainty_label": "Conditional bootstrap sensitivity, with no established coverage for cryptanalysis progress"}
