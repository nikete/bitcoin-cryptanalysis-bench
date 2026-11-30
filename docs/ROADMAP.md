# Observatory and execution-lab roadmap

The primary role is to aggregate existing research communities and turn compatible improvements into reproducible experiments. The [observatory](../OBSERVATORY.md), eight local tracks and autoresearch controller are executable; local outcomes are recorded in [RESEARCH_RESULTS.md](../RESEARCH_RESULTS.md).

## Implemented

- Public Yukon-source ingestion for ECDSA.Fail, CurveSmash and HashSmash, preserving revisions, evidence tiers and evaluator/cost cohorts.
- Configured conditional rate/acceleration/jerk scenarios, window sensitivity, bootstrap diagnostics, offline rebuilding and scheduled metadata refresh.
- Attributed derived metrics and transfer opportunities, with reviewed code imports and independently verified local promotion kept separate.
- Eight classical problem tracks with exact definitions, difficulty ladders, reference solvers and independent witness verification.
- A general JSON stdio solver interface and a leaderboard grouped by compatible task, suite, limits and execution cohort.
- `research init/evaluate/status/auto/report`: one-track campaigns, frozen single-file Python candidates, paired development screening, fresh confirmation and recorded promotion decisions.
- Source/configuration/harness checks, source-repeat detection, retained unsuccessful and interrupted trials, JSONL/TSV history, current-incumbent lookup and bounded external JSON proposers.
- A coding-agent [playbook](../program.md), a baseline solver, an included [Jacobian BSGS candidate](../research/candidates/README.md), a static proposal adapter and an optional [Codex CLI adapter](../examples/propose_codex.py).

These are local experimental tools. Promotion does not independently attest timing or publish an official result. The current bootstrap screen is exploratory; larger-sample and final evaluation remain separate research work. The Codex adapter is protocol-tested with a fake executable; a live paid model run has not been performed.

## Research-loop extensions — proposed

| Extension | Current boundary |
| --- | --- |
| Population/archive search and island strategies | One accepted incumbent per campaign; independent directories support parallel local work |
| Distributed work claims, shared hypotheses and negative-result exchange | No coordination server or shared campaign scheduler |
| Additional coding-agent integrations | Generic JSON interface, static example and optional Codex CLI adapter supplied; other integrations remain external |
| Further source adapters and hosted benchmark registration | Read-only upstream ingestion is implemented; additional providers and publishing our benchmark into another hosted service need separate adapters and authorization |
| Independent public evaluation and automatic leaderboard promotion | Maintainer review and reruns required; no submitter-triggered trusted promotion service |
| Multi-file/native/GPU campaign candidates | Research v1 freezes one Python file plus pinned reference imports; general benchmark submissions already support other implementations |

See [source contracts](OBSERVATORY_SOURCES.md), [transfer policy](TRANSFER_POLICY.md), [cryptanalysis prior art](PRIOR_ART_CRYPTO.md) and [autoresearch lineage](AUTORESEARCH_LINEAGE.md). Next priorities are pinned upstream candidate artifacts, independent revalidation, additional full-SHA256d evidence feeds and versioned arbitrary-message/quantum-component tracks.

## First solver contributions

| Priority | Contribution | Why it helps | Required comparison |
|---|---|---|---|
| 1 | Pollard kangaroo on secp256k1 intervals | Gives a low-memory square-root baseline | BSGS at equal success, total operations, memory and setup |
| 1 | Distinguished-point rho / negation map / GLV | Tests constants, parallel walks and secp-specific structure | Plain rho and BSGS, including restarts and setup |
| 1 | SAT/SMT or algebraic models for exact reduced SHA256d | Creates a path for structural algorithmic gains | Same IV, message domain, rounds, output bits, budget and model-building cost |
| 1 | Low-memory collision search | Makes birthday memory/time tradeoffs visible | Stored-table birthday search with peak memory measured |
| 2 | Native/CUDA implementations of reference algorithms | Establishes strong engineering baselines | Same algorithms and cost units; separate hardware throughput from cryptanalysis |
| 2 | Learned heuristics for constraint/search ordering | Tests AI-assisted improvements without assuming success | Fresh instances and sizes; include training, failed experiments and inference costs |

## Additional problem families

| Family | Proposed easier instances | Extra definition or verifier needed |
|---|---|---|
| Multi-signature nonce leakage / Hidden Number Problem | Number of signatures, known bits, leakage noise | Precise leakage distribution and signatures; independent key verification |
| BIP340/Schnorr signer failures and forgery experiments | Synthetic nonce failures or explicit challenge-hash reductions | Exact tagged hashing and signing semantics; distinguish DLP from forgery |
| Multi-target discrete logarithms | Number of keys versus amortized preprocessing | Charge shared setup once and report per-target success/cost separately |
| Multi-block reduced SHA256d collisions | Variable-length one/two-block domains and round ladder | Standard padding, message-length policy and reference vectors matching papers |
| Fixed-IV versus free-start compression experiments | Separate chosen-IV permission and block count | Separate tracks; do not rank as attacks on the padded full hash |
| Differential characteristics / distinguishers | Rounds and sample budgets | Pre-registered statistic, held-out samples, null model, multiple-testing correction |
| Mining structure and midstates | Explicit variable header fields and amortized fixed prefix | Honest midstate/preprocessing accounting and header constraints |
| Second-preimage and chosen-prefix structure | Explicit lengths and prefix constraints | Separate domain and success predicate; generic baselines |
| Quantum algorithm resource estimates | Small verified circuits and scaling | Logical vs physical qubits, gates, depth and error-correction assumptions; estimates stay separate from executed attacks |
| Consensus/implementation cryptographic edge cases | Local synthetic signatures and parsing inputs | Consensus fixtures and differential validation, separate from primitive hardness |

## Evaluation infrastructure

Add independently operated final evaluation, immutable solver-image provenance, externally measured peak memory/CPU/GPU, uncertainty analysis across larger samples, and reviewed result provenance. The local controller already freezes candidate source, excludes prior campaign cases from fresh confirmation, and checks hardware/Python cohort identity. It supplies local measurements and witness replay, not remote attestation.

The present toy-curve ladder stops at 20 order bits because exact cardinality counting is deliberately simple and auditable. Larger fields should use independently checkable order certificates and preserve the structural classification, rather than selecting accidental smooth-order or anomalous groups.

Extend the nonce/template domain for harder PoW experiments explicitly: a fixed uint32 nonce domain can contain no solutions when the target is small. A change of domain is a benchmark version change, not a solver optimization.
