# Executed research-loop results

**Two campaigns completed on 2026-11-30: a known elliptic-curve implementation
improvement passed fresh confirmation, and a deliberately weak SHA-256d control
produced verified collisions. These are local, adaptive, unreviewed results.**

The interval candidate was authored by a coding agent using ordinary BSGS,
Jacobian arithmetic, and batch inversion. The automatic campaign used the
[static proposal adapter](examples/propose_candidate.py), which supplied that
same file twice. This demonstrates an executing controller with persistent
keep/duplicate/discard decisions; it does not demonstrate autonomous LLM
discovery or a novel cryptanalytic method. See the [research
workflow](docs/AUTORESEARCH.md) for connecting a proposer.

## Real-curve interval DLP

Both implementations solved **30/30 fresh confirmation cases**, ten per
parameter cell. The reference uses affine BSGS; the candidate uses the same
square-root search with cheaper coordinate arithmetic. Complete-process wall
time includes Python startup. Since every case succeeded, PAR2 equals ordinary
mean wall time here. [Confirmation summary](results/research-interval/trials/0001/confirmation/summary.json)

| Unknown scalar bits | Reference mean, ms | Candidate mean, ms | Reference/candidate |
|---:|---:|---:|---:|
| 16 | 76.126 | 66.290 | 1.148× |
| 20 | 116.602 | 66.002 | 1.767× |
| 24 | 181.231 | 121.680 | 1.489× |

The geometric mean across cells was **1.4457×**, following **1.4174×** on the
15 development cases. These small, adaptively selected samples support this
local decision; bootstrap bounds are exploratory, not calibrated significance
claims. The reference implementation is not the fastest known BSGS implementation.

Mean declared work on confirmation cases shows the mechanism:

| Bits | Group additions: reference → candidate | Field inversions: reference → candidate |
|---:|---:|---:|
| 16 | 779.9 → 818.7 | 776.9 → 3.8 |
| 20 | 1,877.1 → 1,903.1 | 1,874.1 → 8.8 |
| 24 | 6,276.2 → 6,284.2 | 6,273.2 → 29.2 |

These are averages from the raw [reference](results/research-interval/trials/0001/confirmation/incumbent.json)
and [candidate](results/research-interval/trials/0001/confirmation/candidate.json)
records. Setup, including the full lower-bound scalar multiplication, is
charged. Batching can perform extra giant steps before checking a match; that
work is also charged. The complexity remains **O(√W) group work and memory** for
interval width W. Neither the exponent nor unrestricted secp256k1 security
improves. Counters are self-declared; the [algorithm
note](research/candidates/README.md) states the arithmetic and memory limitations.

## Reduced-round SHA-256d positive control

The task compared all 256 final digest bits with **four inner rounds and 64
outer rounds**. Changing payload word W7 leaves the entire inner digest
unchanged because four rounds never consume that word. The full outer hash
therefore preserves the collision. This is an elementary structural control;
the result concerns that exact reduced function.

On fresh confirmation, the construction solved **10/10**, using **two SHA256d
evaluations per case**. Birthday search solved **0/10** after its 10,000-evaluation
budget on every case. Candidate mean wall time was **43.480 ms**; unsuccessful
birthday attempts averaged **191.241 ms**. The generated report's **137.993×**
value is a **PAR2 penalty ratio**: each failed attempt receives six seconds. It
is not a measured wall-time speedup or an estimate of birthday time to success.
[Reference records](results/research-sha256d/trials/0001/confirmation/incumbent.json)
and [candidate records](results/research-sha256d/trials/0001/confirmation/candidate.json)
retain every witness and failure.

## Every observed attempt and measured cost

| Campaign / trial | Observed outcome | Controller trial time |
|---|---|---:|
| Interval initialization | Reference solved 15/15 development cases | Outside trial timer |
| Interval 0001 | Both 15/15 development and 30/30 confirmation; **keep** | 12.120 s |
| Interval 0002 | Identical source; **duplicate**, no solver evaluation | <0.001 s |
| Interval 0003 | Empty template 0/15 versus incumbent 15/15; **discard**, no confirmation | 2.283 s |
| SHA initialization | Birthday search solved 0/5 | Outside trial timer |
| SHA 0001 | Construction 5/5 development and 10/10 confirmation; birthday 0/5 and 0/10; **keep** | 3.765 s |

