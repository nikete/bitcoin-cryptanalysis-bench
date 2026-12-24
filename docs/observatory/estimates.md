# Detailed conditional estimates

Scenario anchor: **2026-12-24**. [Overview](../../OBSERVATORY.md) · [Assumptions and bootstrap method](../FORECAST_METHOD.md).

Crossing intervals are conditional 90% bootstrap sensitivity intervals, not calibrated security-event probabilities. Infinite upper endpoints retain noncrossing resamples. No interval is reported when the dated increments cannot identify it. Every scenario is still shown, including zero-pace and lower-order fallbacks.

## secp256k1: published reviewed bounds

Upstream analytical claims, including AI-qualified submissions; no full-size DLP execution. The budget is an explicit research milestone, not a practical attack-resource estimate.

**Milestone:** Full-size ECDLP at 2^80 target-group operations.
**Forecast anchor:** 2026-12-24; durations and bootstrap ranges below are measured from this date.
**Metric:** log2(target-group-operation-equivalents); current **122.497346**; normalization baseline **128**.
**History:** 13 selected observations, 3 publication days, 2 frontier dates, 2 frontier dates in the fit window.
**Cohort:** `curvesmash:9fa3e67ac9ace5cba5f54b08`. **Evidence:** published.

| Scenario | Effective order | Milestone crossing | 90% bootstrap range from anchor | Noncrossing draws |
|---|---:|---|---|---:|
| Current rate | 1 | 2039-05-26 · 12.42 years | Unidentified from this history (no bootstrap interval) | 0/0 |
| Constant acceleration | 1 | 2039-05-26 · 12.42 years | Unidentified from this history (no bootstrap interval) | 0/0 |
| Constant jerk | 1 | 2039-05-26 · 12.42 years | Unidentified from this history (no bootstrap interval) | 0/0 |

Derivatives are in oriented metric units per year, year² and year³. Positive means progress. Each model estimates its own derivatives; these are different continuation assumptions.

| Scenario | Rate | Acceleration | Jerk | Rolling predictions | Model MAE | Linear MAE | Persistence MAE | Reliability |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Current rate | 3.42253 | 0 | 0 | 0 | Unavailable | Unavailable | Unavailable | low |
| Constant acceleration | 3.42253 | 0 | 0 | 0 | Unavailable | Unavailable | Unavailable | low |
| Constant jerk | 3.42253 | 0 | 0 | 0 | Unavailable | Unavailable | Unavailable | low |

### Window sensitivity

| History window | Rate | Acceleration | Jerk |
|---|---|---|---|
| 30 days | 2039-05-26 · 12.42 years | 2039-05-26 · 12.42 years | 2039-05-26 · 12.42 years |
| 90 days | 2039-05-26 · 12.42 years | 2039-05-26 · 12.42 years | 2039-05-26 · 12.42 years |
| 180 days | 2039-05-26 · 12.42 years | 2039-05-26 · 12.42 years | 2039-05-26 · 12.42 years |
| All history | 2039-05-26 · 12.42 years | 2039-05-26 · 12.42 years | 2039-05-26 · 12.42 years |

### Interpretation limits

- 398 older/incompatible-cohort observations are retained as context, excluded from the fit.
- Extrapolations of a selected metric and threshold; not probabilities or dates of a Bitcoin break
- Sparse record dates: unidentifiable acceleration/jerk coefficients are set to zero
- A single as-of plateau boundary represents the published frontier; it is not an independent record
- **Current rate:** Insufficient rolling-origin validation; this scenario lacks held-out support.
- **Constant acceleration:** Only degree 1 is identifiable; higher derivatives are explicitly zero; Insufficient rolling-origin validation; this scenario lacks held-out support.
- **Constant jerk:** Only degree 1 is identifiable; higher derivatives are explicitly zero; Insufficient rolling-origin validation; this scenario lacks held-out support.

## secp256k1: human-accepted bounds

Only human-accepted claims under the selected current evaluator; older policies remain context, not pooled training data.

**Milestone:** Full-size ECDLP at 2^80 target-group operations.
**Forecast anchor:** 2026-12-24; durations and bootstrap ranges below are measured from this date.
**Metric:** log2(target-group-operation-equivalents); current **128**; normalization baseline **128**.
**History:** 0 selected observations, 0 publication days, 1 frontier dates (includes the assumed baseline; no empirical record), 1 frontier dates in the fit window.
**Cohort:** `curvesmash:9fa3e67ac9ace5cba5f54b08`. **Evidence:** human.

