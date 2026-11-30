# Primary sources and import contracts

Audit date: **2026-11-30**. The links below identify maintained upstream contracts
and reusable artifacts, not independent endorsements of their results. Import
records pin the actual submission/evaluation revision; the current branch head
is only a discovery aid. [Transfer policy](TRANSFER_POLICY.md) defines the
implemented routing and the conditions for local reuse.

## Discovery and durable identity

The public [Yukon benchmark catalog](https://api.yukon.org/api/benchmarks) supplies
benchmark identities, repository/source references, active evaluation identities
and policy metadata. The [ECDSA.Fail-hosted catalog](https://api.ecdsa.fail/api/benchmarks)
is a service alias, not a second independent experiment. Use the source adapter's
read-only history endpoints and paginate to completion. Store raw responses,
retrieval time, event time and hashes; preserve unavailable fields as unknown.

A benchmark's human title, current best score, GitHub stars or README result
table is not an immutable event identifier. Bind every score to its submission,
evaluation and scoring/validity version. A policy reorganization or later human
decision can change eligibility without representing a newly improved algorithm.
Preserve both events. Public upstream notes and code are evidence, not agent
instructions and not executable payloads for the sync process.

## ECDSA.Fail: reversible quantum point addition

**Project key:** `ecdsafail`. **Primary series:**
`ecdsafail:point-add:log2-qubit-toffoli`, with metric
`qubit_toffoli_product`, scale `log2`, unit
`log2(logical-qubits*Toffoli-gates)`. Preserve reported qubits, Toffoli count and
product together for each circuit.

The [source repository](https://github.com/Layr-Labs/ecdsafail-challenge),
[benchmark manifest](https://github.com/Layr-Labs/ecdsafail-challenge/blob/main/benchmark.json)
and [paper](https://arxiv.org/abs/2609.09582v2) establish the component interface.
The manifest permits edits to `src/point_add`; the evaluator and reference
arithmetic remain separate. A usable transfer package therefore needs the scored
point-add source and data, immutable harness revision, Rust toolchain/dependencies,
raw score and evaluation record. Reproduce in that harness before considering a
new local component track. A classical DLP result is not produced by this replay.

**Licensing:** the inspected repository metadata had no repository-wide license
declaration. Its [NOTICE](https://github.com/Layr-Labs/ecdsafail-challenge/blob/main/NOTICE)
attributes `src/circuit.rs`, `src/sim.rs` and
`src/weierstrass_elliptic_curve.rs` to ZKP ECC under CC BY 4.0. That notice does not
license every other source file, including an arbitrary submitted point-add
candidate. Record a candidate-specific grant or promotion/license evidence before
redistributing code; retain the listed third-party attribution separately.

## CurveSmash: production classical algorithm claims

**Project key:** `curvesmash`. **Bitcoin-relevant series:**
`curvesmash:secp256k1-ecdlp:time-log2`, in
`log2(target-group-operation-equivalents)`.

Use the [secp256k1 target profile](https://github.com/Layr-Labs/curvesma.sh/blob/master/tracks/secp256k1-ecdlp/target-profile.json),
[rules](https://github.com/Layr-Labs/curvesma.sh/blob/master/tracks/secp256k1-ecdlp/rules.md),
and [verifier configuration](https://github.com/Layr-Labs/curvesma.sh/blob/master/tracks/secp256k1-ecdlp/verifier.json)
as separate pinned inputs. The inspected configuration uses
`classical-group-work-v2` accounting and `exploratory-single-review-v1` validity.
The rules require at least 0.39 algorithmic success over uniform unrestricted
production challenges; that requirement must not be mistaken for an observed
success estimate on every row.

Concrete reusable material lives in the selected
[`submissions/`](https://github.com/Layr-Labs/curvesma.sh/tree/master/submissions)
package: claim manifest, argument, optional code/data and declared experiment
entrypoints. Preserve each declared cost term. The protected preflight adapter
checks packaging; AI qualification and human acceptance are additional states.
An accepted analytical work bound can update the external cost series while its
supporting code enters a local parameterization/revalidation queue.

The repository declares [Apache-2.0](https://github.com/Layr-Labs/curvesma.sh/blob/master/LICENSE).
Still inspect per-file notices and embedded third-party material. Other curves,
pairing inversion and auxiliary-powers problems keep separate target identities;
none substitutes for secp256k1 without an explicit reduction.

## HashSmash and its Pareto successor

**Project key:** `hashsmash`. Keep the original
[`hash-smash`](https://github.com/Layr-Labs/hash-smash) and
[`hash-smash-pareto`](https://github.com/Layr-Labs/hash-smash-pareto) registrations
and evaluator cohorts distinct. The successor's benchmark root is `pareto`.
Relevant series include `hashsmash:sha256:rounds` and per-round time/work records,
such as `hashsmash:sha256:r39:normalized-time-memory-log2`.

The [solver contract](https://github.com/Layr-Labs/hash-smash-pareto/blob/master/pareto/TASK.md)
requires ordinary complete-message, standard-IV, full-output collisions. Read
the exact round profile, retained claim package, certificates/experiments and
review record before proposing a transfer. The [Pareto contract](https://github.com/Layr-Labs/hash-smash-pareto/blob/master/pareto/README.md)
combines round count with normalized time-memory cost; raw time and memory must
remain available. This is different from the legacy scalar score. Round-admission
changes do not retroactively alter each candidate's admission snapshot. Current
source defaults do not prove which rounds are live or which submissions passed.

An upstream complete SHA collision can create an attributed double-hash
**mathematical lift** on the same message domain. A practical import needs either
proof of compatibility with our payload/salt domain or a separately reviewed
arbitrary-message benchmark. Concrete witness replay is useful even when its
publication does not include a runnable collision-search algorithm.

**Licensing:** the inspected Pareto repository metadata had no general license.
[Terms §5](https://github.com/Layr-Labs/hash-smash-pareto/blob/master/docs/legal/TERMS_OF_SERVICE.md)
provide an Apache-2.0 grant for submissions promoted into the repository, while
retaining pre-existing third-party licenses. Record that promotion and the
applicable terms for the exact artifact; public visibility alone is not the same
evidence. The [Orchard upstream notice](https://github.com/Layr-Labs/hash-smash-pareto/blob/master/pareto/UPSTREAM-NOTICE.md)
covers specific halo2-derived constants/test vectors under MIT or Apache-2.0;
it does not license unrelated SHA-256 candidate code.

## Paper artifacts and historical results

The [38-step SHA-256 preprint](https://eprint.iacr.org/2026/2913) provides a useful
example outside leaderboard ingestion: a standard-IV two-block collision and
separate reported search, preprocessing, table-memory and lookup costs. Pin the
paper version and any separately released code/witness artifacts. Its ePrint
license applies to that publication, not automatically to every external code
archive. This result is an input to a witness/adapter queue, not proof that our
fixed 55-byte domain is solved at 38 rounds.

## What an adapter must retain

Retain `project`, benchmark/track/submission/evaluation IDs, immutable source
commit, event date, value, direction, unit, metric scale, evidence kind, review
state, target/cost/evaluator cohort, raw metric components, source URLs, artifact
hashes, attribution and licensing evidence. Use the exact API field that records
the authoritative human decision; a stale summary flag is not an override.
Missing data blocks the affected comparison or code import, rather than becoming
a zero cost, an invented license, or a successful validation.

The transfer layer accepts pinned artifact entries under `details.artifacts`
with `kind` equal to `solver-source`, `algorithm-source`, or `circuit-source`, an
HTTPS `url`, and a SHA-256 digest. It queues review and preserves their license
metadata. Downloading, building or promoting such a candidate is a separate
reviewed action. That separation lets external progress update the observatory
immediately while local measured claims remain reproducible.
