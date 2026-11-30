# Bitcoin Cryptanalysis Observatory & Bench

**Follow cryptanalysis progress across existing research communities, then test
transferable ideas on inexpensive, independently verified Bitcoin-related tasks.**

The observatory aggregates [CurveSmash, HashSmash and ECDSA.Fail](docs/OBSERVATORY_SOURCES.md),
preserving their source credit, evidence levels and evaluator versions. It
rebuilds conditional progress scenarios and a [transfer queue](docs/TRANSFER_POLICY.md).
The execution lab supplies reduced elliptic-curve and SHA256d instances for
testing candidate algorithms and reproducing improvements.

## Live observatory

[**Open the current report and assumptions →**](OBSERVATORY.md)

![Observed progress and conditional rate, acceleration and jerk scenarios](docs/observatory/progress.svg)

![Upstream observations, evidence cohorts and record improvements](docs/observatory/history.svg)

![Sensitivity to exploratory versus human-accepted evidence](docs/observatory/sensitivity.svg)

Eight configured views distinguish published exploratory claims from human
acceptance, and analytical bounds from executed circuit components:

| Target | Explicit milestone |
|---|---|
| Full-size classical secp256k1 DLP | 2^80 target-group-operation equivalents |
| 39-round SHA-256 collision cost | Normalized time-memory cost 2^80 |
| SHA-256 collision round coverage | 64 rounds under a fixed normalized cost ceiling of 2^100 |
| Reversible quantum point addition | Q×T ≤ 10^8 for one component |
| Full SHA256d preimage | 2^80 evaluations; explicit zero-pace fallback without a matching feed |

Each view reports constant-rate, constant-acceleration and constant-jerk
continuations. The [configuration](observatory/config.json) fixes the budgets,
90-day fit window, sensitivity windows and bootstrap policy. A scenario can have
no finite crossing. These are separate mathematical predicates and resource
models; their normalized progress is not a common “percent of Bitcoin broken.”

## Refresh or reproduce

The core supports Python 3.11+. Use Python 3.12 to reproduce the committed
numerical outputs exactly. Plotting dependencies are separate from the
standard-library core.

```bash
python -m pip install -r requirements-observatory.txt
python -m observatory refresh   # Fetch public metadata; rebuild report and figures
python -m observatory build     # Rebuild offline from the committed snapshot
python -m observatory check     # Verify archive identity and deterministic outputs
```

The scheduled workflow checks every six hours and commits generated data,
figures and the report. It never executes upstream submission code. See the
[refresh guide](docs/OBSERVATORY.md) for custom configurations and output paths.

## Execution lab

[**Local leaderboard**](LEADERBOARD.md) · [**Executed research results**](RESEARCH_RESULTS.md)

Eight classical tracks cover toy/interval DLP, synthetic ECDSA nonce failures,
SHA256d preimages, second preimages, collisions and threshold search.
[Exact definitions](docs/PROTOCOL.md) specify what is weakened. Every SHA256d
instance retains all 256 inner-digest bits; rounds and final-output difficulty
are separate axes.

The autoresearch controller freezes source, pairs candidate and incumbent runs,
confirms gains on fresh cases, and retains every decision:

```bash
python -m btcbench research init --directory .research/demo \
  --candidate research/solver.py --track ecdlp-interval --bits 16 20 24
python -m btcbench research evaluate --directory .research/demo \
  --candidate research/candidates/jacobian_bsgs.py \
  --hypothesis "Batch inversion reduces BSGS arithmetic cost"
python -m btcbench research status --directory .research/demo
```

The included candidate improves a known square-root algorithm's implementation.
Imported observations create attributed metrics and experiment opportunities;
local leaderboard entries require their own independently verified runs.
Source imports and benchmark changes receive separate review.

## Contribute

Start with [AGENTS.md](AGENTS.md) and [CONTRIBUTING.md](CONTRIBUTING.md).
Improve a source adapter, evidence mapping, scenario, transfer, or local solver.
The [coding-agent playbook](program.md), [autoresearch guide](docs/AUTORESEARCH.md)
and optional [Codex adapter](examples/propose_codex.py) support bounded experiments.
Unknown solver code belongs on disposable workers; the local runner is not a sandbox.

```bash
python -m unittest discover -s tests -v
python -m btcbench replay results/baselines.json
```

[Methodology](docs/METHODOLOGY.md) · [Prior art](docs/PRIOR_ART_CRYPTO.md) ·
[Autoresearch lineage](docs/AUTORESEARCH_LINEAGE.md) · [Roadmap](docs/ROADMAP.md) ·
[References](docs/REFERENCES.md). Repository-owned code is MIT licensed;
upstream artifacts retain their own licenses and attribution.