| Scenario | Effective order | Milestone crossing | 90% bootstrap range from anchor | Noncrossing draws |
|---|---:|---|---|---:|
| Current rate | 0 | No finite crossing | Unidentified from this history (no bootstrap interval) | 0/0 |
| Constant acceleration | 0 | No finite crossing | Unidentified from this history (no bootstrap interval) | 0/0 |
| Constant jerk | 0 | No finite crossing | Unidentified from this history (no bootstrap interval) | 0/0 |

Derivatives are in oriented metric units per year, year² and year³. Positive means progress. Each model estimates its own derivatives; these are different continuation assumptions.

| Scenario | Rate | Acceleration | Jerk | Rolling predictions | Model MAE | Linear MAE | Persistence MAE | Reliability |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Current rate | 0 | 0 | 0 | 0 | Unavailable | Unavailable | Unavailable | low |
| Constant acceleration | 0 | 0 | 0 | 0 | Unavailable | Unavailable | Unavailable | low |
| Constant jerk | 0 | 0 | 0 | 0 | Unavailable | Unavailable | Unavailable | low |

### Window sensitivity

| History window | Rate | Acceleration | Jerk |
|---|---|---|---|
| 30 days | No finite crossing | No finite crossing | No finite crossing |
| 90 days | No finite crossing | No finite crossing | No finite crossing |
| 180 days | No finite crossing | No finite crossing | No finite crossing |
| All history | No finite crossing | No finite crossing | No finite crossing |

### Interpretation limits

- No qualifying observations in this current evidence cohort: the stated baseline and zero pace are explicit fallbacks.
- 1 older/incompatible-cohort observations are retained as context, excluded from the fit.
- Extrapolations of a selected metric and threshold; not probabilities or dates of a Bitcoin break
- No dated observations: current value defaults to the stated baseline and progress rate to zero
- Sparse record dates: unidentifiable acceleration/jerk coefficients are set to zero
- **Current rate:** Only degree 0 is identifiable; higher derivatives are explicitly zero; Insufficient rolling-origin validation; this scenario lacks held-out support.
- **Constant acceleration:** Only degree 0 is identifiable; higher derivatives are explicitly zero; Insufficient rolling-origin validation; this scenario lacks held-out support.
- **Constant jerk:** Only degree 0 is identifiable; higher derivatives are explicitly zero; Insufficient rolling-origin validation; this scenario lacks held-out support.

## SHA-256 at 39 rounds: published cost bounds

A reduced-round collision cost milestone. This is neither full-round SHA-256 nor a preimage/PoW attack. Normalized cost includes the upstream memory penalty.

**Milestone:** 39-round collision at normalized time-memory cost 2^80.
**Forecast anchor:** 2026-12-02; durations and bootstrap ranges below are measured from this date.
**Metric:** log2(target-compressions*max(1,memory-bytes/2^20)); current **90.671022**; normalization baseline **128**.
**History:** 95 selected observations, 35 publication days, 35 frontier dates, 35 frontier dates in the fit window.
**Cohort:** `hashsmash:6cc1b48124e4bb20ed6fa2dc`. **Evidence:** published.

| Scenario | Effective order | Milestone crossing | 90% bootstrap range from anchor | Noncrossing draws |
|---|---:|---|---|---:|
| Current rate | 1 | 2026-12-16 · 13.0 days | 8.8 days — 25.0 days | 0/1000 |
| Constant acceleration | 2 | No finite crossing | 8.4 days — ∞ | 587/1000 |
| Constant jerk | 3 | No finite crossing | 11.8 days — ∞ | 897/1000 |

Derivatives are in oriented metric units per year, year² and year³. Positive means progress. Each model estimates its own derivatives; these are different continuation assumptions.

| Scenario | Rate | Acceleration | Jerk | Rolling predictions | Model MAE | Linear MAE | Persistence MAE | Reliability |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Current rate | 298.885 | 0 | 0 | 33 | 1.54194 | 1.54194 | 0.902696 | low |
| Constant acceleration | 172.391 | -1936.94 | 0 | 32 | 1.43175 | 1.41141 | 0.864843 | low |
| Constant jerk | -394.741 | -24560.1 | -354490 | 31 | 2.13194 | 1.39875 | 0.890483 | low |

