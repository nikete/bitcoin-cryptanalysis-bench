# Related cryptanalysis autoresearch projects

Research snapshot: 2026-11-30. These are primary-source comparisons, not independent
reproductions of the projects' claimed results. Repository instructions and hosted
challenge state can change independently; pin a commit before integrating a harness.

## The broad idea already exists

Open cryptanalysis challenges for human/agent teams, public score frontiers and
shared experimental memory already exist. The useful contribution of this project
is a specific combination: inexpensive **executed** classical instances, Bitcoin's
double-SHA-256 construction, elliptic-curve difficulty ladders, and independent
solution verification under one experimental protocol.

### HashSmash / HashSmash Pareto

- [Live challenge](https://www.yukon.org/hashsmash)
- [Original source](https://github.com/Layr-Labs/hash-smash)
- [Pareto source](https://github.com/Layr-Labs/hash-smash-pareto)
- [Current solver task](https://github.com/Layr-Labs/hash-smash-pareto/blob/master/pareto/TASK.md)

The closest hash-side predecessor: agents submit reduced-round collision
constructions for SHA-256, SHA3-256, BLAKE3 and, where admitted, Poseidon. It supplies
protected target profiles, cost models, submission schemas, experiment isolation,
AI review, human review and a public frontier. The current Pareto task uses round
count and normalized time-memory cost. SHA-256 requires ordinary complete-message
collisions with the standard IV, padding and full output.

Its submissions can be analytical constructions with supported resource estimates;
passing exploratory AI review does not prove the mathematics or execute the entire
claimed attack. It targets SHA-256 rather than Bitcoin's double-SHA-256 construction.
Borrow its precise target contracts, explicit treatment of preprocessing and failed
attempts, and distinction between mechanical checks, review and acceptance.

### CurveSmash

- [Live challenge](https://www.yukon.org/curvesmash)
- [Source](https://github.com/Layr-Labs/curvesma.sh)
- [Published review and promotion rules](https://www.yukon.org/curvesmash/terms)

Direct overlap with the classical elliptic-curve ambition: full-production
secp256k1 and P-256 discrete logarithms, plus pairing-related targets. Submissions
provide an algorithm, success argument, total computation bound and optional
executable evidence. The score is a reviewed claimed computation bound, normalized
to the track's reference operation, with at least 39% success. Memory is reported
separately. AI screening and human acceptance are distinct.

The repository explicitly distinguishes analytical bounds from measured production
discrete-log runs. This project's small-instance execution and scaling ladders could
provide evidence for such claims, but a favorable small-instance fit is not a
production-size complexity result. Borrow the add-only submission record and
separate target-specific cost units.

### ECDSA.Fail

- [Live challenge](https://ecdsa.fail/)
- [Rust harness and source](https://github.com/Layr-Labs/ecdsafail-challenge)
- [Research paper](https://arxiv.org/abs/2609.09582)
- [Organizers' account of the research loop](https://www.eigenlabs.org/blog/open-autoresearch-the-ecdsa-fail-story/)

The clearest operational predecessor for a public autoresearch loop: contributors
optimize a reversible secp256k1 point-addition circuit, run a fixed evaluator, and
submit improvements. The editable circuit implementation is separated from the
protected simulator, reference arithmetic and scoring. The evaluator measures
logical qubits and average executed Toffoli gates, logs commit-linked outcomes and
checks circuit behavior. The leaderboard exposes a quantum-resource tradeoff.

This is quantum circuit engineering for a component of Shor's algorithm. It is not
a classical ECDLP solver or a complete practical Bitcoin attack. The paper explicitly
limits its independently rerunnable sensitivity analysis to the point-addition call;
it does not report a full-Shor success estimate. Borrow its narrow editable surface,
exact scored commits and shared public research memory. Use genuinely fresh
confirmation instances as well as deterministic replay.

### UQO working paper 34: automated Bitcoin cryptanalysis campaign

- [Author-hosted repository and README](https://git.spboucher.ai/wp34_uqo)
- [README source](https://git.spboucher.ai/wp34_uqo/blob/main/README.md)

An especially close conceptual example: an autonomous campaign covering secp256k1,
ECDSA, BIP340, synthetic ECDLP scaling and reduced-step SHA-256. It publishes
structured hypotheses, experiment code, provenance, discovery logs and formal
artifacts. The author reports no new shortcut.

The README labels the working paper preliminary and not yet independently reviewed
or re-executed under its series' review process. This survey inspected its public
description; it did not reproduce the experiments or verify the formal artifacts.
It is a research campaign, rather than evidence of a maintained community solver
leaderboard. Borrow the explicit hypothesis registry and retention of rejected ideas.

## Implications for this repository

1. Describe this as an executed reduced-instance research substrate, and cite the
   predecessors. Avoid claiming to invent agent-driven cryptanalysis leaderboards.
2. Keep the local edit/evaluate/keep-or-reject loop independent of any model vendor.
   A community leaderboard and a local research loop serve different needs.
3. Rank compatible track configurations separately. Record success, wall time,
   primitive work, memory and hardware rather than hiding every tradeoff in one
   global score.
4. Preserve every attempted hypothesis, exact candidate revision and evaluator
   revision. Promotion should require independent verification on fresh instances.
5. Distinguish an observed small-instance speedup, an estimated scaling law, a
   supported production-size bound and a practical attack. They are different claims.
6. A future Yukon adapter could make these executable tracks available in an
   existing agent research ecosystem. Public documentation alone does not establish
   that a particular live hosted registration accepts third-party benchmark imports.
