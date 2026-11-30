# Conditional forecasts of published cryptanalysis progress

The observatory always reports three explicit extrapolation scenarios for each
comparable scalar frontier: constant rate, constant acceleration and constant jerk.
It also reports zero-progress scenarios, distant crossings measured in years, and
cases where the assumed trajectory never reaches the chosen threshold. These are
conditional forecasts of a specified metric. They are not probabilities of a
Bitcoin break, nor evidence that a component improvement transfers to a full attack.

## Live observatory policy and engine defaults

The published observatory uses [the explicit repository configuration](../observatory/config.json),
not the reusable engine's unmodified defaults. For the 2026-11-30 snapshot, the
live fit uses **90 days of record history**, with **30-day, 90-day, 180-day and
all-history sensitivity**. The principal chart extends **10,000 years** into the
future; long calendar dates are displayed as numerical years when necessary.

| Setting | Published observatory policy | Engine default without an override |
|---|---|---|
| Main fitting window | 90 days | 20 years |
| Alternate fitting windows | 30, 90, 180 days; all history | 5, 10, 20 years; all history |
| Numerical curve / grid | 10,000 years / 181 points | 10 years / 81 points |
| Crossing reporting horizon | 10,000 years, with finite later roots retained | Same |
| Bootstrap draws / band level | 1,000 / 90% | Same |
| Block length / minimum intervals | 3 / 6 publication intervals | Same |
| Reproducibility seed | 20261130 | 0 |
| As-of plateau boundary | Enabled, once per fit | Same |

Days are converted using 365.2425 days per year. Every saved forecast records its
full effective policy; that saved policy is authoritative for reproducing an
earlier snapshot if the configuration later changes. A 90-day setting cannot
supply 90 days of evidence when the compatible cohort is only eleven days old.

## Series contract and normalization

`observatory.forecast.forecast_series(series, as_of="YYYY-MM-DD", policy={...})`
uses only the Python standard library. Its input specifies `series_id`,
`cohort_id`, `metric_version`, `unit`, `direction` (`higher` or `lower`),
`baseline_value`, `scenario_threshold`, and `observations` with publication `date`,
numeric `value` and `source_id`. A known `baseline_date` may supply an additional
dated reference point. `threshold_label` and `threshold_kind` explain whether the
threshold is a particular attack budget, component target or other proxy.

Each series must keep the primitive, task, success assumption, cost model, evidence
inclusion policy and metric definition comparable. The engine rejects conflicting cohort,
version, direction or unit tags in observations. Upstream interpretation remains
the curator's responsibility: the scalar fit cannot detect an omitted preprocessing
cost or establish that a reviewed claim is an executed attack.

Let `s=1` for higher-is-better and `s=-1` for lower-is-better. Reported gap closure is

`progress = s(current - baseline) / s(threshold - baseline)`.

The denominator must be positive. Values are not clipped to `[0,1]`: an observation
can be worse than the declared baseline or beyond the scenario threshold. For
example, a fixed-success work exponent can be compared with an explicitly chosen
work-budget exponent in the same units. A fraction of hash rounds is specification
coverage, not a fraction of Bitcoin security defeated. Quantum component costs do
not acquire a full-attack threshold without a separate resource model.

If the threshold is absent, curves still appear, but crossing and normalized gap
closure are explicitly unsupported. No threshold is silently invented.

## Observations and the three scenarios

Multiple submissions on one publication day are clustered into that day's best
record. Only strict record improvements enter the fitted history. Daily scrapes,
duplicate submissions and unchanged frontier observations do not create extra
sample size. Original observations and selected frontier points remain in output.

Dates are the UTC days on which the selected evidence became available: the
upstream score-publication timestamp for published scores, and the human-review
timestamp for human acceptance. They are not download dates or assumed discovery
dates. Human acceptance is not backdated to an earlier AI publication. Histories
are reconstructed from the source's currently retained statuses, so they are
retrospective evidence histories, not a replay of what was believed at each date.
This selection remains a limitation even when every timestamp is accurate.

