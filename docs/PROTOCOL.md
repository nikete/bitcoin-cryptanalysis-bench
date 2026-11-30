# Solver protocol and exact instances

## Invocation

The evaluator launches one fresh process per case. It writes one UTF-8 JSON object and closes stdin:

```json
{
  "protocol_version": 1,
  "budget": 1000000,
  "challenge": {
    "schema": "btcbench-challenge-v1",
    "case_id": "sha256-of-canonical-public-challenge",
    "track": "ecdlp-interval",
    "parameters": {},
    "instance": {}
  }
}
```

The process prints exactly one JSON object on stdout:

```json
{
  "answer": {"scalar": 123},
  "metrics": {
    "group_additions": 456,
    "solver_seconds": 0.1,
    "table_entries_peak": 64
  }
}
```

Use `"answer": null` for unsupported or unsolved cases. Send diagnostics to stderr. A zero process exit code is not a successful solution: the separate reference verifier recomputes the mathematical condition. Other statuses are `invalid`, `timeout`, `error`, and `protocol-error`. Do not emit NaN or Infinity. The output cap is 1 MiB; only a short diagnostic excerpt is retained.

Integers are JSON integers, never floats or booleans. JavaScript implementations must preserve large integers explicitly when parsing; ordinary JS `Number` cannot represent 256-bit scalars. Use a lossless JSON parser or another language. Hex fields encode fixed-length byte strings. Points are `[x, y]`; the point at infinity is `null` in arithmetic helpers, but target points must satisfy track validation.

`budget` is a cooperative requested work cap: group additions for the built-in EC algorithms, SHA256d evaluations for the built-in hash algorithms. It cannot enforce computation by arbitrary white-box code. Wall time is measured outside the solver. Solvers must disclose the units of any custom work counters.

## Challenge identity and suites

Canonical JSON means sorted keys, compact separators, and no nonfinite numbers. `case_id` is SHA-256 of the UTF-8 canonical challenge object excluding the `case_id` field. The `schema`, complete parameters and public instance are all bound. A suite's `suite_id` is SHA-256 of its canonical ordered list of sealed cases.

These hashes identify content; they are not attestations of the generator or the runtime. They do not contain witness-generation seeds. `seal_challenge`, `validate_challenge`, `digest`, and `validate_suite` live in `btcbench.protocol`.

Fresh suites sample distinct cases. The built-in presets include a toy group with only 138 nonidentity targets, so repetitions are capped at 138 and sampled without replacement. The default Wilson intervals are descriptive binomial intervals; for a substantial fraction of a finite toy population, use an appropriate finite-population analysis before inference.

## Elliptic-curve definitions

`ecdlp-toy` chooses `x` uniformly from `1 .. n-1`, then publishes `Q=xG` and the full small curve parameters. Presets have exact prime group order, cofactor 1 and verified cardinality. `bits` is the bit length of `n`, not an assertion that each preset has exactly `2^bits` points. Answer: `{"scalar": x}`.

`ecdlp-interval` uses the real secp256k1 constants. A random valid lower bound and an upper-exclusive bound describe an interval of width `2^bits`; the challenge's scalar is uniformly selected within it. Answer: `{"scalar": x}` with the stated interval constraint and `xG=Q`.

`ecdsa-nonce-leak` generates a full-entropy private key `d`, a synthetic digest integer `z`, and an ECDSA signature satisfying `s = k^-1(z + r*d) mod n`. It publishes a nonce interval of width `2^bits` revealing all but the low nonce bits. The solver must return `{"private_key": d}`; the verifier checks the public key, signature relation and actual disclosed nonce interval. It is a single-signature known-high-bits problem, not a general Hidden Number Problem benchmark.

`ecdsa-nonce-reuse` publishes two synthetic ECDSA signatures from distinct digest integers with the same nonce. Answer: `{"private_key": d}`. `bits=256` records the underlying scalar field size only; it is a deliberately elementary positive control.

`btcbench.ecc` exposes `Curve`, `add`, `neg`, `mul`, `SECP256K1`, and `TOY_CURVES`. These variable-time Python routines are for experiments. They are not production secret-key software.

## Hash definitions

Let `H_r` be the standard padded SHA-256 algorithm retaining only the first `r` rounds per compression block. Its IV, constants, 32-bit word width, schedule and feed-forward remain unchanged. Define:

`D(m) = H_outer_rounds(H_inner_rounds(m))`.

The inner result is always all 32 bytes. Round counts range from 1 to 64; both default to 64. The construction is standard SHA256d only at `(64,64)`.

For the first three hash tracks, an admissible message is exactly:

`32-byte payload || 16-byte public salt || ASCII BTCBv1!`.

This totals 55 bytes before SHA padding. Matching compares the top `bits` of the raw final digest interpreted big-endian. `target_hex` encodes that prefix as a **right-aligned integer** in `ceil(bits/8)` bytes; unused high bits must be zero.

| Track | Public data | Accepted answer |
|---|---|---|
| `sha256d-preimage` | Salt and target generated from a fresh undisclosed random payload | `{"payload_hex": "64 hex characters"}` matching the target |
| `sha256d-second-preimage` | Salt, reference payload and target | Same shape, but payload must differ from the reference |
| `sha256d-collision` | Salt | `{"left_hex": "...", "right_hex": "..."}`; two different 32-byte payloads with equal final prefixes |
| `sha256d-pow` | Fixed synthetic 76-byte header prefix | `{"nonce": 0}` with a valid uint32 nonce and target comparison |

PoW forms `header_prefix || nonce.to_bytes(4, 'little')` and accepts:

`int.from_bytes(D(header), 'little') <= 2^(256-bits)-1`.

The threshold is independently verified from `bits`; a submitted target cannot relax it. The fixed header need not be a valid consensus block, and the domain has only `2^32` nonces. High-difficulty templates may have no valid nonce.

`btcbench.hashes` exposes `compress`, `sha256_reference`, `sha256`, `sha256d`, `prefix_bits` and `compression_blocks` for white-box modeling. An explicit state parameter on `compress` is a low-level helper, not permission to replace the standard IV in a challenge.

## Results and scoring

Each report retains the whole suite, complete trial plan, settings, machine metadata, harness source digest, answers, independent verification verdicts, external wall times and declared solver metrics. `replay` checks content identities, expected trial coverage and all claimed successful witnesses without executing a submission.

The leaderboard groups results by suite, harness fingerprint, machine metadata, resource limits and exact parameters. Dropping a record from the declared trial plan is rejected. A solver that declares only a favorable subset still lacks full cell coverage and is unranked. Failed and missing trials receive a `2 × timeout` penalty; attempts are never discarded because they failed.

A contributor can edit a JSON report, so trusted performance requires a maintainer rerun. A successful replay certifies the mathematical witnesses and internal bookkeeping, not the timing provenance. See [methodology](METHODOLOGY.md) for inference limits and cost accounting.
