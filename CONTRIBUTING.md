# Contributing

Contribute to the observatory, an upstream-to-local transfer, or the execution lab. Humans and coding agents use the same standard: attributed evidence, precise tasks, reviewable code and reproducible comparisons.

## Observatory and transfer contributions

Follow the [refresh guide](docs/OBSERVATORY.md) and [transfer policy](docs/TRANSFER_POLICY.md). Adapter PRs include primary-source contracts and fixtures for identity, revisions, incomplete fetches and evidence classification. Scenario PRs state units, budget, cohort and sensitivity assumptions; keep exploratory and human-accepted views distinct. Run `python -m observatory check` after regeneration. Imported code needs an immutable source, per-file license/NOTICE, adapter explanation and its own fresh verified benchmark report. The scheduled metadata refresh cannot authorize code imports or local leaderboard promotion.

## Solver PR checklist

1. Add `submissions/<name>/` with code, build instructions, a manifest and a short algorithm note. Start from `examples/solver_template.py` and `examples/submission.json`.
2. Choose exact tracks, parameter cells, wall/work/memory limits and reference comparators before running. Keep the same saved suite for comparisons.
3. Record source commit, dependencies, language/toolchain, CPU/GPU, threads, memory, and offline preprocessing/training/search. Record total compute separately from online latency and state any reuse/amortization assumption.
4. Run every case in each claimed cell, retaining failures. Include raw result JSON and replayable witnesses. Do not commit huge tables or unrelated generated data; document checksums and a rebuild recipe.
5. Run the reference tests and `btcbench replay`. Explain whether the improvement is mathematical, an engineering optimization, extra parallel hardware, or a mixture.
6. Open a PR using the template. The maintainer freezes the code, inspects it, generates a fresh suite, and runs baseline and candidate together before accepting a leaderboard improvement.

Public submitted timings and counters start as **unreviewed**. Correct witnesses alone do not authenticate runtime, hardware, preprocessing, or search history. The renderer does not turn an author-edited report into a certified performance claim. A changed harness fingerprint starts a new comparison cohort.

## Contributions from autonomous campaigns

Use [program.md](program.md) and the [research guide](docs/AUTORESEARCH.md) for the implemented edit/evaluate/confirm loop. Campaign v1 freezes one Python file with standard-library and pinned `btcbench` imports; other languages and dependency stacks use the general stdio submission path above. Keep solver changes separate from changes to the benchmark.

Include the **complete campaign archive**, not only the accepted candidate: configuration, initial baseline, fixed development suite, every candidate snapshot, `journal.jsonl`, and all trial suites, paired reports, order records, partial evidence and decisions. Include the generated report as an index. Small archives can accompany the PR; for large artifacts provide a stable download, content checksum and source revision. Do not publish credentials or unrelated local files.

Disclose the cumulative number of proposals, rejected/duplicate/interrupted trials, elapsed compute, model/provider usage or cost where applicable, offline search/training, preprocessing and memory. Distinguish the effort spent discovering an algorithm from its per-instance solve cost. Additional JSON proposer adapters are welcome as separately documented tools; an optional Codex CLI adapter is supplied, while model configuration remains external and no distributed research service is built in.

Campaign promotion is an adaptive local selection decision. Before a stronger performance claim, freeze the selected source and a final evaluation plan: exact cells, sample counts, comparators, resource limits, metrics and stopping rule. Generate new cases after that freeze and rerun candidate and baselines together. Do not tune against those final results and continue calling them untouched holdouts. Independent maintainer evaluation remains necessary for public ranking; the local bootstrap guard is not a calibrated discovery test.

An unsuccessful campaign is a useful contribution when its hypotheses, exact assumptions, budgets and outcomes are clear. Attribute existing algorithms and nearby challenge projects using [the prior-art survey](docs/PRIOR_ART_CRYPTO.md). The included Jacobian BSGS example should be described as engineering of an existing square-root method.

## Adding a problem family

Supply a mathematical definition, distribution, parameters, independent verifier, cheap positive and negative controls, a meaningful generic baseline, a difficulty ladder, and source references. Explain how it relates to production Bitcoin and precisely what the benchmark weakens. Include adversarial/malformed input tests and avoid public seeds that reconstruct answers. Changing a distribution or verifier requires a versioned specification change.

## Running unknown submissions

The Python runner starts subprocesses, strips inherited environment variables to a small allowlist, kills timed-out process groups, bounds output, and applies Linux address-space/CPU/file-size limits. These controls improve experiment reliability; they do not prevent filesystem access, network use, or hostile code execution.

The automatic research proposer is explicitly trusted and inherits its normal environment so it can use configured model credentials. Review that adapter separately. Solver import checks and campaign fingerprints do not turn either process into a sandbox.

Use a disposable machine/container without secrets. A typical container invocation after reviewing and building a submission is:

```bash
python -m btcbench run --suite local-results/fresh-suite.json \
  --solver-command "docker run --rm -i --network none --read-only --cap-drop ALL --security-opt no-new-privileges --pids-limit 64 --cpus 1 --memory 512m --tmpfs /tmp:rw,noexec,nosuid,size=64m btcbench-example" \
  --solver-name reviewed-example --track ecdlp-interval \
  --output local-results/candidate.json
```

Build with `docker build -f Dockerfile.solver -t btcbench-example .` for the included protocol template. It is intentionally unsolved until replaced by a real implementation. Use immutable image digests for a formal comparison. Do not mount home directories, source credentials, host sockets, or the evaluator’s result directory into the solver. Network availability, containers and GPU access are evaluator responsibilities; the CLI does not claim to enforce a hostile-code boundary.

## CI and leaderboard maintenance

PR CI runs tests, generates fresh smoke cases, executes repository reference baselines, and replays committed witnesses. It runs on ephemeral hosted runners with read-only permissions and no stored credentials. A PR can change code and tests, so its own CI success is not a trusted scoring verdict.

The manual baseline workflow evaluates the chosen repository revision and uploads its reports for review. It never checks out and executes an arbitrary PR inside `pull_request_target`, and no workflow automatically grants a leaderboard entry based on submitter-provided timing.

After a reviewed evaluation, commit the complete raw reports and regenerate `LEADERBOARD.md`. Keep the prior run if useful, but do not mix differing suites, machine metadata, source fingerprints or limits into one rank. In a manuscript, include uncertainty and failure rates; the tiny initial trials establish functionality, not a statistically settled asymptotic advantage.
