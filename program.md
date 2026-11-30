# Bitcoin cryptanalysis autoresearch playbook

You are improving a solver for an explicitly reduced cryptographic task. Your output is runnable source, independently verified measurements, and an explanation of the mechanism. Follow the bounded campaign below autonomously until its authorized budget is exhausted or a concrete blocker prevents progress.

## Read and establish the task

Read `README.md`, `AGENTS.md`, `docs/AUTORESEARCH.md`, `docs/PROTOCOL.md` and `docs/METHODOLOGY.md`. Inspect `research/solver.py` and the relevant reference algorithm. The reference methods are starting points; consult and attribute stronger applicable methods when needed.

Use the track, parameter ladder and resource allowance specified for the campaign. Do not mix tasks or redefine success during a run. If there is no existing campaign, a small starting example is:

```bash
python -m btcbench research init \
  --directory .research/demo \
  --track ecdlp-interval --bits 16 20 24 \
  --repeats 5 --confirmation-repeats 10 \
  --candidate research/solver.py
```

Set explicit experiment and elapsed-time budgets before iterating. An initial example allowance is ten proposals and one hour; a task-specific allowance takes precedence. Manual-agent sessions must track their own remaining allowance. `research auto` enforces its configured campaign allowance for command-driven proposers.

For an existing campaign, begin with:

```bash
python -m btcbench research status --directory .research/demo
```

Read its persisted configuration, source at `incumbent_path`, and recent trial feedback. Resume that state; do not reinitialize to hide failed experiments or obtain a more favorable baseline. Only one controller can own a campaign; use separate directories for parallel agents. Campaign v1 currently requires Linux/macOS.

## Editable surface and integrity

Edit the candidate solver file only, normally `research/solver.py`. Campaign v1 requires one complete Python file, at most 256 KiB, using only the standard library and frozen `btcbench` imports. Inline helper code; do not introduce third-party or relative imports. The general benchmark supports other languages through a separate submission path. Write diagnostics to stderr and exactly one protocol answer to stdout. Return `answer: null` when unsolved; do not fabricate witnesses.

Leave the generator, verifier, runner, scoring, acceptance policy, parameter definitions and campaign records unchanged. If you identify a benchmark defect, stop that campaign and describe a separately reviewable fix. Do not silently relax the task to make a solver pass.

Do not hardcode answers from stored cases, reconstruct secret generation fixtures, omit failures, read local files or external data, use dynamic imports or network calls, or use external keys, wallets or mining jobs. All targets are synthetic. Explain preprocessing, lookup tables, custom arithmetic and any work outside the declared operation budget. The import AST guard catches accidental dependency changes; it is not an adversarial sandbox.

## Research loop

1. Read the accepted incumbent and recent failures. Select one concrete hypothesis. Explain the structural reason it could help and the cells where you expect it to work. A variant of a failed idea needs a changed assumption or diagnostic evidence.
2. Begin from the persisted incumbent source. Make a focused change to the editable solver. Keep separate ideas separate enough that the resulting evidence is interpretable.
3. Submit the full candidate:

   ```bash
   python -m btcbench research evaluate \
     --directory .research/demo \
     --candidate research/solver.py \
     --hypothesis "Concrete mechanism, expected benefit and relevant cells"
   ```

4. Read the JSON `decision` and per-cell results; a zero exit code alone does not mean keep. The controller freezes source, pairs development runs, and performs fresh confirmation before promotion. It owns keep/discard decisions. Do not override a rejection by changing reports or thresholds.
5. Record what you learned in the next hypothesis or your session notes. Distinguish invalid answers, unsupported cases, timeouts, reliability regressions, timing noise and useful algorithmic evidence. Preserve the controller's raw records.
6. On keep, use the new incumbent as the next parent. On discard, copy the file identified by `status`'s `incumbent_path` back to the editable solver before the next proposal. Do not reset the repository or remove rejected artifacts. Byte-identical previous source is skipped as `duplicate`, including rejected or interrupted candidates; do not reformat unchanged code to obtain another timing draw. A failed trial is part of the research record.
7. Check the remaining proposal and time allowance. Continue while both remain. On interruption, leave the durable state ready to resume; on budget exhaustion, stop and report.

Tiny correctness checks are useful before an expensive trial. Avoid repeatedly running unrelated checks or spending the campaign on cosmetic changes. If an implementation crashes, make the next repair a recorded attempt rather than concealing the crash.

Fresh confirmation excludes all previously used campaign cases. An abort after repeated unsuccessful fresh-case generation means the chosen target space may be too small; do not disable uniqueness checks. Stop and report the limitation or start an explicitly larger-instance campaign under the remaining research allowance.

## Interpret evidence

Promotion is an adaptive local search decision. Both stages preserve per-cell solved counts and enforce the per-cell PAR2 regression limit. Increased coverage can pass those guards directly; otherwise, the default policy requires 1.05 aggregate speedup and a bootstrap lower endpoint above one. That guard is not a formal discovery test. Fresh confirmation cases become development information after their feedback is inspected. Preserve a final, separately specified fresh evaluation for stronger claims.

Inspect adjacent sizes and all selected cells. Do not extrapolate a toy scaling slope to a production attack. Distinguish a faster implementation from lower algorithmic work, and distinguish ECDLP, interval search, nonce leakage, collisions, preimages, second preimages and threshold search. Reduced rounds and final-output truncation are separate parameters; the inner digest stays full width.

Use secret-free isolated workers for unknown code. Local timeouts and memory limits do not sandbox a solver or proposer. Do not place credentials or external data in candidate source or experiment artifacts.

## Finish with a reviewable result

Report the campaign and accepted source identities, all attempt counts, per-cell observations, known limitations, and the mechanism behind useful changes. Disclose solver preprocessing and total search effort, including model/API usage where applicable. Identify whether evidence is development, fresh local confirmation or independent evaluation.

```bash
python -m btcbench research report \
  --directory .research/demo --output .research/demo/report.md
```

The report is an index into `journal.jsonl`, `trials/` and immutable candidate snapshots. Retain the full evidence alongside it.

A useful negative outcome is a documented hypothesis that failed under a precise budget. A positive contribution includes source, raw reports, an algorithm note and reproducible commands. Propose the solver through the repository's contribution process; local acceptance does not publish or merge it.
