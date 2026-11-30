# Bitcoin Cryptanalysis Bench

**An open ladder of small cryptanalysis problems that humans and coding agents can improve, verify, and compare.**

The aim is to detect algorithmic progress before production-size attacks become feasible. The repository provides exact problem definitions, fresh synthetic instances, reference algorithms, independent witness verification, a failure-aware [leaderboard](LEADERBOARD.md), and an **autoresearch loop** that freezes candidates, measures them, confirms promising changes on fresh cases, and keeps or discards them with a complete history.

The initial results establish baselines and deliberately weak positive controls. **They do not demonstrate an attack on deployed Bitcoin.** Each result states what was weakened; no aggregate “Bitcoin broken” score is produced.

## Run an autoresearch experiment

Python 3.11 or newer; no runtime dependencies or API keys. Research campaigns currently require Linux/macOS. From this repository:

```bash
python -m btcbench research init \
  --directory .research/demo --candidate research/solver.py \
  --track ecdlp-interval --bits 16 20 24 \
  --repeats 5 --confirmation-repeats 10

python -m btcbench research evaluate \
  --directory .research/demo \
  --candidate research/candidates/jacobian_bsgs.py \
  --hypothesis "Jacobian coordinates and batch inversion reduce BSGS arithmetic cost"

python -m btcbench research status --directory .research/demo
python -m btcbench research report \
  --directory .research/demo --output local-results/research.md
```

The included [candidate](research/candidates/README.md) is a known arithmetic improvement to ordinary baby-step giant-step. It tests the research machinery and engineering gains; its square-root algorithmic complexity is unchanged. See [measured campaign results](RESEARCH_RESULTS.md).

The controller reruns incumbent and candidate in paired AB/BA order, screens each difficulty cell, and confirms promising candidates on new instances. Rejected, duplicate, interrupted and aborted trials remain visible. `status` identifies the accepted source through `incumbent_path`; the editable solver may still contain a rejected proposal. Local promotion is an exploratory decision, with independent verification of witnesses; it is not a public leaderboard acceptance.

**For a coding agent, start with [program.md](program.md).** It supplies the bounded hypothesis/edit/evaluate loop and research-memory rules. If your installed Codex CLI is already authenticated, the optional adapter can propose candidates automatically:

```bash
python -m btcbench research auto \
  --directory .research/demo \
  --proposer-command "python examples/propose_codex.py" \
  --max-experiments 10 --max-seconds 3600
```

The [Codex adapter](examples/propose_codex.py) uses read-only, ephemeral execution and the user's existing model configuration; optional `--model` and `--profile` select overrides. Its protocol is tested with a fake executable; a live paid model run has not been performed. Existing CLI authentication and any model usage costs are the operator's responsibility.