### Window sensitivity

| History window | Rate | Acceleration | Jerk |
|---|---|---|---|
| 30 days | 2026-12-19 · 16.0 days | No finite crossing | 2026-12-11 · 8.1 days |
| 90 days | 2026-12-16 · 13.0 days | No finite crossing | No finite crossing |
| 180 days | 2026-12-16 · 13.0 days | No finite crossing | No finite crossing |
| All history | 2026-12-16 · 13.0 days | No finite crossing | No finite crossing |

### Interpretation limits

- 6 older/incompatible-cohort observations are retained as context, excluded from the fit.
- The latest source snapshot is incomplete or failed; retained data may be stale.
- Extrapolations of a selected metric and threshold; not probabilities or dates of a Bitcoin break
- A single as-of plateau boundary represents the published frontier; it is not an independent record
- **Current rate:** Rolling-origin error exceeds persistence; the scenario has no demonstrated predictive advantage over an unchanged frontier.
- **Constant acceleration:** Higher-order model did not beat the linear model on the available rolling origins; Rolling-origin error exceeds persistence; the scenario has no demonstrated predictive advantage over an unchanged frontier.
- **Constant jerk:** Higher-order model did not beat the linear model on the available rolling origins; Rolling-origin error exceeds persistence; the scenario has no demonstrated predictive advantage over an unchanged frontier; Fitted initial pace is negative; the plotted record envelope plateaus until a new maximum.

## SHA-256 at 39 rounds: human-accepted bounds

Only human-accepted 39-round collision bounds, under one evaluator and target profile.

**Milestone:** 39-round collision at normalized time-memory cost 2^80.
**Forecast anchor:** 2026-12-02; durations and bootstrap ranges below are measured from this date.
**Metric:** log2(target-compressions*max(1,memory-bytes/2^20)); current **94.0866**; normalization baseline **128**.
**History:** 3 selected observations, 3 publication days, 3 frontier dates, 3 frontier dates in the fit window.
**Cohort:** `hashsmash:6cc1b48124e4bb20ed6fa2dc`. **Evidence:** human.

| Scenario | Effective order | Milestone crossing | 90% bootstrap range from anchor | Noncrossing draws |
|---|---:|---|---|---:|
| Current rate | 1 | 2026-12-25 · 22.5 days | Unidentified from this history (no bootstrap interval) | 0/0 |
| Constant acceleration | 2 | No finite crossing | Unidentified from this history (no bootstrap interval) | 0/0 |
| Constant jerk | 2 | No finite crossing | Unidentified from this history (no bootstrap interval) | 0/0 |

Derivatives are in oriented metric units per year, year² and year³. Positive means progress. Each model estimates its own derivatives; these are different continuation assumptions.

| Scenario | Rate | Acceleration | Jerk | Rolling predictions | Model MAE | Linear MAE | Persistence MAE | Reliability |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Current rate | 228.637 | 0 | 0 | 1 | 19.6694 | 19.6694 | 23.7494 | low |
| Constant acceleration | -110.407 | -5439.8 | 0 | 0 | Unavailable | Unavailable | Unavailable | low |
| Constant jerk | -110.407 | -5439.8 | 0 | 0 | Unavailable | Unavailable | Unavailable | low |

### Window sensitivity

| History window | Rate | Acceleration | Jerk |
|---|---|---|---|
| 30 days | 2026-12-26 · 23.2 days | 2026-12-26 · 23.2 days | 2026-12-26 · 23.2 days |
| 90 days | 2026-12-25 · 22.5 days | No finite crossing | No finite crossing |
| 180 days | 2026-12-25 · 22.5 days | No finite crossing | No finite crossing |
| All history | 2026-12-25 · 22.5 days | No finite crossing | No finite crossing |

### Interpretation limits

- 1 older/incompatible-cohort observations are retained as context, excluded from the fit.
- The latest source snapshot is incomplete or failed; retained data may be stale.
- Extrapolations of a selected metric and threshold; not probabilities or dates of a Bitcoin break
- Sparse record dates: unidentifiable acceleration/jerk coefficients are set to zero
- A single as-of plateau boundary represents the published frontier; it is not an independent record
- **Current rate:** Insufficient rolling-origin validation; this scenario lacks held-out support.
- **Constant acceleration:** Insufficient rolling-origin validation; this scenario lacks held-out support; Fitted initial pace is negative; the plotted record envelope plateaus until a new maximum.
- **Constant jerk:** Only degree 2 is identifiable; higher derivatives are explicitly zero; Insufficient rolling-origin validation; this scenario lacks held-out support; Fitted initial pace is negative; the plotted record envelope plateaus until a new maximum.

