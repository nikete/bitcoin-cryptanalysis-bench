# Local research campaign

**Local, adaptive, unreviewed measurements. No production security claim.**

Track: `sha256d-collision`; bits: [256]. Development: 5 cases/cell; fresh confirmation: 10 cases/cell.
Per case: 3.0 s; 10000 declared operations; 1024 MiB requested address-space cap (enforced only on Linux).
CPU: AMD EPYC 9V74 80-Core Processor; Python 3.12.14.
Harness: `c6feda52370586f26bc1a8114410a22d343c7069858a9fb5aee0e85ce0cda8a5`.

Primary measure is complete-process PAR2 time. The geometric mean of per-cell ratios guides this single-track search; it is not an aggregate Bitcoin-security score. Bootstrap bounds are exploratory. Group/hash counters are self-declared. Full cases, witnesses, pair orders and decisions are retained.

| Trial | Decision | Development speedup | Confirmation speedup | Hypothesis |
|---|---|---:|---:|---|
| 0001 | keep | 111.999× | 137.993× | Positive control: varying untouched W7 gives a full inner collision at four rounds, preserved by the full outer SHA-256 |

Incumbent: `candidates/9b8d828944eca93f89bb59385c7120a92fc0ffeed84e03cee75dc05698ac658e.py`.
All attempts remain in `journal.jsonl` and `trials/`. `results.tsv` and `state.json` are derived views.
