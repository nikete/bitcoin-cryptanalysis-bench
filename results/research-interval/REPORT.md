# Local research campaign

**Local, adaptive, unreviewed measurements. No production security claim.**

Track: `ecdlp-interval`; bits: [16, 20, 24]. Development: 5 cases/cell; fresh confirmation: 10 cases/cell.
Per case: 3 s; 1000000 declared operations; 1024 MiB requested address-space cap (enforced only on Linux).
CPU: AMD EPYC 9V74 80-Core Processor; Python 3.12.14.
Harness: `c6feda52370586f26bc1a8114410a22d343c7069858a9fb5aee0e85ce0cda8a5`.

Primary measure is complete-process PAR2 time. The geometric mean of per-cell ratios guides this single-track search; it is not an aggregate Bitcoin-security score. Bootstrap bounds are exploratory. Group/hash counters are self-declared. Full cases, witnesses, pair orders and decisions are retained.

| Trial | Decision | Development speedup | Confirmation speedup | Hypothesis |
|---|---|---:|---:|---|
| 0001 | keep | 1.417× | 1.446× | Use Jacobian BSGS and batch inversions to reduce field-inversion cost while retaining square-root work |
| 0002 | duplicate | — | — | Use Jacobian BSGS and batch inversions to reduce field-inversion cost while retaining square-root work |
| 0003 | discard | 0.014× | — | Negative control: returning no witness must be rejected even when the process exits quickly |

Incumbent: `candidates/516cfcd9bc3c9a031641b8fc577e3209b1301bc464e7c9b599324adc58655f72.py`.
All attempts remain in `journal.jsonl` and `trials/`. `results.tsv` and `state.json` are derived views.
