# Methodology

## What a result means

This project measures algorithms on precisely specified, deliberately easier problems related to Bitcoin's cryptographic primitives. A result is a verified witness plus a measured computation under one parameter setting. A toy success is not a compromise of Bitcoin, and an unsuccessful run is not evidence of security.

Keep three kinds of claims separate:

1. **Executed result:** a concrete witness passes the independent verifier, with a retained public challenge and run record.
2. **Empirical improvement:** a solver performs better over fresh instances at the same parameters, budget, machine and software environment.
3. **Theoretical proposal:** a proof or estimated complexity, including all assumptions and setup costs. This is valuable research, but is not an executed leaderboard result.

The baseline suite is a starting point for comparing algorithms, not a claim to implement the fastest known cryptanalysis. Python speed differences, optimized native arithmetic and hardware improvements must not be described as new attacks without further evidence.

## Executable problem families

The CLI and versioned suite manifests are authoritative for the currently implemented tracks and parameter values. This table describes the initial seven families and one positive control.

| Track | Actual problem | What is made easier | What must not be inferred |
| --- | --- | --- | --- |
| `ecdlp-toy` | Given a small curve, prime-order generator `G` and `Q=xG`, recover `x` | The entire field and subgroup are small | That a tiny curve represents the arithmetic or security of secp256k1 at 256 bits |
| `ecdlp-interval` | Given real secp256k1 `Q=xG` and a declared interval, recover `x` | Secret-key uncertainty is restricted to the interval | That unrestricted secp256k1 keys have the same difficulty |
| `ecdsa-nonce-leak` | Recover a synthetic full-entropy secp256k1 signing key from a valid signature and a partly revealed nonce | Most nonce bits are supplied to the solver | That a correctly generated, unrevealed nonce is weak |
| `ecdsa-nonce-reuse` | Recover a synthetic key from two ECDSA signatures sharing the same nonce | A known catastrophic nonce error is deliberately introduced | That solving this positive control constitutes a new cryptanalytic advance |
| `sha256d-preimage` | Find an admissible message matching the specified truncated double-hash target | Final digest width and/or compression rounds are reduced | That a short target match is a full 256-bit preimage |
| `sha256d-second-preimage` | Find a distinct admissible message matching the reference message's specified double-hash bits | Final digest width and/or rounds are reduced | That an arbitrary collision substitutes for a chosen reference message |
| `sha256d-collision` | Find two distinct admissible messages with equal specified double-hash bits | Final digest width and/or rounds are reduced | That collision finding gives mining work or a preimage attack |
| `sha256d-pow` | Vary a nonce in a synthetic 80-byte header until its little-endian double-hash integer meets the target | The threshold is easier and/or rounds are reduced | That a collision or big-endian leading-zero test solves Bitcoin's proof-of-work condition |

For toy curves, the fixtures publish the complete `(p,a,b,G,n,h)` parameters. They use the same `j=0` form `y²=x³+7`, prime field and prime full group order with cofactor one. Their audits check exact cardinality, nonzero generator, `nG=O`, nonsingularity, embedding degree greater than 16, and exclusion of anomalous and supersingular fixtures. These properties prevent several accidental shortcuts; they do not make small fields cryptographically equivalent to secp256k1. An algorithm exploiting coordinates or this curve family is allowed and should explain that dependence.

The nonce-leak and nonce-reuse tracks model compromised nonce generation or disclosure. Nonce reuse is a correctness control with an elementary algebraic baseline; its 256-bit parameter describes the underlying curve, not a 256-bit search problem. It is distinct from breaking elliptic-curve discrete logarithms or forging BIP340 signatures. The initial suite does not implement Schnorr forgery, general multi-signature lattice recovery, side-channel exploitation, quantum hardware, or attacks on a live Bitcoin node. Proposals for such additional benchmark families need their own verifier and explicit assumptions.

## Define the reduced hash exactly

Let `H_r` mean SHA-256 with the standard initial value, message padding, 32-bit operations, message schedule and feed-forward, but only the first `r` compression rounds of each block. The double-hash benchmark is