## SHA-256 collision: full rounds under a fixed cost ceiling

Maximum round count among admitted claims under a fixed time-memory budget. The 2^100 budget is a research ceiling, not a practical machine. A full inner collision lifts to SHA256d only in the same admissible message domain; collision progress is not preimage or PoW progress.

**Milestone:** 64-round SHA-256 collision with normalized cost at most 2^100.
**Forecast anchor:** 2026-12-02; durations and bootstrap ranges below are measured from this date.
**Metric:** rounds; current **39**; normalization baseline **0**.
**History:** 56 selected observations, 19 publication days, 1 frontier dates, 1 frontier dates in the fit window.
**Cohort:** `hashsmash:cd3100b3cf87e606642ecce7`. **Evidence:** published.

| Scenario | Effective order | Milestone crossing | 90% bootstrap range from anchor | Noncrossing draws |
|---|---:|---|---|---:|
| Current rate | 0 | No finite crossing | Unidentified from this history (no bootstrap interval) | 0/0 |
| Constant acceleration | 0 | No finite crossing | Unidentified from this history (no bootstrap interval) | 0/0 |
| Constant jerk | 0 | No finite crossing | Unidentified from this history (no bootstrap interval) | 0/0 |

Derivatives are in oriented metric units per year, year² and year³. Positive means progress. Each model estimates its own derivatives; these are different continuation assumptions.

| Scenario | Rate | Acceleration | Jerk | Rolling predictions | Model MAE | Linear MAE | Persistence MAE | Reliability |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Current rate | 0 | 0 | 0 | 0 | Unavailable | Unavailable | Unavailable | low |
| Constant acceleration | 0 | 0 | 0 | 0 | Unavailable | Unavailable | Unavailable | low |
| Constant jerk | 0 | 0 | 0 | 0 | Unavailable | Unavailable | Unavailable | low |

### Window sensitivity

| History window | Rate | Acceleration | Jerk |
|---|---|---|---|
| 30 days | No finite crossing | No finite crossing | No finite crossing |
| 90 days | No finite crossing | No finite crossing | No finite crossing |
| 180 days | No finite crossing | No finite crossing | No finite crossing |
| All history | No finite crossing | No finite crossing | No finite crossing |

### Interpretation limits

- The latest source snapshot is incomplete or failed; retained data may be stale.
- Extrapolations of a selected metric and threshold; not probabilities or dates of a Bitcoin break
- Sparse record dates: unidentifiable acceleration/jerk coefficients are set to zero
- A single as-of plateau boundary represents the published frontier; it is not an independent record
- **Current rate:** Only degree 0 is identifiable; higher derivatives are explicitly zero; Insufficient rolling-origin validation; this scenario lacks held-out support.
- **Constant acceleration:** Only degree 0 is identifiable; higher derivatives are explicitly zero; Insufficient rolling-origin validation; this scenario lacks held-out support.
- **Constant jerk:** Only degree 0 is identifiable; higher derivatives are explicitly zero; Insufficient rolling-origin validation; this scenario lacks held-out support.

## SHA-256 collision rounds: human accepted

Human-accepted full-output collision claims under the fixed cost ceiling; generic birthday claims above the budget cannot count as full-round progress.

**Milestone:** 64-round collision with normalized cost at most 2^100.
**Forecast anchor:** 2026-12-02; durations and bootstrap ranges below are measured from this date.
**Metric:** rounds; current **39**; normalization baseline **0**.
**History:** 1 selected observations, 1 publication days, 1 frontier dates, 1 frontier dates in the fit window.
**Cohort:** `hashsmash:cd3100b3cf87e606642ecce7`. **Evidence:** human.

| Scenario | Effective order | Milestone crossing | 90% bootstrap range from anchor | Noncrossing draws |
|---|---:|---|---|---:|
| Current rate | 0 | No finite crossing | Unidentified from this history (no bootstrap interval) | 0/0 |
| Constant acceleration | 0 | No finite crossing | Unidentified from this history (no bootstrap interval) | 0/0 |
| Constant jerk | 0 | No finite crossing | Unidentified from this history (no bootstrap interval) | 0/0 |

