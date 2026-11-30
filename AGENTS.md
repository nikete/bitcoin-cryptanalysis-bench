# Agent contribution instructions

The repository is a complementary cryptanalysis observatory and execution lab. Aggregate upstream progress with attribution and exact evidence scope, then test transferable algorithms on reduced Bitcoin-related problems. Every local solution must survive the unchanged reference verifier.

## Observatory work

Read `docs/OBSERVATORY.md`, `docs/OBSERVATORY_SOURCES.md` and `docs/TRANSFER_POLICY.md`. Use `python -m observatory refresh` for public metadata, `build` for offline regeneration, and `check` for deterministic verification. Preserve submission/evaluation identities, evidence tiers, cost units, revisions and withdrawals. Fetch time is not progress. Never execute upstream code during sync, merge incompatible cohorts, or promote imported scores onto the local leaderboard. Changes to source adapters, thresholds or forecast policy need review and relevant tests; generated reports follow those inputs. Keep all three continuation scenarios and explicit fallback assumptions.

## Working procedure

1. Read README.md, CONTRIBUTING.md, docs/PROTOCOL.md and docs/METHODOLOGY.md. For iterative research, follow `program.md` and `docs/AUTORESEARCH.md`.
2. Select one track and exact parameter cells. Establish the reference baseline first.
3. Put a new solver in `submissions/<name>/`; implement the one-request/one-response JSON stdio protocol. Any programming language is acceptable.
4. Work on public development cases. Preserve the candidate source commit before requesting fresh evaluation.
5. Report all attempts, timeouts, invalid outputs and failures, not just a best run. Disclose offline search, training, preprocessing, tables, external services, and memory.
6. Include an algorithm note explaining the mechanism, complexity hypothesis, assumptions, and what is weakened. Compare adjacent sizes and strongest applicable baselines.
7. Run relevant tests and independent witness replay. Submit a PR with code, source provenance, commands, raw report and limitations.

## Autonomous campaigns

Use `research init`, `evaluate`, `status`, `auto` and `report` for the implemented local loop. Fix one track, a parameter ladder, process limits and an explicit research allowance. Default development/confirmation counts are five/ten cases per cell. `auto` accepts a trusted external JSON proposer and requires both experiment and time caps; direct coding-agent sessions follow the same bounded procedure in `program.md`.

- Campaign v1 edits one Python candidate using only the standard library and frozen `btcbench` imports. The general benchmark submission path supports other languages and dependencies.
- Begin each proposal from the path returned by `research status` as `incumbent_path`. After rejection, restore only the editable candidate from that snapshot. Never reset the user's Git working tree or treat a rejected working file as the incumbent.
- Leave generator, verifier, scoring, configuration, saved suites and journal untouched. The controller freezes source, reruns paired comparisons and owns promotion decisions. Source-hash and import checks support reproducibility; they are not a security sandbox.
- Keep rejected, duplicate, interrupted and aborted trials. Do not retry byte-identical source or make cosmetic edits to seek a lucky timing. Read recent hypotheses and failures before selecting the next experiment.
- Use separate campaign directories for parallel agents; a campaign permits one controller at a time. There is no built-in population coordinator or automatic public leaderboard promotion.
- Include the complete campaign archive and cumulative search costs in a contribution. Local fresh confirmation becomes development evidence after inspection; stronger claims need a frozen final evaluation plan and additional fresh cases.

Read `docs/PRIOR_ART_CRYPTO.md` and `docs/AUTORESEARCH_LINEAGE.md` before claiming novelty. The included Jacobian BSGS candidate is an arithmetic engineering improvement to a known algorithm.

## Benchmark integrity

- Solver PRs do not change the reference verifier, challenge distributions, difficulty labels or scoring. Propose those changes in a separate benchmark PR with a version/migration plan.
- Do not hardcode answers to public instances, reverse known generation fixtures, omit failed trials, or present an existing generic method as a new cryptanalytic break.
- Fresh public cases contain no secret-generation seed. Solver random seeds may be derived from public input; this is different from revealing the witness seed.
- White-box algorithms are allowed. Helpers are optional. Report custom arithmetic/constraint work honestly; a call counter is not a proof of computation.
- Test malformed witnesses and parameter boundaries whenever changing verification code. New curves need exact/certified group order and clear structural classification.
- Keep collision, preimage, second-preimage, threshold-search, signer-leakage and DLP claims distinct.
- Distinguish standard-IV hash attacks from free-start compression attacks, and measured witnesses from complexity estimates.
- Never interpret truncating the inner hash as a valid instance of this benchmark’s SHA-256d definition.

## Execution

Use `python -m unittest discover -s tests -v`. No runtime dependencies are required for the reference implementation. Never execute unknown contributor code with local credentials, privileged workflows, a mounted Docker socket, or production data. Maintainer evaluation keeps the trusted verifier outside a disposable execution environment.

Synthetic instances only. Do not replace a challenge with an external wallet, a live mining job, or a third party’s key.

## Good first contributions

Pollard kangaroo for real-curve intervals; low-memory birthday search; GLV/negation-map baselines with complete accounting; SAT/SMT models of the exact reduced double hash; stronger independent cryptographic test vectors; independent final evaluation and larger-sample uncertainty analysis.