`D_(r1,r2)(m) = H_r2(H_r1(m))`.

The inner result is always the full 32-byte digest. For the matching and collision tracks, truncation keeps the most significant bits of the raw final digest interpreted big-endian; it is applied only after the second hash. The message domain is a 32-byte variable payload followed by the public 16-byte salt and the seven-byte domain separator `BTCBv1!`. The outer hash includes ordinary padding of that 32-byte input. At `(r1,r2)=(64,64)`, this is ordinary SHA256d.

Round reduction and output truncation are separate axes. Compare `(16,64,b)` only with another run at exactly `(16,64,b)`, not with `(64,16,b)` or `(16,16,b)`. Fixed-IV, free-start and semi-free-start compression attacks are also different tasks; the initial hash tracks do not grant a chosen IV. Published compression-function witnesses or multi-block hash attacks may require a separate message domain to reproduce.

Very early rounds can leave some output bits insensitive to the variable message bytes. This is a real property of the specified reduced function, but also means random-function cost estimates can fail. Report the exact message layout, salt, variable positions and rounds. A planted target guarantees an admissible preimage exists; it does not make the target distribution uniform over all digest bit strings. Never silently change the domain or target sampling when comparing solvers. A distinct second preimage is not guaranteed to exist within the fixed payload domain at high output widths, even when a planted preimage does.

The 80-byte header track uses a fixed prefix and a 32-bit nonce, encoded little-endian, and compares `int.from_bytes(digest, 'little') <= target`. For `target = 2^(256-b)-1`, an ideal independent trial succeeds with probability `2^-b`. A fixed header offers only `2^32` nonce values: the probability that any nonce works is approximately `1-exp(-2^(32-b))`. Hard cells can therefore have no solution. Refreshing an extranonce or other header field would define a larger search domain and must be a separate, explicit benchmark version.

## Freshness and reproducibility

A public generator seed that determines an ECDLP secret or a planted preimage exposes the answer. Do not publish such seeds as challenge metadata, and do not derive hidden witnesses from public instance IDs. Generate witnesses using fresh private randomness; give the solver only the public challenge. Verification of `xG=Q` or a hash relation needs no retained secret witness.

A stored challenge and complete solver invocation are enough to reproduce a run; regeneration from a public secret-revealing seed is unnecessary. Saving solved challenges makes them useful development fixtures. It also makes them unsuitable as future holdouts.

For a credible evaluation:

- Freeze and record the solver revision before generating the evaluation suite.
- Generate fresh challenges under the same public distribution, then run every compared solver on the identical suite.
- Record the suite digest and retain every attempted case, including failures, crashes and timeouts.
- Separate public development results from fresh evaluation results. Review against contamination after unexpected improvements.
- Freeze the trusted generator, verifier and scoring code. A submission cannot award itself credit by modifying these components.

These are evaluation requirements. The local runner alone is not an independent attestation service: an author can fabricate a run log, and an editor can alter a result file. A published result should be labeled according to who reran it and on what revision.

## Cost accounting and ranking

### Comparison cells

A comparison cell fixes the track, complete parameters, suite digest, attempt count, operation budget, timeout, machine and software cohort. Do not combine differing round counts, key intervals, leakage assumptions, IV models or hardware into one universal points score.

The initial ranking is **success fraction first, then mean PAR2 time**. For each attempted instance, PAR2 charges elapsed wall time for a verified solution and twice the timeout for an unsuccessful run. Failures remain in the denominator. This deliberately penalizes a solver that solves a few lucky cases quickly while abandoning the others. Also show the underlying solved/attempted count, ordinary elapsed time and failure reasons; the score must not hide them.

Report portable operation counts as a secondary measure. Costs should include all failed attempts, restarts, table construction, parameter-specific preprocessing and work done before the first successful witness. Total declared work divided by the number of solved cases can be useful as a restart-cost statistic; it is undefined when nothing is solved and is not a universal complexity estimate. Never average only successful cases and call the result expected attack cost.

### Trusted and declared measurements