Within the selected fitting window, one preceding record can establish the first
interval; if no record lies inside the window, only the last prior record remains.
There is an all-history option. When the latest record predates `as_of`, one
explicit plateau endpoint represents the current published frontier. That endpoint
does not increase the number of dates available to identify higher derivatives.
Absence of a published advance is not proof that no private advance exists.

The engine fits a local polynomial on actual elapsed calendar time, using scaled,
reorthogonalized QR. Future curves are anchored at the current observed record:

`gain(t) = v t + (a/2) t² + (j/6) t³`, with `t` in years of 365.2425 days.

The rate scenario fits degree one and sets `a=j=0`; acceleration fits degree two
and sets `j=0`; jerk fits degree three. Their estimated initial rates can differ
because they are different fitted models. Each reports its coefficients and fitted
historical points. The plotted frontier is the running-best envelope, so a
polynomial that turns down leaves a plateau rather than erasing an earlier record.
A higher-order trajectory can turn upward later; that is an explicit assumption
of that scenario.

A quadratic needs three distinct record dates and a cubic four. With fewer dates,
the effective degree falls and unidentified coefficients are zero. A lone point
without an earlier dated reference has assumed rate zero. A dated baseline plus
one later result can identify a secant. No observations defaults the current value
to the declared baseline, marked as an assumption. Every case still receives all
three scenarios with its fallback reason.

## Validation and extrapolation limits

Rolling-origin checks fit only earlier records and predict the next published
record at its actual date. The output shows mean absolute error against both a
linear fit and persistence, plus the number of held-out predictions. A minimum of
three predictions is required even for the limited support label. Identifiable
higher-order scenarios remain visible when validation is absent or worse than
linear, with low-reliability warnings. This tests metric extrapolation conditional
on publication dates; it does not estimate a discovery-arrival process.

`reliability: conditionally_supported` requires no fallback or validation warning:
enough rolling predictions, an error no higher than persistence, and, for an
identified higher-order model, a lower error than its linear comparator on the
same origins. Negative fitted initial pace is also flagged. This label is a small
set of diagnostic checks, not demonstrated long-horizon accuracy or a calibrated
confidence level. Every model remains visible when labeled `low`; the warnings do
not alter its coefficients, crossing estimate or curve. Inspect the prediction
counts and comparator errors, since different orders can have different eligible
rolling origins.

