# Autonomous research campaigns

The research controller runs a bounded **propose → measure → confirm → keep/discard** loop. It handles source snapshots, paired evaluation, acceptance and experiment history. A human or an external coding agent supplies ideas. The reference package needs no model API or network service. Campaign v1 uses POSIX file locks and currently runs on Linux/macOS.

Use [program.md](../program.md) as the coding-agent playbook. [AUTORESEARCH_LINEAGE.md](AUTORESEARCH_LINEAGE.md) explains the relationship to autoresearch, Pi, AutoKernel and OpenEvolve; [PRIOR_ART_CRYPTO.md](PRIOR_ART_CRYPTO.md) covers nearby cryptanalysis work.

## Start a campaign

From the repository root:

```bash
python -m btcbench research init \
  --directory .research/demo \
  --track ecdlp-interval --bits 16 20 24 \
  --repeats 5 --confirmation-repeats 10 \
  --candidate research/solver.py
```

Initialization freezes the starting solver and creates a fixed public development suite. `research/solver.py` starts with the strongest applicable reference method supplied by this repository. It is an editable baseline, not a claim to be the fastest published implementation.

A campaign fixes one track and a ladder of exact parameter cells. Defaults are five development cases and ten fresh confirmation cases per cell, a three-second timeout, a requested budget of 1,000,000 operations and a 1,024 MiB process memory limit. Choose `--repeats`, `--confirmation-repeats`, `--budget`, `--timeout` and `--memory-mb` at initialization; each repeat count must be between 3 and 50. Hash campaigns also fix `--inner-rounds` and `--outer-rounds`, both 64 by default. Read `python -m btcbench research init --help` for all options. Changing task semantics, budgets or acceptance policy requires a new campaign.

Campaign v1 accepts **one Python source file using only the standard library and frozen `btcbench` imports**, at most 256 KiB. Inline helper code in that file; relative and third-party imports are rejected by a static AST check. This reproducibility check is not an import sandbox. The general benchmark's `run --solver-command` interface continues to accept any programming language.

The candidate implements the existing [JSON stdio protocol](PROTOCOL.md): one public challenge and requested work budget in, one answer object out. Diagnostics go to stderr. Do not read local files or external data, use dynamic imports or network calls, or change the generator, verifier, scoring or campaign records.

## Evaluate a hypothesis

Edit `research/solver.py`, then submit it with an explanation:

```bash
python -m btcbench research evaluate \
  --directory .research/demo \
  --candidate research/solver.py \
  --hypothesis "Use a smaller baby-step table and measure the time/memory tradeoff"

python -m btcbench research status --directory .research/demo
```

The controller snapshots the source before measurement. It compares the candidate with the current incumbent on the same development cases, alternating their order within each cell from a randomly chosen first order. A candidate that passes development screening receives a second paired comparison on fresh cases generated after the snapshot. The trusted verifier checks each claimed witness independently.

The trial journal retains rejected candidates, errors, timeouts and aborted evaluations. Byte-identical source already submitted in the campaign is recorded as `duplicate` and skipped, even if its previous trial was rejected or interrupted. Do not add cosmetic changes to obtain another draw of a noisy timing result. Invalid source can fail validation before becoming a trial; automatic proposer failures are separately recorded and stop that invocation.

Acceptance advances the incumbent derived from `journal.jsonl`; it does not erase rejected source or reset the user's Git working tree. `status` returns `incumbent_path` and `incumbent_sha256`. Copy that source into the editable file before starting the next proposal. A rejected file can remain in the editable location, so do not mistake it for the accepted incumbent.

The campaign directory contains `config.json`, `development-suite.json`, `baseline.json`, content-addressed `candidates/`, `journal.jsonl`, and per-trial suites, paired reports, order, partial evidence and decisions in `trials/`. `state.json` and `results.tsv` are derived views. Interrupted trials retain partial artifacts and are marked interrupted on the next evaluation or automatic run. Only one controller can own a campaign; use separate directories for parallel agents.

Fresh confirmation excludes all development and prior confirmation case identities from that campaign. If 4,096 generation attempts cannot find a new case for a required slot, the trial aborts instead of recycling cases. Start a larger-instance campaign when a tiny target space becomes too small.

The controller freezes the trusted harness fingerprint and machine/Python cohort at initialization and aborts evaluation if either changes. A change to the evaluator needs its own benchmark review and a new campaign. Source hashes and the chained journal detect alterations; they are not independent attestation or an adversarial security boundary.

## What causes promotion?

Correctness comes first. The default policy compares **per-cell PAR2**, charging a verified success its measured wall time and an unsuccessful run twice the case timeout. It normalizes candidate performance against the paired incumbent and takes a geometric mean across the campaign's same-track cells.

Both development and fresh confirmation must pass the same policy:

- Reject invalid witnesses, crashes or protocol errors. Unsolved cases and timeouts are measured failures, so an incumbent need not solve every case.
- No cell may lose solved cases or increase mean PAR2 beyond `--max-cell-regression`, default 1.05 times the paired incumbent.
- If total solved cases increase, those checks suffice. Otherwise, aggregate speedup must reach `--min-speedup`, default 1.05, and the paired-bootstrap lower endpoint must exceed one.

The bootstrap uses 2,000 deterministic resamples of matched pairs within each cell. Its reported lower endpoint is the fifth percentile, corresponding to the lower endpoint of a nominal central 90% interval. The recorded decision includes the raw cells, aggregate ratio, bootstrap endpoint and reasons. Increased-coverage promotions bypass the minimum-speedup and bootstrap gates but retain both per-cell guards.

