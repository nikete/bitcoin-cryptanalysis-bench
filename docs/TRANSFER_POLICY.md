# Turning upstream improvements into local research

This observatory imports attributed observations, derives only justified
relationships, and creates a queue of concrete experiments. Imported scores do
not become timings on our [local leaderboard](../LEADERBOARD.md).

The implemented classifier is
[`assess_transfer(observation)`](../observatory/transfer.py). It returns the
applicable routes, assumptions, pinned source artifacts when supplied, related
local tracks, and derived observations. It performs no network access, code
execution, or leaderboard writes. `derive_observations` is also available on its
own. The [source inventory](OBSERVATORY_SOURCES.md) identifies the upstream
contracts and licensing evidence.

## Three useful kinds of reuse

| Evidence | What transfers immediately | Concrete next experiment |
|---|---|---|
| An exact witness or executable solver for the same mathematical task | The witness can be independently checked; source can be queued with its digest, license and provenance | Freeze an adapter; run it and the strongest relevant incumbent on identical fresh local cases; retain all work and failures |
| A component improvement, such as reversible point addition | Its upstream component metrics and exact interface/evaluator cohort | Replay the component in the pinned upstream harness; propose a separately versioned component benchmark if needed |
| A reviewed analytical algorithm/bound | The attributed claim, assumptions, success requirement, charged work and review state | Port its algorithm or supporting experiment to appropriate small instances; test its mechanism without calling the resulting fit a production proof |

An AI review, a human acceptance, an executed witness, and an independently
rerun timing are separate evidence states. The adapter retains rejected and
pending claims. Current mathematical-claim frontiers require upstream human
acceptance; validated ECDSA.Fail circuit evaluations can populate the component
series without implying a complete cryptanalytic attack.

## Exact transfer rules

### Single SHA-256 collision → double SHA-256 collision

Let `H_r` be the complete standard-IV SHA-256 hash with the specified reduction,
and `D_(r,s)(m) = H_s(H_r(m))`. For distinct admissible messages:

`H_r(m0) = H_r(m1)` implies `D_(r,s)(m0) = D_(r,s)(m1)`.

This follows by applying the same deterministic outer function to equal
**complete** inner digests. The adapter projects an accepted SHA-256 rounds row
into `bitcoin-relation:sha256d-inner-collision:rounds`, with the same inner round
count and 64 outer rounds. It preserves the upstream evidence status and message
domain. It does not label the projection an executed double-hash experiment.