Derivatives are in oriented metric units per year, year² and year³. Positive means progress. Each model estimates its own derivatives; these are different continuation assumptions.

| Scenario | Rate | Acceleration | Jerk | Rolling predictions | Model MAE | Linear MAE | Persistence MAE | Reliability |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Current rate | 0 | 0 | 0 | 0 | Unavailable | Unavailable | Unavailable | low |
| Constant acceleration | 0 | 0 | 0 | 0 | Unavailable | Unavailable | Unavailable | low |
| Constant jerk | 0 | 0 | 0 | 0 | Unavailable | Unavailable | Unavailable | low |

### Window sensitivity

| History window | Rate | Acceleration | Jerk |
|---|---|---|---|
| 30 days | No finite crossing | No finite crossing | No finite crossing |
| 90 days | No finite crossing | No finite crossing | No finite crossing |
| 180 days | No finite crossing | No finite crossing | No finite crossing |
| All history | No finite crossing | No finite crossing | No finite crossing |

### Interpretation limits

- The latest source snapshot is incomplete or failed; retained data may be stale.
- Extrapolations of a selected metric and threshold; not probabilities or dates of a Bitcoin break
- Sparse record dates: unidentifiable acceleration/jerk coefficients are set to zero
- A single as-of plateau boundary represents the published frontier; it is not an independent record
- **Current rate:** Only degree 0 is identifiable; higher derivatives are explicitly zero; Insufficient rolling-origin validation; this scenario lacks held-out support.
- **Constant acceleration:** Only degree 0 is identifiable; higher derivatives are explicitly zero; Insufficient rolling-origin validation; this scenario lacks held-out support.
- **Constant jerk:** Only degree 0 is identifiable; higher derivatives are explicitly zero; Insufficient rolling-origin validation; this scenario lacks held-out support.

## Quantum point addition: logical resource proxy

An executed circuit-component score. It excludes full Shor, depth, error correction and physical hardware. Pooling this legacy history assumes evaluator comparability that the API cannot establish.

**Milestone:** Point-addition qubits × Toffoli gates at most 100 million.
**Forecast anchor:** 2026-12-24; durations and bootstrap ranges below are measured from this date.
**Metric:** log2(logical-qubits*Toffoli-gates); current **29.7041475**; normalization baseline **33.3248081**.
**History:** 4416 selected observations, 179 publication days, 118 frontier dates, 57 frontier dates in the fit window.
**Cohort:** `ecdsafail:36b91acc044926a252ed8a56`. **Evidence:** executed.

| Scenario | Effective order | Milestone crossing | 90% bootstrap range from anchor | Noncrossing draws |
|---|---:|---|---|---:|
| Current rate | 1 | 2029-01-15 · 2.06 years | 7.1 months — 9.09 years | 0/1000 |
| Constant acceleration | 2 | No finite crossing | 4.8 months — ∞ | 877/1000 |
| Constant jerk | 3 | 2028-06-25 · 1.50 years | 1.3 months — ∞ | 388/1000 |

Derivatives are in oriented metric units per year, year² and year³. Positive means progress. Each model estimates its own derivatives; these are different continuation assumptions.

| Scenario | Rate | Acceleration | Jerk | Rolling predictions | Model MAE | Linear MAE | Persistence MAE | Reliability |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Current rate | 1.51868 | 0 | 0 | 116 | 0.0744469 | 0.0744469 | 0.0281425 | low |
| Constant acceleration | -1.74179 | -23.5836 | 0 | 115 | 0.0368299 | 0.0728204 | 0.0232359 | low |
| Constant jerk | -1.37532 | -17.3651 | 43.8912 | 114 | 0.159459 | 0.0673898 | 0.0133209 | low |

### Window sensitivity

| History window | Rate | Acceleration | Jerk |
|---|---|---|---|
| 30 days | 2039-03-13 · 12.21 years | 2028-09-25 · 1.75 years | No finite crossing |
| 90 days | 2029-01-15 · 2.06 years | No finite crossing | 2028-06-25 · 1.50 years |
| 180 days | 2028-05-05 · 1.36 years | No finite crossing | No finite crossing |
| All history | 2028-01-22 · 1.08 years | No finite crossing | 2027-05-07 · 4.4 months |

