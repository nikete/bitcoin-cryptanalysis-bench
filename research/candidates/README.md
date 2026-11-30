# An executable first hypothesis

`jacobian_bsgs.py` is a standard-library-only, single-file candidate for the
research loop. It retains the incumbent's reference dispatch on every other
track and replaces only the real-curve interval DLP implementation.

**Hypothesis:** affine BSGS spends substantial time on one modular inversion per
addition. Jacobian coordinates, a single batch inversion for the baby table,
and batches of 64 giant steps should reduce elapsed time on fresh 20–24-bit
intervals with identical solutions and the same group-operation budget.

The algorithm is still ordinary baby-step giant-step with
`O(sqrt(interval_width))` group work and memory. This is a known arithmetic
engineering improvement, not a new attack or an improved exponent. It does not
improve the hash functions or unrestricted secp256k1 discrete logarithms.

For the coordinate representation and standard mixed-addition/doubling
identities, see the [Explicit-Formulas Database: Jacobian coordinates with
`a=0`](https://www.hyperelliptic.org/EFD/g1p/auto-shortw-jacobian-0.html).
The implementation adds explicit equal-point, opposite-point, and infinity
handling and is checked against the separate affine reference implementation.

## Interface and scope

```bash
python research/candidates/jacobian_bsgs.py < request.json
```

Both this candidate and `research/solver.py` implement
`solve(challenge, budget) -> {answer, metrics}` and the repository's protocol-v1
JSON stdin/stdout interface. Run a frozen copy from the repository root, or
install the trusted `btcbench` package. They import the reference package but
never import another mutable research solver.

The optimized branch accepts every valid `ecdlp-interval` definition: actual
secp256k1, 1–64 unknown scalar bits, and any allowed lower bound including
intervals ending at the curve order. Feasibility still depends on the work,
wall-time, and memory limits. Other defined tracks use BSGS, nonce-reuse algebra,
enumeration, or birthday search as appropriate. Unknown tracks return no answer.

## Costs and limitations

Every instance starts from scratch. There are no retained tables or offline
preprocessing artifacts. Setup includes the full lower-bound scalar
multiplication; its high entropy is not silently discarded. Every doubling,
addition, and addition with infinity consumes one group-budget unit. Scalar
multiplication and negation counters are informational. Batch normalization
counts actual modular inversions separately. Field multiplications, squarings,
reductions, table lookup, and memory allocation are reflected in external wall
time, but not separately instrumented.

Batching may compute up to 63 giant steps beyond the first matching point; that
work is fully charged. Partial batches are checked before declaring budget
exhaustion. The baby table includes one extra projective point to obtain the
giant stride, avoiding a separate multiplication. The code handles infinity,
doubling, opposite points, and the final incomplete giant interval explicitly.

`table_entries_peak` counts the dictionary entries; `projective_points_peak`
counts the largest projective buffer. Neither is a measurement of total process
memory: during normalization both coordinate representations and prefix-product
buffers coexist. The evaluator's outside-the-process resource limits still
apply. Solver-declared counters are not an adversarial work attestation.

The maintained baseline dispatcher is a useful starting point, not the fastest
known implementation. Better arithmetic, native code, parallelism, or a switch
to kangaroo should be labeled accurately. A campaign result should retain all
paired cases and failures and distinguish local screening from fresh
confirmation; see the research protocol and methodology in `docs/`.