The two static proposal calls took another **0.129 s** in total. These journal
timers measure controller experiments and adapter execution, **not total
research cost**. Coding-agent/model usage, earlier development, research, and
test execution were not metered by these campaigns. No complete LLM-development
cost or autonomous-search efficiency claim follows. Full histories:
[interval REPORT](results/research-interval/REPORT.md),
[SHA REPORT](results/research-sha256d/REPORT.md), and their adjacent journals,
frozen sources, suites, pair orders, partial records, and decisions.

## Reproduce the recipe

Use fresh directories; these commands generate fresh randomness and will not
reproduce the exact timings. Both campaigns used five development and ten
confirmation cases per cell, a three-second cap, 1,024 MiB Linux address-space
cap, and 1.05 minimum-speedup/regression gates. Saved configurations identify
Linux 6.18.57, Python 3.12.14, x86_64, and AMD EPYC 9V74 hardware with nine visible
logical CPUs. [Interval config](results/research-interval/config.json),
[SHA config](results/research-sha256d/config.json).

```bash
python -m btcbench research init --directory local-results/repeat-interval \
  --candidate research/solver.py --track ecdlp-interval --bits 16 20 24 \
  --repeats 5 --confirmation-repeats 10 --timeout 3 --budget 1000000 \
  --memory-mb 1024 --min-speedup 1.05 --max-cell-regression 1.05
python -m btcbench research auto --directory local-results/repeat-interval \
  --proposer-command 'python examples/propose_candidate.py --candidate research/candidates/jacobian_bsgs.py --hypothesis "Use Jacobian BSGS and batch inversions to reduce field-inversion cost while retaining square-root work"' \
  --max-experiments 2 --max-seconds 180 --proposer-timeout 300
python -m btcbench research evaluate --directory local-results/repeat-interval \
  --candidate examples/solver_template.py \
  --hypothesis "Negative control: returning no witness must be rejected even when the process exits quickly"

python -m btcbench research init --directory local-results/repeat-sha256d \
  --candidate research/solver.py --track sha256d-collision --bits 256 \
  --inner-rounds 4 --outer-rounds 64 --repeats 5 --confirmation-repeats 10 \
  --timeout 3 --budget 10000 --memory-mb 1024 \
  --min-speedup 1.05 --max-cell-regression 1.05
python -m btcbench research evaluate --directory local-results/repeat-sha256d \
  --candidate examples/early_round_collision.py \
  --hypothesis "Positive control: varying untouched W7 gives a full inner collision at four rounds, preserved by the full outer SHA-256"
```

Use the revision matching these recorded SHA-256 identities:

| Component | SHA-256 |
|---|---|
| Pinned harness | `c6feda52370586f26bc1a8114410a22d343c7069858a9fb5aee0e85ce0cda8a5` |
| Initial reference solver | `c2fd00b4520bc501029e666ad177ec8d30de65acf95510209310b5e3cb6674a1` |
| Jacobian candidate | `516cfcd9bc3c9a031641b8fc577e3209b1301bc464e7c9b599324adc58655f72` |
| SHA structural candidate | `9b8d828944eca93f89bb59385c7120a92fc0ffeed84e03cee75dc05698ac658e` |
| Empty negative control | `b477c0b2954124d7168d71a7e732ce92fdf03f0c549add1b957430340350383f` |

Validation at this revision: **92 tests passed**, including cryptographic
arithmetic, independent witness checks, controller recovery, failure paths and
the optional Codex adapter's protocol (tested with a fake CLI, without a model call).
Run `python -m unittest discover -s tests -v`. `python scripts/replay_research.py`
rechecks all 170 archived campaign records, 135 valid solutions, source identities,
fresh-case separation and promotion decisions without executing a solver. A fresh
smoke suite also completed all 38 applicable trials. Replay does not authenticate
elapsed times or constitute an independent rerun.
