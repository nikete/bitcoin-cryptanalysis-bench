# Autoresearch lineage and design choices

Research snapshot: 2026-11-30. This note compares primary repositories and their current instructions; it does not claim that their reported optimization results were independently reproduced here. The project-specific research commands and their documented limitations are authoritative for what this repository actually implements.

## The closest reusable designs

The useful common pattern is a proposal, a frozen evaluator, a measured trial, and a persistent decision. There are several implementations already. None of the systems below supplies this project's Bitcoin-specific challenge definitions and independent witness verification.

| System | Relationship | What the repository supplies | Useful adaptation here |
| --- | --- | --- | --- |
| [karpathy/autoresearch](https://github.com/karpathy/autoresearch) | Original reference | A small training workload, fixed evaluation in `prepare.py`, one editable `train.py`, and a `program.md` playbook for an external coding agent. Five-minute training runs optimize validation bits per byte. The agent records experiments and keeps or reverses commits. | One narrow edit surface, an explicit objective, a baseline first, and a readable research playbook. |
| [davebcn87/pi-autoresearch](https://github.com/davebcn87/pi-autoresearch) | Explicitly inspired by autoresearch | A Pi extension with executable experiment tools, metric parsing, correctness checks, commit/revert handling, JSONL records, persistent pause/resume, and an iteration cap. Domain instructions are separate from infrastructure. | Put trial bookkeeping and acceptance in code; keep hypotheses and research memory readable to any agent. |
| [RightNow-AI/autokernel](https://github.com/RightNow-AI/autokernel) | Explicit domain adaptation | Kernel benchmarks, reference implementations, profiling and orchestration utilities, plus an agent playbook. An external agent edits `kernel.py`; fixed checks establish correctness before performance matters. | A domain-specific verifier and useful diagnostic feedback matter more than a generic agent framework. |
| [mutable-state-inc/autoresearch-at-home](https://github.com/mutable-state-inc/autoresearch-at-home) | Direct fork of autoresearch | A coordination layer using Ensue: expiring experiment claims, results with full source, shared best candidates, and hypothesis exchange. Local experiments can continue without coordination. | Eventually share work claims, source snapshots and negative results across agents, while preserving independent local campaigns. |
| [algorithmicsuperintelligence/openevolve](https://github.com/algorithmicsuperintelligence/openevolve) | Related AlphaEvolve implementation; not an autoresearch descendant | An executable LLM-driven evolution runner: candidate programs, user-supplied evaluators, MAP-Elites archives, island populations, migration, and feedback from evaluation artifacts. | Keep an archive of different successful approaches; add population search only when a single incumbent demonstrably limits exploration. |

### Instructions versus an executable loop

Original autoresearch's [program](https://github.com/karpathy/autoresearch/blob/master/program.md) tells the coding agent to edit, commit, run, interpret output, log, and revert. Its training budget excludes startup and compilation. The repository is a small research environment; it relies on the surrounding agent to carry out that control flow.

Pi's current [extension entry point](https://github.com/davebcn87/pi-autoresearch/blob/main/extensions/pi-autoresearch/index.ts) registers experiment tools and continuation behavior. Its [README](https://github.com/davebcn87/pi-autoresearch#how-it-works) describes durable session files, checks that block acceptance, and bounded iteration. This is the closest template for turning a playbook into a resumable execution system.

AutoKernel has real evaluation and scheduling utilities, but its [program](https://github.com/RightNow-AI/autokernel/blob/main/program.md) still directs the external agent to interpret results and perform keep/revert actions. It uses a one-percent gain rule to avoid small timing changes. Its multi-kernel prioritization is specific to improving total model latency, so it should not become a universal score across cryptographic tasks.

OpenEvolve exposes a [CLI and Python API](https://github.com/algorithmicsuperintelligence/openevolve#quick-start) that run a finite number of evolutionary iterations. Its [configuration](https://github.com/algorithmicsuperintelligence/openevolve/blob/main/configs/default_config.yaml) includes staged evaluation and population settings. This is a ready-made alternative proposer/search engine around a separately trusted benchmark, rather than a reason to duplicate its entire framework here.

## Minimal architecture for this benchmark

These are design recommendations, including extensions beyond the surveyed systems. A first version should have one incumbent and a bounded campaign. Multiple agents can run separate campaigns and exchange source through ordinary contributions.

1. **Freeze the task before searching.** A campaign fixes the exact track, parameter cells, budgets, ranking rule, environment, generator and verifier revisions. An agent edits a candidate solver only. A faster score obtained by changing the curve, message domain, hash rounds, leakage model, or timeout is a different experiment.

2. **Make the proposal interface replaceable.** Accept a source file and a short hypothesis from a human, a coding agent, a command-line proposer, or an evolutionary framework. The proposer receives the incumbent, campaign specification, and bounded feedback from previous attempts. It cannot award its own score. There should be a useful local workflow without an API account or orchestration service.

3. **Snapshot before evaluation.** Preserve exact candidate bytes and their digest before creating fresh cases. Store each candidate, raw evaluation, parent digest, hypothesis and outcome in its own experiment directory. Promote an incumbent pointer when accepted. Rejected and crashed experiments remain inspectable, and resuming cannot silently lose them. Avoid implementing reversibility as a destructive reset of a user's working tree.

4. **Separate screening from promotion.** Public development cases support cheap iteration. Freeze a promising candidate, generate fresh challenges, and rerun both candidate and incumbent on the identical suite under the same limits. Alternate execution order where possible to reduce ordering effects. Verify every witness independently. Retain all failures and account for setup, restarts and preprocessing.

5. **Make uncertainty explicit.** A minimum effect threshold is a practical gate, not a significance test. Repeated timing measurements should compare the same implementations on paired cases. Differences among unrelated proposals combine algorithm changes with measurement variation and cannot isolate a noise floor. Pi's advisory gain/MAD indicator is useful inspiration for visibility, but should not be presented here as calibrated statistical confidence. Small evaluation batches justify local search decisions; they do not establish an attack's expected complexity.

6. **Bound the complete campaign.** Specify the maximum number of proposals, per-proposer timeout, per-solver timeout and available evaluation effort. Preserve a stopped state and make resume explicit. Charge compilation and setup somewhere visible even if the primary solver metric excludes them. If an external model supplies proposals, distinguish its cost from measured solver computation; an iteration cap alone does not establish a dollar cap.

7. **Return actionable feedback.** Include verified successes, failures, timeouts, invalid-witness reasons, per-cell timing, declared work counters, source hashes and acceptance reasons. Keep a short record of the hypothesis, observation and next idea. Never overwrite the raw evidence with an agent's narrative. A compact journal is enough to resume after context loss.

8. **Separate local acceptance from a public result.** A campaign's incumbent is an experimental artifact. A leaderboard contribution needs reproducible code and reports, and stronger claims need independent reruns on new cases. A locally generated report is not third-party attestation. Acceptance should retain the benchmark's distinction between implementation speed, algorithmic work and cryptanalytic significance.

## Holdouts, diversity and collaboration

Fresh evaluation cases should become development evidence after use. Once the agent sees their feedback, they are no longer untouched holdouts. For a publication claim, freeze the selected solver and use a separate final evaluation; record the search budget and selection history. Adjacent sizes and round counts should be reported as separate cells so that a narrow shortcut remains visible. An acceptance policy can protect selected cells from regressions without hiding them in an aggregate score.

For greater exploration, first retain a small archive keyed by source digest and annotated with algorithm family, supported cells, memory requirements and limitations. A low-memory method or a method that improves only at larger sizes may deserve preservation even when it loses the current wall-time contest. Independent branches can propose from that archive. These are simpler initial steps than islands, embeddings, learned selection, or a distributed database.

For many contributors, autoresearch-at-home's [coordination design](https://github.com/mutable-state-inc/autoresearch-at-home#how-collaboration-works) suggests a useful later extension: expiring claims on hypotheses and exact task cells, plus full-source result sharing. Claims should prevent wasted work, not create ownership over an algorithm. Shared reports need independent verification before promotion. Remote participants should receive synthetic challenges and public specifications, while evaluation credentials and authoritative scoring stay outside their execution environment.

## What this changes for cryptanalysis

The research loop should make it easy to test a structural idea against a strong baseline at several deliberately small sizes. It must preserve the distinctions already defined in [METHODOLOGY.md](METHODOLOGY.md): a full-output reduced-round collision differs from a truncated-output birthday collision; a restricted scalar interval differs from unrestricted secp256k1; nonce leakage differs from an ECDLP attack. A mechanism that wins on one of these tasks is valuable evidence at those parameters. Promotion by an autonomous loop does not establish transfer to production Bitcoin.

The practical first release is therefore a small, auditable experiment controller plus a research playbook. A replaceable proposer and durable experiment artifacts leave room to use Pi, OpenEvolve, or future systems without coupling the cryptographic benchmark to any one agent stack.
