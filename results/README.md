# Local measurements and research campaigns

These are complete, unreviewed local evaluation records. All claimed solutions can be independently reverified; runtime provenance requires a separate rerun.

## Executed research campaigns

Read [RESEARCH_RESULTS.md](../RESEARCH_RESULTS.md) for the measured outcomes,
complete command recipes, source identities, operation counts, and limitations.

| Archive | Contents and observed decisions |
|---|---|
| [research-interval/](research-interval/) | Real secp256k1 intervals at 16/20/24 unknown bits. Jacobian BSGS passed fresh confirmation with both solvers solving 30/30; geometric mean wall-time ratio 1.4457×. Decisions: keep, duplicate without reevaluation, discard empty negative control. [Report](research-interval/REPORT.md) |
| [research-sha256d/](research-sha256d/) | Collision positive control with four inner rounds, 64 outer rounds, and all 256 final bits. Construction solved 10/10 fresh cases with two evaluations each; birthday solved 0/10 at 10,000 evaluations. Decision: keep. [Report](research-sha256d/REPORT.md) |

The interval loop used a static command adapter supplying an agent-authored
candidate, not an LLM generating successive discoveries. The SHA report's
137.993× comparison is a PAR2 failure-penalty ratio, not a measured wall-time
speedup. Both archives preserve initialization, all trial outcomes, frozen
source, immutable configuration, public suites, witnesses, operation counters,
pair orders, and journal history. Controller timers exclude unmetered coding
and research effort. Measurements are labeled **local-adaptive-unreviewed**.

Reverify the new confirmation witnesses without executing candidate code:

```bash
python -m btcbench replay \
  results/research-interval/trials/0001/confirmation/incumbent.json \
  results/research-interval/trials/0001/confirmation/candidate.json \
  results/research-sha256d/trials/0001/confirmation/incumbent.json \
  results/research-sha256d/trials/0001/confirmation/candidate.json
```

## Initial baseline measurements

| File | Contents |
|---|---|
| `starter-suite.json` | Five fresh cases in each starter parameter cell |
| `baselines.json` | Applicable reference algorithms on the starter suite, including all failures |
| `structural-suite.json` | Five fresh collision cases: 256 output bits, four inner rounds, 64 outer rounds |
| `structural-baseline.json` | Birthday search on those structural-control cases |
| `structural-control.json` | Ignored-message-word construction on the same cases and limits |

The starter run uses 1,000,000 requested work units and a five-second wall limit per solver/case. The structural comparison uses 10,000 requested units and the same five-second limit. All use a 1,024 MiB Linux address-space limit; this is a cap, not a measurement of peak resident memory. Each solver starts a new process, and startup counts toward wall time.

The exact SHA-256 source fingerprint, Python/CPU/OS metadata, limits, public instances, answers, counters, trial plan and status of every run are stored in the reports. Refer to the JSON and generated leaderboard for the observed counts and timings.

Reverify saved witnesses without executing solvers:

```bash
python -m btcbench replay results/baselines.json results/structural-baseline.json results/structural-control.json
```

Repeat the same experiment recipe with **fresh** cases:

```bash
python scripts/run_initial.py --output-dir local-results/replication --leaderboard local-results/replication.md
python scripts/plot_scaling.py local-results/replication/baselines.json --output local-results/replication.svg
```

Replay reference algorithms on the exact committed starter inputs:

```bash
python -m btcbench run --suite results/starter-suite.json --budget 1000000 --timeout 5 --output local-results/replay-baselines.json
```

The tiny structural case is intentional: two messages differing only in an unconsumed word have exactly equal inner digests, so the full outer hash preserves equality. This is a demonstrative reduced-round positive control. It is not a discovery about full-round SHA-256.

Five repetitions provide a useful working baseline, not a high-confidence estimate of a new asymptotic law. The adjacent difficulty levels help expose scaling and overhead; no production-size extrapolation is made.