### Interpretation limits

- Legacy API exposes no evaluator version: historical circuit scores may cross contract changes.
- Pooling the legacy circuit history assumes evaluator comparability; the upstream API cannot verify that assumption.
- Extrapolations of a selected metric and threshold; not probabilities or dates of a Bitcoin break
- A single as-of plateau boundary represents the published frontier; it is not an independent record
- **Current rate:** Rolling-origin error exceeds persistence; the scenario has no demonstrated predictive advantage over an unchanged frontier.
- **Constant acceleration:** Rolling-origin error exceeds persistence; the scenario has no demonstrated predictive advantage over an unchanged frontier; Fitted initial pace is negative; the plotted record envelope plateaus until a new maximum.
- **Constant jerk:** Higher-order model did not beat the linear model on the available rolling origins; Rolling-origin error exceeds persistence; the scenario has no demonstrated predictive advantage over an unchanged frontier; Fitted initial pace is negative; the plotted record envelope plateaus until a new maximum.

## Full SHA256d preimage: coverage-limited zero-pace scenario

No qualifying full-SHA256d preimage series is supplied by the selected feeds. The generic 2^256 scale and zero observed pace are explicit fallback assumptions, not an exhaustive literature conclusion.

**Milestone:** 256-bit SHA256d preimage at 2^80 classical evaluations.
**Forecast anchor:** 2026-12-24; durations and bootstrap ranges below are measured from this date.
**Metric:** log2(SHA256d-evaluations); current **256**; normalization baseline **256**.
**History:** 0 selected observations, 0 publication days, 1 frontier dates (includes the assumed baseline; no empirical record), 1 frontier dates in the fit window.
**Cohort:** `no-current-observed-cohort`. **Evidence:** coverage-gap.

| Scenario | Effective order | Milestone crossing | 90% bootstrap range from anchor | Noncrossing draws |
|---|---:|---|---|---:|
| Current rate | 0 | No finite crossing | Unidentified from this history (no bootstrap interval) | 0/0 |
| Constant acceleration | 0 | No finite crossing | Unidentified from this history (no bootstrap interval) | 0/0 |
| Constant jerk | 0 | No finite crossing | Unidentified from this history (no bootstrap interval) | 0/0 |

Derivatives are in oriented metric units per year, year² and year³. Positive means progress. Each model estimates its own derivatives; these are different continuation assumptions.

| Scenario | Rate | Acceleration | Jerk | Rolling predictions | Model MAE | Linear MAE | Persistence MAE | Reliability |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Current rate | 0 | 0 | 0 | 0 | Unavailable | Unavailable | Unavailable | low |
| Constant acceleration | 0 | 0 | 0 | 0 | Unavailable | Unavailable | Unavailable | low |
| Constant jerk | 0 | 0 | 0 | 0 | Unavailable | Unavailable | Unavailable | low |

### Window sensitivity

| History window | Rate | Acceleration | Jerk |
|---|---|---|---|
| 30 days | No finite crossing | No finite crossing | No finite crossing |
| 90 days | No finite crossing | No finite crossing | No finite crossing |
| 180 days | No finite crossing | No finite crossing | No finite crossing |
| All history | No finite crossing | No finite crossing | No finite crossing |

### Interpretation limits

- No qualifying observations in this current evidence cohort: the stated baseline and zero pace are explicit fallbacks.
- No qualifying full-SHA256d preimage series is supplied by the selected feeds. The generic 2^256 scale and zero observed pace are explicit fallback assumptions, not an exhaustive literature conclusion.
- Extrapolations of a selected metric and threshold; not probabilities or dates of a Bitcoin break
- No dated observations: current value defaults to the stated baseline and progress rate to zero
- Sparse record dates: unidentifiable acceleration/jerk coefficients are set to zero
- **Current rate:** Only degree 0 is identifiable; higher derivatives are explicitly zero; Insufficient rolling-origin validation; this scenario lacks held-out support.
- **Constant acceleration:** Only degree 0 is identifiable; higher derivatives are explicitly zero; Insufficient rolling-origin validation; this scenario lacks held-out support.
- **Constant jerk:** Only degree 0 is identifiable; higher derivatives are explicitly zero; Insufficient rolling-origin validation; this scenario lacks held-out support.
