# Bitcoin Cryptanalysis Observatory

**A complementary live aggregator of upstream research, with explicit conditional milestone clocks.**

Data checked: **2026-12-24T06:21:32.646084+00:00**. Scenario anchor: **2026-12-24** (UTC publication-day resolution). Snapshot status: **partial**.

Upstream improvements flow into the observation ledger, compatible frontiers, transfer queue and forecasts. The original projects retain credit and authority over their results. Local benchmark scores require separate execution and verification.

## Live conditional estimates

Each row names its own success predicate and budget. A finite crossing is what continued fitted progress would imply under that model. It is not a calibrated probability or prediction of a practical Bitcoin compromise. AI-qualified and human-accepted evidence are deliberately separate.

| Series / evidence | Current metric | Rate continuation | Acceleration continuation | Jerk continuation |
|---|---:|---|---|---|
| Full-size secp256k1 · exploratory claims · target: Full-size ECDLP at 2^80 target-group operations | 122.497 | 2039-05-26 · 12.42 years | 2039-05-26 · 12.42 years | 2039-05-26 · 12.42 years |
| Full-size secp256k1 · human accepted · target: Full-size ECDLP at 2^80 target-group operations | 128 | No finite crossing | No finite crossing | No finite crossing |
| 39-round SHA-256 · exploratory claims · target: 39-round collision at normalized time-memory cost 2^80 · stale source anchor: 2026-12-02 | 90.671 | 2026-12-16 · 13.0 days | No finite crossing | No finite crossing |
| 39-round SHA-256 · human accepted · target: 39-round collision at normalized time-memory cost 2^80 · stale source anchor: 2026-12-02 | 94.0866 | 2026-12-25 · 22.5 days | No finite crossing | No finite crossing |
| 64-round collision · cost ceiling 2^100 · target: 64-round SHA-256 collision with normalized cost at most 2^100 · stale source anchor: 2026-12-02 | 39 | No finite crossing | No finite crossing | No finite crossing |
| 64-round collision · human accepted · target: 64-round collision with normalized cost at most 2^100 · stale source anchor: 2026-12-02 | 39 | No finite crossing | No finite crossing | No finite crossing |
| Quantum point addition · component proxy · target: Point-addition qubits × Toffoli gates at most 100 million | 29.7041 | 2029-01-15 · 2.06 years | No finite crossing | 2028-06-25 · 1.50 years |
| Full SHA256d preimage · no matching feed · target: 256-bit SHA256d preimage at 2^80 classical evaluations | 256 | No finite crossing | No finite crossing | No finite crossing |

Metric definitions, exact thresholds, 90% conditional bootstrap intervals, source versions, record counts, coefficients and window sensitivity are in [the detailed estimates](docs/observatory/estimates.md).

![Progress and conditional projections](docs/observatory/progress.svg)

The horizontal axis is time relative to the scenario date, compressed outside ±0.1 year to show decades and millennia. Each panel's vertical scale closes its own explicitly stated metric gap. Shading is a conditional block-bootstrap band where identifiable; sparse histories have no invented error bars.

## Historical observations and current challenges

![Observed upstream histories](docs/observatory/history.svg)

| Upstream | Target currently aggregated | Evidence and transfer |
|---|---|---|
| [CurveSmash](https://www.yukon.org/curvesmash?track=secp256k1-ecdlp) | Full-size secp256k1 ECDLP | Reviewed analytical work bounds; the current AI cohort and older human acceptance stay separate |
| [HashSmash](https://www.yukon.org/hashsmash) | SHA-256 full-output collisions; admitted rounds 39–64 | Cost at fixed rounds, and maximum rounds under a fixed cost ceiling; valid full inner collisions lift only on the same input domain |
| [ECDSA.Fail](https://ecdsa.fail/) | Reversible secp256k1 point addition | Simulated logical-qubit/Toffoli component scores; full Shor and physical hardware remain outside the metric |

Our local 16/20/24-bit interval experiments and four-inner-round SHA256d control remain [execution tests](RESEARCH_RESULTS.md). Their difficulty labels do not measure progress toward unrestricted key recovery or a full-round preimage.

![Sensitivity to evidence selection](docs/observatory/sensitivity.svg)

This comparison separates exploratory and human-accepted evidence. History-window sensitivity appears in the detailed estimate tables.

## What updates automatically

The current archive contains **6,358 observations**. The transfer queue retains **1,987 attributed frontier improvements** across the recorded cohorts. AI claims remain visible; only appropriately qualified evidence receives mathematical transfers.

A scheduled GitHub workflow checks the public feeds every six hours and rebuilds these figures. Complete source snapshots supersede earlier statuses, including withdrawals; source failures preserve prior records and show staleness. This workflow never runs upstream solver code.

Machine-readable files: [current source manifest](observatory/data/current.json), [compressed observation ledger](observatory/data/observations.json.gz), [forecasts](observatory/data/forecasts.json), [compressed transfer queue](observatory/data/transfers.json.gz), and [revision history](observatory/data/revisions.jsonl.gz).

## Assumptions you can change

- Each clock has a specific mathematical success predicate, evidence tier, evaluator cohort and resource budget.
- 2^80 group operations and 2^100 normalized hash cost are research milestones; they do not specify feasible physical attack machines.
- Recent pace is fit to a 90-day record window, with 30-day, 180-day and all-history sensitivity.
- Rate, acceleration and jerk are separate fitted continuation scenarios; higher derivatives can be unstable and fall back to zero when unidentifiable.
- Bootstrap bands condition on the chosen series, model and resampling assumptions; they do not cover structural breakthroughs, retractions, publication selection, changing research effort or model misspecification.
- Curves from different evaluator/cost versions and different evidence levels are not pooled.
- A generic round-64 collision at birthday cost is excluded from round-progress clocks unless it meets the declared fixed cost ceiling.
- Hash collisions, preimages, signatures and quantum circuit components are different predicates and cannot share a universal percent-broken scale.
- Every history is reconstructed from currently valid upstream records; it is not a replay of contemporaneous community beliefs.

The settings are in [observatory/config.json](observatory/config.json). Methods and limitations are documented in [FORECAST_METHOD.md](docs/FORECAST_METHOD.md), [TRANSFER_POLICY.md](docs/TRANSFER_POLICY.md), and [OBSERVATORY_SOURCES.md](docs/OBSERVATORY_SOURCES.md).

## Reproduce or refresh

```bash
python3 -m pip install -r requirements-observatory.txt
python3 -m observatory refresh
# Rebuild from the committed snapshot, without network access:
python3 -m observatory build
# Recheck archive identities and reproduce the saved forecasts:
python3 -m observatory check
```