Any other agent can use the [JSON contract](docs/AUTORESEARCH.md#run-a-proposer-automatically); [the static adapter](examples/propose_candidate.py) demonstrates returning a source file. The controller has no mandatory model dependency. Campaign v1 freezes one Python file using only the standard library and `btcbench`; the general benchmark accepts solvers in any language. Full details: [autonomous research guide](docs/AUTORESEARCH.md).

## Run reference benchmarks

```bash
python -m unittest discover -s tests -v
python -m btcbench suite --preset smoke --repeats 3 --output local-results/suite.json
python -m btcbench run --suite local-results/suite.json --output local-results/baselines.json
python -m btcbench leaderboard local-results/baselines.json --output local-results/LEADERBOARD.md
```

Optional installation: `python -m pip install -e .` supplies the `btcbench` command. All commands also work as `python -m btcbench` without installation.

To check the committed results without running any solver:

```bash
python -m btcbench replay results/baselines.json results/structural-baseline.json results/structural-control.json
```

## What is benchmarked

| Track | What the solver must produce | Difficulty ladder | What a gain would establish |
|---|---|---|---|
| `ecdlp-toy` | Scalar `x` with `xG = Q` | Prime-order `y² = x³ + 7` groups, 8–20 order bits | Performance on explicitly small fields/groups |
| `ecdlp-interval` | Scalar in a stated interval on real secp256k1 | 1–64 unknown scalar bits | Interval-DLP progress with production curve arithmetic |
| `ecdsa-nonce-leak` | Full private key from a synthetic signature with leaked high nonce bits | 1–64 unknown low nonce bits | Progress against the stated nonce leakage model |
| `ecdsa-nonce-reuse` | Full private key from two synthetic signatures reusing a nonce | Full-size arithmetic; positive control | Correct handling of a known signer failure |
| `sha256d-preimage` | Payload matching a target digest prefix | 1–256 final-output bits; independent inner/outer round counts | Preimage search under the exact stated distribution |
| `sha256d-second-preimage` | Different payload matching a given payload’s digest prefix | Same independent axes | Second-preimage search, with equality rejected |
| `sha256d-collision` | Two distinct payloads with equal digest prefixes | Same independent axes | Collision search, separately from target search |
| `sha256d-pow` | Nonce for a synthetic 80-byte header below a target | 1–256 target-difficulty bits; independent rounds | Threshold search in the stated fixed-template nonce domain |

Reference solvers: exhaustive search, baby-step giant-step, Pollard rho (whole toy groups), nonce-reuse algebra, sequential hash search, and birthday collision search. A separate [early-round structural solver](examples/early_round_collision.py) illustrates a genuine but deliberately trivial reduced-round collision.

### Two different ways to make things easier

**Keep the primitive, shrink the search problem.** The interval-DLP track uses the actual secp256k1 parameters. Full-round hash tracks retain SHA-256 and all 256 intermediate bits; shorter final comparisons or easier PoW targets make experiments inexpensive.

**Weaken the primitive explicitly.** Toy curves change the field/group. Reduced-round SHA-256 keeps its standard IV, padding, constants, message schedule, and feed-forward, but executes only the first `r` steps in each compression. Inner and outer reductions are separate dimensions. These variants are not full SHA-256.

In every SHA-256d track, the outer hash receives **all 32 bytes of the inner digest**. Output truncation happens only after the outer hash. A full inner collision does survive a full outer hash; an inner collision on only a prefix need not. The reference implementation and tests enforce this distinction.

Bitcoin uses secp256k1 for both ECDSA and BIP340 Schnorr signatures; this initial suite measures the underlying DLP and selected ECDSA failure models. It does **not** yet implement Schnorr-forgery, multisignature, network-consensus, wallet, or quantum-resource benchmarks. See [references](docs/REFERENCES.md) and [roadmap](docs/ROADMAP.md).

## Current leaderboard

[**Open the leaderboard →**](LEADERBOARD.md)

Raw public instances, witnesses, operation counters, timing, limits, source fingerprints, and hardware metadata are in [results/](results/). Results are local, unreviewed measurements until independently rerun. A replay proves witness validity, not the authenticity of elapsed time or the absence of omitted work.

Rows compare the same exact parameter cell and saved suite. Ranking uses complete coverage, solutions found, then PAR-2 time: a failed or timed-out trial costs twice its time limit. Missing cases cannot improve a row. Declared operation counts are reported separately; arbitrary white-box solvers can bypass instrumented helper functions, so those counts cannot be treated as enforced work limits.

![Empirical operation scaling](docs/SCALING.svg)

The plot covers observed reference runs only. Small-instance fits are not forecasts of production security. Python timings also include process startup and implementation differences.

## Contribute an algorithm

Any language is welcome. One process receives one JSON request on stdin and emits one JSON response on stdout. Implementations can inspect the complete public mathematics and use internal arithmetic, SAT/SMT, lattice tools, GPU code, or learned models. See [protocol](docs/PROTOCOL.md).

```bash
python -m btcbench run \
  --suite results/starter-suite.json \
  --solver-command "python examples/solver_template.py" \
  --solver-name my-solver \
  --track ecdlp-interval \
  --submission examples/submission.json \
  --output local-results/my-solver.json
```

That template deliberately returns `answer: null` until implemented. It is a starting point, not a competing algorithm. To compare your result, rerun the applicable reference algorithms with the same harness version and settings, then pass both reports to `leaderboard`.

### Give this to a coding agent

> Read program.md and AGENTS.md. Choose one exact track and difficulty ladder, establish a baseline, and run a bounded campaign. Edit the solver only; let the unchanged controller decide promotion. Retain every hypothesis and failure. Submit accepted source, an algorithm note, the full campaign archive, costs and a separately frozen fresh evaluation. Keep claims specific to the measured task and parameters.

Contributions can also add well-specified challenge families, stronger baselines, verifier cross-checks, or reproducible negative results. Changes to the reference specification are reviewed as benchmark changes and require new comparison cohorts.

## Fresh evaluation and execution model

Public training cases are useful for debugging but can be memorized. Maintainers generate fresh instances after freezing a candidate’s source, rerun the candidate and baselines, and publish all attempts. Hidden generation witnesses are discarded; no public deterministic seed reveals a secret scalar or planted preimage. Toy targets are sampled without replacement within a suite.

The subprocess runner enforces a wall timeout and Linux process resource limits. **It is not a security sandbox.** Run unknown submissions in a disposable, secret-free container or VM, with the trusted verifier outside it. The repository includes [container guidance](CONTRIBUTING.md#running-unknown-submissions). CI uses ordinary read-only `pull_request` jobs on hosted runners, never `pull_request_target` execution of a submission.

## Related work

Agent-driven cryptanalysis challenges and public research loops already exist:

| Project | Closest overlap |
| --- | --- |
| [HashSmash / Pareto](https://github.com/Layr-Labs/hash-smash-pareto) | Reduced-round hash collision constructions and a reviewed time-memory frontier |
| [CurveSmash](https://github.com/Layr-Labs/curvesma.sh) | Classical production-curve DLP algorithms ranked by reviewed computation bounds |
| [ECDSA.Fail](https://github.com/Layr-Labs/ecdsafail-challenge) | Executable optimization of reversible secp256k1 point addition for quantum resource estimates |
| [UQO working paper 34](https://git.spboucher.ai/wp34_uqo) | An autonomous Bitcoin cryptanalysis campaign with hypotheses, experiments and reported negative results |

This repository focuses on inexpensive **executed classical SHA-256d and elliptic-curve difficulty ladders**, with concrete witnesses, complete failed-trial accounting and a common local research protocol. See the [primary-source comparison](docs/PRIOR_ART_CRYPTO.md) and [autoresearch lineage](docs/AUTORESEARCH_LINEAGE.md) for scope and limitations. Population search, distributed coordination and integrations with hosted challenge systems remain [proposed work](docs/ROADMAP.md).

## Useful commands

```bash
# A larger ladder; failures at the fixed budget remain part of the result.
python -m btcbench suite --preset scaling --repeats 10 --output local-results/scaling.json

# Full output, reduced inner rounds, full outer hash.
python -m btcbench generate --track sha256d-collision --bits 256 \
  --inner-rounds 4 --outer-rounds 64 --output local-results/challenge.json

# Independently check a witness. Exit code 0 means valid, 1 means invalid.
python -m btcbench verify --challenge local-results/challenge.json --answer local-results/answer.json

# Regenerate the checked-in leaderboard from the checked-in reports.
python -m btcbench leaderboard results/baselines.json \
  results/structural-baseline.json results/structural-control.json --output LEADERBOARD.md
```

The `smoke`, `starter`, and `scaling` presets cover all eight tracks. Custom exact cells use `generate`; a suite is a versioned list of sealed public cases. CLI help is available with `python -m btcbench --help`.

## Design and scope

- [Autonomous research commands](docs/AUTORESEARCH.md) and [coding-agent playbook](program.md)
- [Local research results](RESEARCH_RESULTS.md)
- [Cryptanalysis prior art](docs/PRIOR_ART_CRYPTO.md) and [autoresearch lineage](docs/AUTORESEARCH_LINEAGE.md)
- [Methodology and interpretation](docs/METHODOLOGY.md)
- [Solver protocol and mathematical definitions](docs/PROTOCOL.md)
- [Contribution and review process](CONTRIBUTING.md)
- [Agent instructions](AGENTS.md)
- [Priorities and unimplemented tracks](docs/ROADMAP.md)
- [Primary sources](docs/REFERENCES.md)

MIT licensed. This is research software, not a cryptographic library for protecting keys.