This is a local search policy. Five development repeats are a convenient starting point, not a reliable sample size for every algorithm or claim. The bootstrap calculation is a heuristic against obvious noisy promotions; it is not an adaptive p-value, a proof of a speedup, or a correction for trying many ideas. Near-threshold results should motivate more measurements under a newly specified evaluation plan.

Measured wall time and declared operation counts answer different questions. Wall time includes implementation and hardware effects. A solver's reported work counters remain declarations, and `budget` is a cooperative requested work cap; arbitrary white-box code can perform work outside it. The unchanged verifier establishes the mathematical answer, not the accuracy of reported cost counters.

## Run a proposer automatically

A trusted local command can generate proposals through JSON:

```bash
python -m btcbench research auto \
  --directory .research/demo \
  --proposer-command "python my_proposer.py" \
  --max-experiments 10 --max-seconds 3600
```

### Optional Codex CLI adapter

For an installed, already authenticated Codex CLI, use the included adapter:

```bash
python -m btcbench research auto \
  --directory .research/demo \
  --proposer-command "python examples/propose_codex.py" \
  --max-experiments 10 --max-seconds 3600
```

It calls `codex exec --sandbox read-only --ephemeral` with a structured response schema, a temporary final-response file and the request on stdin. The CLI's diagnostics go to stderr; the adapter emits only the validated proposal JSON on stdout. It preserves the user's existing CLI configuration and authentication. Add adapter options `--model MODEL`, `--profile PROFILE` or `--codex-bin PATH` inside `--proposer-command` when needed. `--codex-bin` names one executable, not a shell command.

The CLI stays in the controller's process group so the campaign deadline can terminate it and its descendants. No permission-bypass flags or configuration changes are used. The adapter's protocol, arguments, error handling and clean output are tested with a fake executable. **No live paid model run was performed.** A model-enabled run requires the operator's existing CLI authentication and may incur model charges; the benchmark does not install or authenticate a model client.

The controller remains independent of Codex. Any coding agent can directly follow `program.md`, and any trusted adapter can implement the contract below.

### JSON contract

The proposer receives one JSON object on stdin:

| Field | Contents |
| --- | --- |
| `schema` | `btcbench-proposal-v1` |
| `iteration` | One-based proposal number within this `auto` invocation |
| `config` | Frozen campaign specification and acceptance policy |
| `incumbent_source` | Complete accepted Python source |
| `incumbent_sha256` | Accepted source identity |
| `recent_trials` | Up to 20 completed trials with hypotheses, decisions and feedback |
| `development_suite` | Fixed public cases available for development |
| `instructions` | Task, dependency and integrity constraints |

It returns exactly one JSON object on stdout:

```json
{
  "source": "...complete Python solver source...",
  "hypothesis": "Why this change might improve this campaign's task"
}
```

The `hypothesis` must contain 1–8,192 characters. Send diagnostics to stderr. Commands are parsed into arguments without a shell and run from the repository root. The trusted proposer inherits its normal environment, including any model credentials it needs; solver execution is separate.

The example `examples/propose_candidate.py --candidate PATH --hypothesis TEXT` returns an existing file for an integration smoke test. Returning an unchanged incumbent produces the expected `duplicate` decision. A research adapter can instead generate a new candidate from the request and previous feedback.

The automatic loop stops at its experiment or time allowance. `--proposer-timeout` defaults to 300 seconds and is capped by the remaining allowance. Before starting each solver process, the controller reserves its full configured timeout; it never shortens one side of a pair to fit the deadline. Generation and bookkeeping can run beyond that deadline, so `--max-seconds` is a scheduling limit rather than an exact termination guarantee. Caps apply to each `auto` invocation; record cumulative campaign usage when resuming. They do not establish an API spending cap; a paid-model adapter must enforce and disclose its own usage budget.

Resume from the same campaign directory, inspect status and retain the prior history. Read recent failures before proposing again. Useful research memory states the hypothesis, observation, likely cause, and a distinct next test. Keeping unsuccessful approaches visible prevents agents from repeatedly rediscovering the same dead end.

## Search strategy and reporting

This release supplies a single-incumbent experiment controller, an optional Codex CLI adapter and a static file adapter. Coding agents can directly follow `program.md`; `auto` accepts any adapter implementing the JSON contract. Population search and a distributed coordinator remain future integrations. The source protocol and retained evidence permit those integrations without changing the verifier.

Render the history as Markdown:

```bash
python -m btcbench research report \
  --directory .research/demo --output .research/demo/report.md
```

Omit `--output` to print the report. Status and evaluation commands emit JSON; their shell exit status is not a keep/discard decision, so read the `decision` field. The report labels the evidence as local, adaptive and unreviewed.

## From local search to a contribution

Once an agent sees evaluation feedback, those cases become part of its development evidence. A public result should freeze the selected source and evaluation plan, then use an additional fresh suite. Record the complete search budget and selection history. Report adjacent sizes separately and explain what property the proposed algorithm exploits.

Include code, algorithm note, source provenance, raw reports, failures, memory and preprocessing requirements. Disclose proposal-model usage, offline training/search, tables and any external computation separately from online solve costs. Independent maintainer reruns establish public timing evidence. Neither a local promotion nor a successful witness replay is third-party performance attestation.

Multiple agents can run separate campaign directories and submit reviewable solver contributions. The project does not combine distinct tracks, hash-round settings, leakage assumptions or hardware into a global Bitcoin security score. See [METHODOLOGY.md](METHODOLOGY.md) and [CONTRIBUTING.md](../CONTRIBUTING.md).

## Execution boundary

Use trusted proposers and reviewed solver code locally. Process time and memory limits improve reliability; they do not sandbox arbitrary Python. Unknown public submissions belong on disposable, secret-free workers with the authoritative verifier outside the untrusted environment. Synthetic challenge inputs remain the only targets of these campaigns.