The harness can measure elapsed time and independently validate answers. A solver can report group additions, multiplications, hash evaluations, compression calls, round steps, peak table size and other useful counters. Those counters are **declared**, not adversarially verified. Process memory, GPU use and remote computation require additional measurement; do not imply that a table-entry counter is a complete memory measurement.

Allow white-box solvers to use native code, SAT/SMT encodings, algebraic representations, partial-round calculations and direct coordinate arithmetic. Forcing every approach through one Python oracle would measure compliance with an interface and prevent some of the advances this project wants to discover. A custom solver must explain how its cost accounting maps to its actual computation. If comparing implementations with different arithmetic representations, record field operations or circuit work as appropriate instead of pretending all group operations have identical machine cost.

Separate and disclose:

- One-time algorithm development or model training.
- Per-family preprocessing, including reusable lookup tables.
- Per-instance setup and online solve cost.
- Total campaign cost across all attempts, including failed searches.

Both fresh-start and amortized results are useful. An amortized result must specify the number of targets sharing setup and publish the unamortized total. A precomputed answer table for the public fixtures is not an algorithmic improvement.

The distinction matters in current research: the November 2026 38-step SHA-256 collision preprint reports a 53 GPU-hour search, but also 52,300 vCPU-hours to choose fixed state words, 7.4 GB of tables and substantial table accesses outside its compression-call count. The paper presents these costs explicitly; a benchmark should preserve that care rather than report only its fastest phase. [Source](https://eprint.iacr.org/2026/2913)

## What constitutes an improvement?

First establish correctness on tiny exhaustive cases and standard known-answer vectors. Then use enough fresh cases to separate improvement from lucky targets, and examine more than one difficulty level. A handful of development trials can establish that the harness works; it does not support a strong speedup or scaling claim.

Useful progression is:

1. Better time or memory at an unchanged task and success rate.
2. Better operation counts, with all setup charged and a clear cost model.
3. A stable change across several parameter sizes, with uncertainty and failures shown.
4. A mathematical explanation of which structural property is being exploited and which assumptions allow transfer to larger instances.

A fitted slope over tiny sizes is evidence about those sizes. Startup overhead, cache effects, preprocessing, field arithmetic and changes in available algorithms can dominate it. The leaderboard does not extrapolate tiny experiments into a date for breaking production Bitcoin.

As reference models, ideal truncated preimages cost on the order of `2^b` trials and collisions `2^(b/2)`; generic prime-order ECDLP costs on the order of `sqrt(n)` group operations, while an interval of width `W` permits generic interval attacks on the order of `sqrt(W)`. These are model-dependent comparisons. Shoup's lower bound concerns generic algorithms; it does not prove a lower bound for every coordinate-aware attack on a particular curve. [Sources](REFERENCES.md)

## Contribution and evaluation integrity

A useful solver contribution includes runnable code, supported tracks and parameters, an algorithm description, randomness policy, cost model, preprocessing artifacts or reconstruction instructions, and complete trial outputs. Attribute adapted algorithms and external code. An AI agent should make the same reproducible contribution as a human researcher.

Pull-request tests can check correctness in an ephemeral runner with read-only permissions. Untrusted code must not receive repository write tokens, signing keys or unrelated credentials. In particular, do not use `pull_request_target` to execute a submitted checkout. Changes to challenge generation, verification or scoring require separate review and a benchmark version change when task semantics change.

A subprocess timeout is a reliability control, not a sandbox. A locally launched solver executes with the invoking user's access unless the operator supplies additional isolation. Official evaluation of unknown code should use disposable machines or an appropriate container/VM configuration without secrets or access to unrelated files. No claim of secure isolation or third-party validation follows merely from a successful CLI run.

Recommended harness checks include malformed JSON, oversized output, duplicate or non-distinct collision messages, out-of-range scalars/nonces, booleans accepted as integers, invalid curve points, tampered parameter fields, false success reports, NaN/negative counters, worker crashes, hangs and missing trial records. A verifier must recompute the actual mathematical condition rather than trust a claimed digest or `success` field.