The methodology follows the temporal ordering of [rolling-origin forecast
evaluation](https://otexts.com/fpp3/tscv.html). In-sample polynomial agreement is
not a substitute for held-out performance.

The live curve covers 10,000 years, with a denser numerical grid near the present.
The scenario reporting horizon is also 10,000 years. Positive polynomial roots are sought beyond
that horizon, so a finite 40,000-year estimate remains finite and is marked
`beyond_horizon`, not “never.” Predictions use numerical `years_ahead` and
`years_to_threshold`. ISO dates become null outside the calendar's representable
range; the numerical duration and approximate calendar year remain available.
True noncrossing paths are marked `no_crossing`. Zero or declining linear pace
therefore supplies an explicit no-finite-crossing result, not an arbitrary date.

Long-horizon polynomial continuation is especially fragile. Forecast metric values
past a threshold can also leave the physical range of the original task. Inspect
the threshold crossing and explicit assumptions rather than interpreting such
values as realizable cryptographic configurations. The live output also repeats
the calculation over 30-day, 90-day, 180-day and all-history windows. This window
sensitivity is distinct from residual resampling uncertainty. Engine callers can
choose other windows, as shown in the defaults table above.

## Conditional bootstrap sensitivity bands

The default uses 1,000 deterministic-seeded draws. It is a moving-block bootstrap
of centered **increment-rate residuals** between distinct record publication dates:

1. Subtract the fitted polynomial's expected increment from each observed
   increment, then divide by that interval's elapsed years.
2. Center these residual rates. Resample contiguous overlapping blocks of three
   publication intervals, retaining short-range ordering within each block.
3. Keep the actual publication dates. Multiply each resampled rate residual by the
   destination interval's elapsed years, add it to the fitted expected increment,
   and floor negative increments at zero to preserve a record frontier.
4. Refit the synthetic history, including the same single as-of plateau boundary.
   Anchor its future trajectory to the real current value. Record its full curve
   and earliest crossing, including noncrossing outcomes.

Block resampling is motivated by dependent-data bootstrap methods, including
[Künsch (1989)](https://doi.org/10.1214/aos/1176347265). This implementation's
irregular publication intervals, trend fitting and shape constraint are additional
model choices. It makes no claim that that paper establishes coverage here.

Curve bands are **pointwise**, not simultaneous 90% coverage of an entire path.
They are empirical percentile ranges **conditional on the selected data,
publication times, window, polynomial order and locally stationary residual-rate
assumption**. They do not sample undisclosed work, future discontinuous discoveries,
source errors, transfer assumptions, or changing research incentives. The floor on
synthetic increments can affect the distribution. All outputs therefore say
`calibrated: false` and call the bands conditional bootstrap sensitivity.

At least six publication intervals, and enough intervals beyond the fitted order,
are required to run this resampling. Otherwise bands are null and explicitly
unavailable. Exact polynomials can produce zero-width residual bands; these are
marked degenerate and do not imply certainty. Sparse data never acquire artificial
confidence by replication onto a daily grid.

For crossing intervals, noncrossing draws remain positive infinity internally.
The nearest-rank quantile includes them: an unbounded endpoint is JSON `null` with
an accompanying `*_unbounded: true` flag. Finite crossings after the horizon retain
their numerical values and separate `*_censored_at_horizon` flags. Counts of
noncrossing, finite beyond-horizon and within-horizon draws are all retained.
These are resampling counts, not probabilities that Bitcoin will break by a date.

## Reading the plots and sensitivity comparisons

The main plot uses years relative to the snapshot date. Its signed symlog axis is
linear within ±0.1 year and logarithmically compressed farther away; negative
values locate historical publications. The history figure separately shows
actual publication dates on an ordinary date axis. Record dots and steps are
observations; colored historical traces are fitted values. Context from another
cohort is marked separately and excluded from fitting.

The three line colors represent **model assumptions**. Each shaded band is a
**within-model conditional bootstrap range**. The evidence-sensitivity figure
compares **published/AI-qualified versus human-accepted cohorts**; it is not a
window-sensitivity plot. Alternate-window crossings appear in the detailed
estimate tables. None of these comparisons is assigned a probability weight or
combined into a universal uncertainty interval.

The vertical axis closes each panel's own baseline-to-target gap. Thus 100% can
mean a chosen ECDLP operation budget, a fixed-budget round count, or a quantum
component resource target. Those predicates are not interchangeable. The current
research budgets are not physical attack-machine specifications. The full
SHA256d preimage panel has no matching selected feed and explicitly assumes zero
pace; its flat line is not a comprehensive negative result about the literature.

Central scenario lines stop at their first threshold crossing. Shading is clipped
at the target and plotting limits for readability; the saved numerical bands and
crossing intervals are not clipped. Actual observations outside `[0,100%]` remain
visible. When a source fails and its forecast keeps an earlier anchor, its plot
labels that stale anchor and places its current value, history and future curve
relative to that date. A failed refresh does not create an observed plateau up to
the new snapshot date.

## Output and reproduction

The committed outputs and CI use Python 3.12. Reproduce them with that runtime
and the pinned plotting dependencies. Other Python/numerical-library versions
may differ in floating-point rounding or rendering; the strict offline check
intentionally detects changed outputs so they can be rebuilt and reviewed.

The result contains the original observations, dated frontier, normalization,
policy, warnings, and a `scenarios` mapping keyed by `constant_rate`,
`constant_acceleration` and `constant_jerk`. Each scenario includes coefficients,
effective degree, fitted points, validation errors, `point_estimate_crossing`,
numeric-time `curve` points with bands, and bootstrap diagnostics. `window_sensitivity`
reports alternate-window crossings separately. The seed and full policy are saved;
the same series, policy and as-of date reproduce the same conditional bands.

Tests use known linear/quadratic/cubic trajectories, sparse histories, duplicate
publication days, plateaus, calendar overflow, negative pace, finite humps,
cohort conflicts and mixed finite/noncrossing bootstrap outcomes. No cryptographic
attack or live source query is performed by this module or its tests.
