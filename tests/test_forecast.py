"""Synthetic forecasting checks; no attack code or upstream service is used."""
from datetime import date, timedelta
import json
import math
import unittest

from observatory.forecast import YEAR_DAYS, _crossing_years, _frontier_gain, crossing_interval, forecast_series


def series(values, *, lower=False, threshold=100, start=date(2010, 1, 1), step=365):
    return {"series_id": "synthetic", "cohort_id": "exact-task-and-evidence-v1",
            "metric_version": "test-v1", "unit": "synthetic units",
            "direction": "lower" if lower else "higher", "baseline_value": 128 if lower else 0,
            "scenario_threshold": threshold,
            "observations": [{"date": (start + timedelta(days=index * step)).isoformat(),
                              "value": value, "source_id": f"record-{index}"}
                             for index, value in enumerate(values)]}


def forecast(data, **policy):
    as_of = data["observations"][-1]["date"] if data["observations"] else "2026-11-30"
    return forecast_series(data, as_of=as_of, policy={"bootstrap_draws": 0, "grid_points": 11,
                                                    "window_years": None, **policy})


class ForecastTests(unittest.TestCase):
    def test_exact_linear_decline_and_normalization(self):
        values = [128 - 2 * index * 365 / YEAR_DAYS for index in range(12)]
        result = forecast(series(values, lower=True, threshold=80))
        self.assertAlmostEqual(result["progress_fraction"], (128 - values[-1]) / 48)
        for scenario in result["scenarios"].values():
            self.assertAlmostEqual(scenario["coefficients"]["rate"], 2, places=9)
            self.assertAlmostEqual(scenario["coefficients"]["acceleration"], 0, places=9)
            self.assertAlmostEqual(scenario["coefficients"]["jerk"], 0, places=9)
            self.assertAlmostEqual(scenario["point_estimate_crossing"]["years_to_threshold"], (values[-1] - 80) / 2, places=8)
            self.assertEqual(scenario["curve"][0]["value"], values[-1])

    def test_known_acceleration_and_zero_width_is_not_certainty(self):
        times = [index * 365 / YEAR_DAYS for index in range(12)]
        values = [10 + t + 0.2 * t * t for t in times]
        result = forecast(series(values, threshold=120), bootstrap_draws=60)
        scenario = result["scenarios"]["constant_acceleration"]
        rate = 1 + 0.4 * times[-1]
        self.assertAlmostEqual(scenario["coefficients"]["rate"], rate, places=8)
        self.assertAlmostEqual(scenario["coefficients"]["acceleration"], 0.4, places=8)
        expected = (-rate + math.sqrt(rate * rate + 0.8 * (120 - values[-1]))) / 0.4
        self.assertAlmostEqual(scenario["point_estimate_crossing"]["years_to_threshold"], expected, places=8)
        self.assertTrue(scenario["rolling_validation"]["enough_holdouts"])
        self.assertTrue(scenario["rolling_validation"]["beats_linear"])
        self.assertEqual(scenario["bootstrap"]["status"], "degenerate_no_variation")
        self.assertFalse(scenario["bootstrap"]["calibrated"])
        self.assertIn("does not imply certainty", scenario["bootstrap"]["warning"])

    def test_known_jerk(self):
        times = [index * 365 / YEAR_DAYS for index in range(12)]
        function = lambda t: 10 + 0.3 * t + 0.05 * t * t + (0.02 / 6) * t ** 3
        result = forecast(series([function(t) for t in times], threshold=function(times[-1] + 5)))
        scenario = result["scenarios"]["constant_jerk"]
        self.assertAlmostEqual(scenario["coefficients"]["rate"], 0.3 + 0.1 * times[-1] + 0.01 * times[-1] ** 2, places=8)
        self.assertAlmostEqual(scenario["coefficients"]["acceleration"], 0.1 + 0.02 * times[-1], places=8)
        self.assertAlmostEqual(scenario["coefficients"]["jerk"], 0.02, places=8)
        self.assertAlmostEqual(scenario["point_estimate_crossing"]["years_to_threshold"], 5, places=8)
        self.assertTrue(scenario["rolling_validation"]["beats_linear"])

    def test_single_point_always_provides_three_explicit_zero_rate_scenarios(self):
        result = forecast(series([12], threshold=64), bootstrap_draws=30)
        self.assertEqual(len(result["scenarios"]), 3)
        for scenario in result["scenarios"].values():
            self.assertEqual(scenario["effective_degree"], 0)
            self.assertEqual(scenario["status"], "fallback")
            self.assertEqual(scenario["point_estimate_crossing"]["status"], "no_crossing")
            self.assertEqual(scenario["bootstrap"]["status"], "insufficient_intervals")
            self.assertTrue(all(point["value"] == 12 for point in scenario["curve"]))

    def test_dated_baseline_identifies_secant_but_not_acceleration(self):
        data = series([16], threshold=64, start=date(2020, 1, 1))
        data.update(baseline_value=0, baseline_date="2010-01-01", baseline_source_id="known-reference")
        result = forecast(data)
        expected_rate = 16 / ((date(2020, 1, 1) - date(2010, 1, 1)).days / YEAR_DAYS)
        for scenario in result["scenarios"].values():
            self.assertEqual(scenario["effective_degree"], 1)
            self.assertAlmostEqual(scenario["coefficients"]["rate"], expected_rate)
            self.assertEqual(scenario["coefficients"]["acceleration"], 0)
            self.assertEqual(scenario["coefficients"]["jerk"], 0)

    def test_three_dates_keep_unvalidated_quadratic_with_a_warning(self):
        data = series([1, 2, 8], threshold=64)
        result = forecast(data)
        acceleration = result["scenarios"]["constant_acceleration"]
        jerk = result["scenarios"]["constant_jerk"]
        self.assertEqual(acceleration["status"], "estimated")
        self.assertEqual(acceleration["reliability"], "low")
        self.assertFalse(acceleration["rolling_validation"]["enough_holdouts"])
        self.assertEqual(jerk["effective_degree"], 2)
        self.assertEqual(jerk["coefficients"]["jerk"], 0)

    def test_scenario_losing_to_persistence_is_flagged_but_still_extrapolated(self):
        result = forecast(series([0, 10, 10.1, 10.2, 10.3, 10.31, 10.32, 10.33, 10.34, 10.35]))
        self.assertEqual(len(result["scenarios"]), 3)
        rate = result["scenarios"]["constant_rate"]
        validation = rate["rolling_validation"]
        self.assertTrue(validation["enough_holdouts"])
        self.assertGreater(validation["mae"], validation["persistence_mae"])
        self.assertEqual(rate["reliability"], "low")
        self.assertTrue(any("exceeds persistence" in warning for warning in rate["warnings"]))
        self.assertGreater(rate["coefficients"]["rate"], 0)
        self.assertIsNotNone(rate["point_estimate_crossing"]["years_to_threshold"])
        self.assertGreater(len(rate["curve"]), 1)

    def test_same_day_submissions_and_daily_plateaus_do_not_inflate_sample_size(self):
        data = series([1, 2], threshold=64)
        data["observations"].extend([dict(data["observations"][-1], source_id=f"duplicate-{i}") for i in range(50)])
        end = date(2012, 1, 1)
        for i in range(10):
            data["observations"].append({"date": (end + timedelta(days=i)).isoformat(), "value": 2, "source_id": f"plateau-{i}"})
        result = forecast_series(data, as_of="2013-01-01", policy={"bootstrap_draws": 0})
        self.assertEqual(result["record_dates"], 2)
        for scenario in result["scenarios"].values():
            self.assertEqual(scenario["effective_degree"], 1)
            boundary = [point for point in scenario["fitted_points"] if point["kind"] == "as_of_plateau"]
            self.assertEqual(len(boundary), 1)
            self.assertEqual(len(scenario["fitted_points"]), 3)

    def test_no_history_uses_declared_baseline_without_inventing_a_date(self):
        data = series([], lower=True, threshold=80)
        result = forecast(data)
        self.assertEqual(result["current_value"], 128)
        self.assertEqual(result["publication_days"], 0)
        self.assertEqual(result["frontier"][0]["kind"], "assumed_current_baseline")
        self.assertTrue(all(s["point_estimate_crossing"]["status"] == "no_crossing" for s in result["scenarios"].values()))

    def test_crossing_beyond_calendar_range_is_finite_and_censored_not_infinite(self):
        result = forecast(series([0, 1], threshold=100000, start=date(2025, 1, 1)))
        crossing = result["scenarios"]["constant_rate"]["point_estimate_crossing"]
        self.assertGreater(crossing["years_to_threshold"], 10000)
        self.assertEqual(crossing["status"], "beyond_horizon")
        self.assertTrue(crossing["censored_at_horizon"])
        self.assertFalse(crossing["unbounded"])
        self.assertIsNone(crossing["date"])
        self.assertGreater(crossing["calendar_year"], 9999)
        json.dumps(result, allow_nan=False)

    def test_crossing_distribution_retains_infinite_draws_and_finite_censoring(self):
        interval = crossing_interval([1, 2, 3, 50000, math.inf], level=0.8, horizon_years=10000)
        self.assertIsNone(interval["upper_years"])
        self.assertTrue(interval["upper_unbounded"])
        self.assertEqual(interval["noncrossing_draws"], 1)
        self.assertEqual(interval["censored_draws"], 1)
        finite = crossing_interval([20000] * 10, horizon_years=10000)
        self.assertEqual(finite["upper_years"], 20000)
        self.assertFalse(finite["upper_unbounded"])
        self.assertTrue(finite["upper_censored_at_horizon"])
        self.assertEqual(finite["noncrossing_draws"], 0)

    def test_bootstrap_is_deterministic_and_keeps_non_crossing_paths(self):
        data = series([0, 1.1, 1.5, 2.4, 2.8, 4, 4.2, 5.1, 5.2, 6.8, 7, 7.1])
        left = forecast(data, bootstrap_draws=80, seed=7)
        right = forecast(data, bootstrap_draws=80, seed=7)
        self.assertEqual(left, right)
        interval = left["scenarios"]["constant_acceleration"]["bootstrap"]["crossing_interval"]
        self.assertGreater(interval["noncrossing_draws"], 0)
        self.assertGreater(interval["within_horizon_draws"], 0)
        self.assertTrue(interval["upper_unbounded"])
        json.dumps(left, allow_nan=False)

    def test_first_crossing_and_record_envelope_handle_turnovers(self):
        self.assertAlmostEqual(_crossing_years([0, 2, -1, 0], 0.75), 0.5)
        self.assertTrue(math.isinf(_crossing_years([0, 2, -1, 0], 1.1)))
        self.assertAlmostEqual(_frontier_gain([0, 2, -1, 0], 5), 1)
        self.assertEqual(_frontier_gain([0, -1, 0, 0], 5), 0)
        self.assertTrue(math.isinf(_crossing_years([0, -1, 0, 0], 1)))
        self.assertAlmostEqual(_crossing_years([0, 0, 0, 1], 1000), 10)

    def test_current_value_past_threshold_is_not_clipped(self):
        result = forecast(series([10, 70], threshold=64))
        self.assertGreater(result["progress_fraction"], 1)
        self.assertTrue(all(s["point_estimate_crossing"]["status"] == "already_reached" for s in result["scenarios"].values()))

    def test_missing_threshold_keeps_scenarios_but_no_break_date(self):
        data = series([1, 2, 3])
        data["scenario_threshold"] = None
        result = forecast(data)
        self.assertIsNone(result["progress_fraction"])
        self.assertEqual(len(result["scenarios"]), 3)
        self.assertTrue(all(s["point_estimate_crossing"]["status"] == "unsupported_threshold" for s in result["scenarios"].values()))

    def test_dates_policy_and_metric_cohorts_are_validated(self):
        data = series([1, 2, 3])
        for field, value in (("metric_version", "other"), ("cohort_id", "other"), ("unit", "other")):
            changed = {**data, "observations": [{**data["observations"][0], field: value}]}
            with self.subTest(field=field), self.assertRaises(ValueError):
                forecast(changed)
        for policy in ({"bootstrap_draws": -1}, {"window_years": 0}, {"band_level": 1},
                       {"grid_points": True}, {"unknown": 3}):
            with self.subTest(policy=policy), self.assertRaises(ValueError):
                forecast(data, **policy)
        with self.assertRaises(ValueError):
            forecast_series(data, as_of="2010-01-01")
        with self.assertRaises(ValueError):
            forecast_series(data, as_of="20260101")
        with self.assertRaises(ValueError):
            forecast({**data, "scenario_threshold": float("nan")})


if __name__ == "__main__":
    unittest.main()
