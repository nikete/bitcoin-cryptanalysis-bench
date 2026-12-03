# Detailed conditional estimates

Scenario anchor: **2026-12-03**. [Overview](../../OBSERVATORY.md) · [Assumptions and bootstrap method](../FORECAST_METHOD.md).

Crossing intervals are conditional 90% bootstrap sensitivity intervals, not calibrated security-event probabilities. Infinite upper endpoints retain noncrossing resamples. No interval is reported when the dated increments cannot identify it. Every scenario is still shown, including zero-pace and lower-order fallbacks.

## secp256k1: published reviewed bounds

Upstream analytical claims, including AI-qualified submissions; no full-size DLP execution. The budget is an explicit research milestone, not a practical attack-resource estimate.

**Milestone:** Full-size ECDLP at 2^80 target-group operations.
**Forecast anchor:** 2026-12-03; durations and bootstrap ranges below are measured from this date.
**Metric:** log2(target-group-operation-equivalents); current **122.913322**; normalization baseline **128**.
**History:** 21 selected observations, 9 publication days, 9 frontier dates, 9 frontier dates in the fit window.
**Cohort:** `curvesmash:cda0301c369ef57a81531c89`. **Evidence:** published.

| Scenario | Effective order | Milestone crossing | 90% bootstrap range from anchor | Noncrossing draws |
|---|---:|---|---|---:|
| Current rate | 1 | 2031-08-25 · 4.72 years | 3.43 years — 7.01 years | 0/1000 |
| Constant acceleration | 2 | 2027-06-16 · 6.4 months | 4.7 months — ∞ | 290/1000 |
| Constant jerk | 3 | No finite crossing | 3.5 months — ∞ | 907/1000 |

Derivatives are in oriented metric units per year, year² and year³. Positive means progress. Each model estimates its own derivatives; these are different continuation assumptions.

| Scenario | Rate | Acceleration | Jerk | Rolling predictions | Model MAE | Linear MAE | Persistence MAE | Reliability |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Current rate | 9.08357 | 0 | 0 | 7 | 0.0346466 | 0.0346466 | 0.0454702 | conditionally_supported |
| Constant acceleration | 13.9095 | 250.616 | 0 | 6 | 0.0407073 | 0.0403937 | 0.0530109 | low |
| Constant jerk | 9.54612 | -362.212 | -32057.7 | 5 | 0.0687776 | 0.039565 | 0.0546483 | low |

### Window sensitivity

| History window | Rate | Acceleration | Jerk |
|---|---|---|---|
| 30 days | 2031-08-25 · 4.72 years | 2027-06-16 · 6.4 months | No finite crossing |
| 90 days | 2031-08-25 · 4.72 years | 2027-06-16 · 6.4 months | No finite crossing |
| 180 days | 2031-08-25 · 4.72 years | 2027-06-16 · 6.4 months | No finite crossing |
| All history | 2031-08-25 · 4.72 years | 2027-06-16 · 6.4 months | No finite crossing |

### Interpretation limits

- 289 older/incompatible-cohort observations are retained as context, excluded from the fit.
- Extrapolations of a selected metric and threshold; not probabilities or dates of a Bitcoin break
- A single as-of plateau boundary represents the published frontier; it is not an independent record
- **Constant acceleration:** Higher-order model did not beat the linear model on the available rolling origins.
- **Constant jerk:** Higher-order model did not beat the linear model on the available rolling origins; Rolling-origin error exceeds persistence; the scenario has no demonstrated predictive advantage over an unchanged frontier.

## secp256k1: human-accepted bounds

Only human-accepted claims under the selected current evaluator; older policies remain context, not pooled training data.

**Milestone:** Full-size ECDLP at 2^80 target-group operations.
**Forecast anchor:** 2026-12-03; durations and bootstrap ranges below are measured from this date.
**Metric:** log2(target-group-operation-equivalents); current **128**; normalization baseline **128**.
**History:** 0 selected observations, 0 publication days, 1 frontier dates (includes the assumed baseline; no empirical record), 1 frontier dates in the fit window.
**Cohort:** `curvesmash:cda0301c369ef57a81531c89`. **Evidence:** human.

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
**Forecast anchor:** 2026-12-03; durations and bootstrap ranges below are measured from this date.
**Metric:** log2(logical-qubits*Toffoli-gates); current **29.7219513**; normalization baseline **33.3248081**.
**History:** 4097 selected observations, 160 publication days, 109 frontier dates, 52 frontier dates in the fit window.
**Cohort:** `ecdsafail:36b91acc044926a252ed8a56`. **Evidence:** executed.

| Scenario | Effective order | Milestone crossing | 90% bootstrap range from anchor | Noncrossing draws |
|---|---:|---|---|---:|
| Current rate | 1 | 2028-05-12 · 1.44 years | 7.4 months — 6.64 years | 0/1000 |
| Constant acceleration | 2 | No finite crossing | 3.1 months — ∞ | 581/1000 |
| Constant jerk | 3 | No finite crossing | 2.4 months — ∞ | 834/1000 |

Derivatives are in oriented metric units per year, year² and year³. Positive means progress. Each model estimates its own derivatives; these are different continuation assumptions.

| Scenario | Rate | Acceleration | Jerk | Rolling predictions | Model MAE | Linear MAE | Persistence MAE | Reliability |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Current rate | 2.18597 | 0 | 0 | 107 | 0.0795219 | 0.0795219 | 0.0303432 | low |
| Constant acceleration | 1.03296 | -8.59262 | 0 | 106 | 0.0387987 | 0.0778052 | 0.0250408 | low |
| Constant jerk | -4.2811 | -102.66 | -702.841 | 105 | 0.172957 | 0.0719566 | 0.0142931 | low |

### Window sensitivity

| History window | Rate | Acceleration | Jerk |
|---|---|---|---|
| 30 days | 2034-10-17 · 7.87 years | No finite crossing | 2027-01-30 · 1.9 months |
| 90 days | 2028-05-12 · 1.44 years | No finite crossing | No finite crossing |
| 180 days | 2028-03-21 · 1.30 years | 2027-11-16 · 11.4 months | No finite crossing |
| All history | 2027-12-01 · 11.9 months | No finite crossing | 2027-02-19 · 2.6 months |

### Interpretation limits

- Legacy API exposes no evaluator version: historical circuit scores may cross contract changes.
- Pooling the legacy circuit history assumes evaluator comparability; the upstream API cannot verify that assumption.
- Extrapolations of a selected metric and threshold; not probabilities or dates of a Bitcoin break
- A single as-of plateau boundary represents the published frontier; it is not an independent record
- **Current rate:** Rolling-origin error exceeds persistence; the scenario has no demonstrated predictive advantage over an unchanged frontier.
- **Constant acceleration:** Rolling-origin error exceeds persistence; the scenario has no demonstrated predictive advantage over an unchanged frontier.
- **Constant jerk:** Higher-order model did not beat the linear model on the available rolling origins; Rolling-origin error exceeds persistence; the scenario has no demonstrated predictive advantage over an unchanged frontier; Fitted initial pace is negative; the plotted record envelope plateaus until a new maximum.

## Full SHA256d preimage: coverage-limited zero-pace scenario

No qualifying full-SHA256d preimage series is supplied by the selected feeds. The generic 2^256 scale and zero observed pace are explicit fallback assumptions, not an exhaustive literature conclusion.

**Milestone:** 256-bit SHA256d preimage at 2^80 classical evaluations.
**Forecast anchor:** 2026-12-03; durations and bootstrap ranges below are measured from this date.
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