HashSmash's [SHA-256 profile](https://github.com/Layr-Labs/hash-smash-pareto/blob/master/target-profiles/sha256-r38-prefix-v1.json)
admits arbitrary complete messages. Our existing hash tasks admit exactly
`payload[32] || public_salt[16] || BTCBv1!`, before padding. A published arbitrary
message pair usually does not satisfy this domain, and appending the salt/domain
need not preserve its collision. The [38-step, two-block collision
paper](https://eprint.iacr.org/2026/2913) illustrates that mismatch: it motivates
an arbitrary-message double-hash benchmark extension, rather than a score on our
55-byte task.

Free-start, compression-only, near-collision, and truncated-inner-digest results
do not establish this implication for the required hash. A collision also does
not solve a chosen preimage, a chosen second preimage, or a mining threshold.
Cost conversion is separate: source work, tables and preprocessing remain
charged, while double-hash witness checks add outer evaluations. A normalized
time-memory score is not a count of SHA256d evaluations.

### Classical production DLP → analytical cost series and solver experiments

An accepted CurveSmash secp256k1 bound can populate
`bitcoin-target:secp256k1:classical-work-log2` because its
[target](https://github.com/Layr-Labs/curvesma.sh/blob/master/tracks/secp256k1-ecdlp/target-profile.json)
is the unrestricted production group. The adapter requires explicit classical
model, curve, target scope and log2 group-work units. It keeps the result
analytical. A required success probability in the rules remains a requirement;
it is never fabricated as an empirically measured per-submission probability.

Runnable code can be adapted to synthetic full-size-curve intervals or toy
groups, subject to its assumptions. Interval width, curve-specific constants,
public auxiliary information and small-field structure must be checked. A
secp256k1-specific trick need not survive changing the field, and a toy/interval
speedup cannot be inserted into a full-production cost curve. The
[upstream accounting rules](https://github.com/Layr-Labs/curvesma.sh/blob/master/tracks/secp256k1-ecdlp/rules.md)
also charge work beyond our simple group-addition counter; values cannot be
silently equated.

### Quantum point addition → component proxy only

ECDSA.Fail's [editable interface](https://github.com/Layr-Labs/ecdsafail-challenge/blob/main/benchmark.json)
is a reversible point-addition circuit, not a classical DLP solver. Preserve its
classical-offset versus coherent-input interface, ancilla cleanup, phase and
exceptional-input checks, gate accounting and evaluator revision. Replay the
candidate's actual `src/point_add/` against the protected upstream evaluator.

The adapter projects the reported product for **one circuit** into
`bitcoin-component:secp256k1-point-addition:log2-qubit-toffoli`. It never combines
the smallest qubit count from one circuit with the smallest Toffoli count from
another. The [research paper](https://arxiv.org/abs/2609.09582v2) distinguishes its
independently rerunnable per-call sensitivity model from full-Shor success.
Full-attack resources additionally require coherent integration, call counts,
depth, state preparation, error correction and physical execution assumptions.
The derived component has no full-Shor attack threshold.

## Observation → metric update → candidate queue

Automatic ingestion saves the fetched evidence and records both the upstream
event time and retrieval time. Deduplicate using the canonical service,
benchmark, track, submission, evaluation, scoring and validity versions. A new
fetch timestamp is not an improvement. Changed evidence or a changed human
decision produces an appended revision; historical records remain inspectable.
Mirrored API hostnames do not create independent observations.

Compare only matching target/profile, evaluator, metric, cost and success
conventions. Changes to protected inputs create a new cohort. An old score must
not inherit today's active evaluation version merely because its original
version is missing. Preserve raw metrics beside normalized ones, especially when
an upstream policy combines time and memory.

The implemented output uses these routes:

- **`metric-import`:** update an attributed external series if its evidence
  qualifies; eligible transformations produce separately identified derived
  rows with `parent_observation_id`, transformed `record_key`, and provenance.
- **`executable-candidate-review`:** expose an HTTPS artifact with a recorded
  SHA-256 digest as a candidate for review. A repository URL alone is insufficient.
  Missing licensing or source bytes remain explicit blockers.
- **`benchmark-extension`:** queue a protected-specification PR when the result
  needs an unsupported message domain, quantum interface or problem family.

Routes can coexist. `local_leaderboard_eligible` remains false throughout this
adapter. The local evaluator must produce and independently verify a new report;
a quoted upstream score or a mathematical lift cannot supply one.

### Review manifest for an imported candidate

A benchmark PR should carry this information. This is a review contract, not an
instruction to execute an upstream command during observation sync:

```json
{
  "schema": "btcbench-import-review-v1",
  "parent_observation_id": "recorded-observation-id",
  "source": {
    "repo": "https://github.com/owner/repository",
    "commit": "immutable-commit-required",
    "submission_id": "upstream-submission-id",
    "evaluation_id": "upstream-evaluation-id"
  },
  "artifacts": [
    {
      "path": "solver/source.py",
      "sha256": "exact-file-digest-required",
      "license": {"spdx": "review-required", "evidence_url": null},
      "authors": [],
      "modifications": "Describe the local adapter and retain upstream notices"
    }
  ],
  "compatibility": {
    "upstream_target_digest": null,
    "upstream_evaluator_digest": null,
    "upstream_scoring_version": null,
    "local_harness_sha256": null,
    "local_track": null,
    "exact_parameters": {},
    "transformation": null,
    "unmet_conditions": []
  },
  "validation": {
    "fresh_suite_id": null,
    "baseline_report": null,
    "candidate_report": null,
    "independent_witness_audit": null
  }
}
```

Resolve the license for each copied file and bundled table, preserve authors and
NOTICE/license texts, identify modifications, and pin dependencies. Review the
build and adapter before bounded execution on a disposable worker. Solver code
and benchmark changes use separate review paths; an imported solver cannot edit
the protected verifier to make itself compatible. Until a fresh paired report
passes the local process, its record remains an opportunity or external claim.

## Normalized progress means a declared scenario

For a fixed target, success requirement and cost model, let `L = log2(work)` and
`b = log2(attack_budget)`. Report **remaining work gap `L-b`**. For a fixed
reference `L0`, gap closure is `(L0-L)/(L0-b)` when the denominator is positive.
Keep raw values and unclipped negative/greater-than-one values. This fraction
describes a chosen log-work gap, not an attack probability or calendar date.

The default classical scenario uses **2^80 target-group-operation equivalents**;
its threshold is 80 on a log2-work axis. This is an explicit budget choice,
not an established feasible hardware capability. It does not apply to reduced
intervals, quantum components or arbitrary hardware timings.

SHA-256's `r/64` measures **round coverage**, with inner and outer round counts
separate. Reaching 64 says nothing by itself about useful cost or Bitcoin mining.
Output-bit coverage and collision/preimage/threshold tasks remain separate.

The default quantum scenario uses **Q×T ≤ 10^8 per point addition**. On the
imported log2 axis its threshold is `log2(10^8) ≈ 26.5754`; raw and logarithmic
values must never be mixed. It is a component proxy only. No normalized score
combines these three scenarios into “percent of Bitcoin broken.”
