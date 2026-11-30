"""Bounded local research campaigns with fresh paired confirmation.

The controller is executable policy, not an LLM. A coding agent can call
evaluate directly or provide proposals through the documented JSON protocol.
This is an exploratory measurement tool, NOT an adversarial security sandbox.
"""
from __future__ import annotations

import ast
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import random
import shlex
import signal
import subprocess
import sys
import tempfile
import time

from .protocol import ALGORITHMS, SUITE_SCHEMA, canonical, digest, generate, validate_suite
from .runner import audit_results, machine, run_suite, source_digest

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = "btcbench-research-v1"
MAX_SOURCE = 262144
BAD_STATUSES = {"invalid", "error", "protocol-error"}


def _now():
    return datetime.now(timezone.utc).isoformat()


def _read(path):
    return json.loads(Path(path).read_text(), parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))


def _write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = value if isinstance(value, str) else json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n"
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


@contextmanager
def _lock(directory):
    # OS releases POSIX locks when a controller is interrupted. Separate
    # campaign directories are the unit of parallel experimentation.
    try:
        import fcntl
    except ImportError as exc:
        raise ValueError("Research campaigns currently require Linux/macOS (POSIX file locks)") from exc
    with (directory / "campaign.lock").open("a") as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError("Another process owns this campaign; use a different directory") from exc
        try:
            yield
        finally:
            fcntl.flock(stream, fcntl.LOCK_UN)


def _events(directory):
    path = directory / "journal.jsonl"
    if not path.exists():
        return []
    events, previous = [], None
    for line in path.read_text().splitlines():
        event = json.loads(line)
        payload = {k: v for k, v in event.items() if k != "event_sha256"}
        if event.get("previous") != previous or event.get("event_sha256") != digest(payload):
            raise ValueError("Campaign journal integrity check failed")
        previous = event["event_sha256"]
        events.append(event)
    return events


def _append(directory, **event):
    events = _events(directory)
    event = {"at": _now(), **event, "previous": events[-1]["event_sha256"] if events else None}
    event["event_sha256"] = digest(event)
    # Atomic replacement preserves append-only logical history without torn
    # JSONL tails. Journals are intentionally small local files.
    _write(directory / "journal.jsonl", "".join(canonical(e) + "\n" for e in [*events, event]))
    return event


def _snapshot(directory, source):
    raw = source.encode("utf-8")
    if not raw or len(raw) > MAX_SOURCE:
        raise ValueError(f"Candidate must be nonempty Python source, at most {MAX_SOURCE} bytes")
    try:
        tree = ast.parse(source)
        compile(tree, "<candidate>", "exec")
    except SyntaxError as exc:
        raise ValueError(f"Candidate is not valid Python: {exc}") from exc
    # Reproducible v1 candidates are one file + pinned btcbench + stdlib.
    # This catches accidental mutable dependencies; it is NOT an import sandbox.
    allowed = sys.stdlib_module_names | {"btcbench", "__future__"}
    for node in ast.walk(tree):
        names = []
        if isinstance(node, ast.Import):
            names = [entry.name for entry in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                raise ValueError("Candidate must be self-contained; relative imports are unsupported")
            names = [node.module or ""]
        if any(name.split(".")[0] not in allowed for name in names):
            raise ValueError("Campaign v1 permits only stdlib and pinned btcbench imports; vendor helper code into the candidate")
    sha = hashlib.sha256(raw).hexdigest()
    path = directory / "candidates" / (sha + ".py")
    if path.exists() and path.read_bytes() != raw:
        raise ValueError("Frozen candidate was modified")
    if not path.exists():
        _write(path, source)
        path.chmod(0o444)
    return sha


def _candidate(directory, sha):
    if not isinstance(sha, str) or len(sha) != 64 or any(c not in "0123456789abcdef" for c in sha):
        raise ValueError("Invalid candidate identity")
    path = directory / "candidates" / (sha + ".py")
    if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
        raise ValueError("Frozen candidate was modified")
    return path


def _state(directory):
    events = _events(directory)
    if not events or events[0].get("kind") != "initialized":
        raise ValueError("Campaign is not initialized")
    incumbent = events[0]["candidate_sha256"]
    finished = []
    for event in events:
        if event["kind"] == "trial_finished":
            finished.append(event)
            if event["decision"] == "keep":
                incumbent = event["candidate_sha256"]
    starts = [e for e in events if e["kind"] == "trial_started"]
    complete = {e["trial"] for e in finished}
    return {"schema": SCHEMA, "incumbent_sha256": incumbent,
            "incumbent_path": str(directory / "candidates" / (incumbent + ".py")),
            "experiments_started": len(starts), "experiments_finished": len(finished),
            "kept": sum(e["decision"] == "keep" for e in finished),
            "pending": [e["trial"] for e in starts if e["trial"] not in complete],
            "recent": [{k: e[k] for k in ("trial", "decision", "hypothesis", "reason",
                        "candidate_sha256", "development", "confirmation", "elapsed_seconds") if k in e}
                       for e in finished[-20:]]}


def _refresh(directory):
    state = _state(directory)
    _write(directory / "state.json", state)
    rows = ["trial\tcandidate\tdecision\tdevelopment_speedup\tconfirmation_speedup\tseconds\thypothesis\treason"]
    for event in _events(directory):
        if event["kind"] != "trial_finished":
            continue
        fields = [event["trial"], event["candidate_sha256"], event["decision"],
                  (event.get("development") or {}).get("speedup", ""),
                  (event.get("confirmation") or {}).get("speedup", ""),
                  event.get("elapsed_seconds", ""), event["hypothesis"], event["reason"]]
        rows.append("\t".join(str(v).replace("\t", " ").replace("\n", " ") for v in fields))
    _write(directory / "results.tsv", "\n".join(rows) + "\n")
    return state


def _recover(directory):
    state = _state(directory)
    for event in _events(directory):
        if event["kind"] == "trial_started" and event["trial"] in state["pending"]:
            _append(directory, kind="trial_finished", trial=event["trial"],
                    candidate_sha256=event["candidate_sha256"], hypothesis=event["hypothesis"],
                    decision="interrupted", reason="Previous controller ended before a decision; retained partial artifacts; no promotion")
    return _refresh(directory)


def _config(directory, guard=True):
    config = _read(directory / "config.json")
    if config.get("schema") != SCHEMA:
        raise ValueError("Unsupported campaign schema")
    events = _events(directory)
    if not events or digest(config) != events[0]["config_sha256"]:
        raise ValueError("Campaign configuration changed; initialize a new campaign")
    development = _read(directory / "development-suite.json")
    validate_suite(development)
    if development["suite_id"] != config["development_suite_id"]:
        raise ValueError("Development cases changed; initialize a new campaign")
    if guard:
        if source_digest() != config["harness_sha256"]:
            raise ValueError("Trusted harness changed; initialize a new campaign")
        if machine() != config["machine"]:
            raise ValueError("Hardware/Python cohort changed; initialize a new campaign")
    return config


def _suite(config, repeats, excluded=()):
    seen = set(excluded)
    cases = []
    options = config["hash_options"] if config["track"].startswith("sha256d-") else {}
    for bits in config["bits"]:
        for _ in range(repeats):
            for attempt in range(4096):
                case = generate(config["track"], bits, **options)
                if case["case_id"] not in seen:
                    break
            else:
                raise ValueError("Fresh target space exhausted or too small; start a larger-instance campaign")
            seen.add(case["case_id"])
            cases.append(case)
    return {"schema": SUITE_SCHEMA, "name": "research", "created_at": _now(),
            "generation": "Fresh OS entropy after source freeze; previous campaign cases excluded; witnesses discarded",
            "cases": cases, "suite_id": digest(cases)}


def initialize(directory, candidate, track="ecdlp-interval", bits=(16, 20, 24), repeats=5,
               confirmation_repeats=10, timeout=3.0, budget=1000000, memory_mb=1024,
               inner_rounds=64, outer_rounds=64, min_speedup=1.05, max_cell_regression=1.05):
    directory = Path(directory).resolve()
    bits = list(bits)
    if track not in ALGORITHMS or not bits or len(set(bits)) != len(bits) or any(type(b) is not int for b in bits):
        raise ValueError("Choose one known track and distinct integer difficulty bits")
    if track == "ecdsa-nonce-reuse" and len(bits) != 1:
        raise ValueError("Nonce reuse has one full-size control cell; use a single bits value")
    if any(type(n) is not int or not 3 <= n <= 50 for n in (repeats, confirmation_repeats)):
        raise ValueError("Development and confirmation repeats must each be 3..50")
    if type(budget) is not int or budget < 1 or type(memory_mb) is not int or memory_mb < 0:
        raise ValueError("Budget must be positive and memory nonnegative")
    if not math.isfinite(timeout) or timeout <= 0 or any(not math.isfinite(v) or v <= 1 for v in (min_speedup, max_cell_regression)):
        raise ValueError("Timeout must be positive; speedup and regression ratios must exceed 1")
    if directory.exists():
        raise ValueError("Campaign directory already exists; use status/evaluate to resume or choose a new directory")
    source = Path(candidate).read_text()
    directory.parent.mkdir(parents=True, exist_ok=True)
    temporary = Path(tempfile.mkdtemp(prefix=directory.name + ".initializing-", dir=directory.parent))
    config = {"schema": SCHEMA, "created_at": _now(), "track": track, "bits": bits,
              "repeats": repeats, "confirmation_repeats": confirmation_repeats,
              "timeout_seconds": timeout, "budget": budget, "memory_mb": memory_mb,
              "hash_options": {"inner_rounds": inner_rounds, "outer_rounds": outer_rounds},
              "min_speedup": min_speedup, "max_cell_regression": max_cell_regression,
              "bootstrap_samples": 2000, "bootstrap_percentile": 0.05,
              "harness_sha256": source_digest(), "machine": machine(),
              "candidate_dependencies": "One Python source file, this pinned btcbench tree, and this Python standard library",
              "measurement_status": "local-adaptive-unreviewed"}
    sha = _snapshot(temporary, source)
    suite = _suite(config, repeats)
    config["development_suite_id"] = suite["suite_id"]
    _write(temporary / "config.json", config)
    _write(temporary / "development-suite.json", suite)
    report = run_suite(suite, budget=budget, timeout=timeout, memory_mb=memory_mb,
                       command=[sys.executable, str(_candidate(temporary, sha))], solver_name="incumbent",
                       submission={"candidate_sha256": sha, "kind": "research-baseline"}, cwd=ROOT)
    _write(temporary / "baseline.json", report)
    audit_results(report)
    if any(r["status"] in BAD_STATUSES for r in report["records"]):
        raise ValueError(f"Baseline has invalid/error output; inspect {temporary / 'baseline.json'}")
    if source_digest() != config["harness_sha256"]:
        raise ValueError("Harness changed during initialization")
    _candidate(temporary, sha)
    _append(temporary, kind="initialized", candidate_sha256=sha, config_sha256=digest(config),
            baseline_summary=audit_results(report))
    # Publish a completely initialized directory. Interruption preserves the
    # temporary evidence and never exposes a half-initialized campaign.
    os.rename(temporary, directory)
    return _refresh(directory)


def _phase(directory, trial_path, phase, suite, incumbent, candidate, config, deadline=None, progress=None):
    phase_path = trial_path / phase
    _write(phase_path / "suite.json", suite)
    reports = {"incumbent": None, "candidate": None}
    records = {"incumbent": [], "candidate": []}
    order, per_cell = [], {}
    first = random.SystemRandom().randrange(2)
    for case in suite["cases"]:
        key = canonical(case["parameters"])
        index = per_cell.get(key, 0)
        per_cell[key] = index + 1
        roles = ["incumbent", "candidate"] if (index + first) % 2 == 0 else ["candidate", "incumbent"]
        order.append({"case_id": case["case_id"], "order": roles})
        for role in roles:
            # Do not silently shorten one solver's cap at the campaign deadline.
            if deadline is not None and time.monotonic() + config["timeout_seconds"] > deadline:
                raise TimeoutError("Campaign time budget reached before a complete capped trial")
            _config(directory)
            sha = incumbent if role == "incumbent" else candidate
            single = {**suite, "cases": [case], "suite_id": digest([case])}
            result = run_suite(single, budget=config["budget"], timeout=config["timeout_seconds"],
                               memory_mb=config["memory_mb"], command=[sys.executable, str(_candidate(directory, sha))],
                               solver_name=role, cwd=ROOT,
                               submission={"kind": "research-candidate", "candidate_sha256": sha,
                                           "phase": phase, "claim": "local-adaptive-unreviewed"})
            reports[role] = result
            records[role].extend(result["records"])
            _write(phase_path / "partial.json", {"suite_id": suite["suite_id"], "order": order, "records": records})
            _config(directory)
            _candidate(directory, incumbent)
            _candidate(directory, candidate)
            if progress:
                progress({"phase": phase, "role": role, **result["records"][0]})
    for role in reports:
        reports[role].update(suite=suite, records=records[role],
                             trial_plan=[{"case_id": c["case_id"], "solver": role} for c in suite["cases"]])
        audit_results(reports[role])
        _write(phase_path / (role + ".json"), reports[role])
    _write(phase_path / "order.json", order)
    summary = compare(reports["incumbent"], reports["candidate"], config)
    _write(phase_path / "summary.json", summary)
    return summary


def compare(incumbent, candidate, config):
    """Matched-pair PAR2 screening; bootstrap is a stability heuristic only."""
    audit_results(incumbent)
    audit_results(candidate)
    if incumbent["suite"]["suite_id"] != candidate["suite"]["suite_id"]:
        raise ValueError("Paired comparisons require identical suites")
    for key in ("settings", "machine", "harness_sha256"):
        if incumbent[key] != candidate[key]:
            raise ValueError(f"Paired comparisons require matching {key}")
    expected = {c["case_id"] for c in incumbent["suite"]["cases"]}
    old = {r["case_id"]: r for r in incumbent["records"]}
    new = {r["case_id"]: r for r in candidate["records"]}
    if len(old) != len(incumbent["records"]) or len(new) != len(candidate["records"]) or set(old) != expected or set(new) != expected:
        raise ValueError("Paired comparisons require exactly one record per complete suite case")
    groups = {}
    for case in incumbent["suite"]["cases"]:
        groups.setdefault(canonical({"track": case["track"], **case["parameters"]}), []).append(case["case_id"])
    penalty = 2 * incumbent["settings"]["timeout_seconds"]
    cells, reasons, paired = [], [], []
    for key, ids in groups.items():
        left = [old[i] for i in ids]
        right = [new[i] for i in ids]
        if any(r["status"] in BAD_STATUSES for r in [*left, *right]):
            reasons.append("invalid witness, crash, or protocol error in paired comparison")
        a = [max(r["wall_seconds"], 1e-9) if r["verified"] else penalty for r in left]
        b = [max(r["wall_seconds"], 1e-9) if r["verified"] else penalty for r in right]
        solved_old, solved_new = sum(r["verified"] for r in left), sum(r["verified"] for r in right)
        ratio = sum(a) / sum(b)
        if solved_new < solved_old:
            reasons.append("candidate solved fewer cases in a parameter cell")
        if ratio < 1 / config["max_cell_regression"]:
            reasons.append("candidate exceeded the per-cell PAR2 regression limit")
        cells.append({"parameters": json.loads(key), "cases": len(ids),
                      "incumbent_solved": solved_old, "candidate_solved": solved_new,
                      "incumbent_par2": sum(a) / len(a), "candidate_par2": sum(b) / len(b),
                      "speedup": ratio})
        paired.append(list(zip(a, b)))
    speedup = math.exp(sum(math.log(c["speedup"]) for c in cells) / len(cells))
    # Resample matched pairs WITHIN each cell. Equal weighting across cells is
    # fixed up front; raw cells remain the scientific result.
    rng = random.Random(digest({"suite": incumbent["suite"]["suite_id"], "policy": "paired-par2-v1"}))
    draws = []
    for _ in range(config["bootstrap_samples"]):
        ratios = []
        for pairs in paired:
            sample = [pairs[rng.randrange(len(pairs))] for _ in pairs]
            ratios.append(math.log(sum(p[0] for p in sample) / sum(p[1] for p in sample)))
        draws.append(math.exp(sum(ratios) / len(ratios)))
    draws.sort()
    lower = draws[int((len(draws) - 1) * config["bootstrap_percentile"])]
    more_solved = sum(c["candidate_solved"] - c["incumbent_solved"] for c in cells) > 0
    if not more_solved and speedup < config["min_speedup"]:
        reasons.append("aggregate speedup is below the minimum")
    if not more_solved and lower <= 1:
        reasons.append("paired bootstrap lower bound does not exceed 1")
    return {"passes": not reasons, "reason": "; ".join(dict.fromkeys(reasons)) or (
                "more verified solutions without cell regression" if more_solved else "measured speedup passed all exploratory gates"),
            "speedup": speedup, "paired_bootstrap_lower": lower, "more_solved": more_solved,
            "cells": cells, "interpretation": "Adaptive local screening, not a calibrated significance claim or proof of generalization"}


def _seen_cases(directory):
    paths = [directory / "development-suite.json", *directory.glob("trials/*/confirmation/suite.json")]
    return {c["case_id"] for path in paths for c in _read(path)["cases"]}


def _evaluate(directory, source, hypothesis, deadline=None, progress=None, proposal_seconds=0.0):
    config = _config(directory)
    state = _recover(directory)
    if not isinstance(hypothesis, str) or not hypothesis.strip() or len(hypothesis) > 8192:
        raise ValueError("Supply a concrete hypothesis of 1..8192 characters")
    previous_sources = {e["candidate_sha256"] for e in _events(directory)
                        if e["kind"] == "initialized" or (
                            e["kind"] == "trial_finished" and e["decision"] in {"keep", "discard", "duplicate"})}
    candidate = _snapshot(directory, source)
    incumbent = state["incumbent_sha256"]
    # Preserve orphan directories if an old process died before journaling;
    # never let a leftover path block progress or overwrite its evidence.
    used = [int(e["trial"]) for e in _events(directory) if e["kind"] == "trial_started"]
    used.extend(int(p.name) for p in (directory / "trials").glob("*") if p.name.isdigit())
    trial = f"{max(used, default=0) + 1:04d}"
    trial_path = directory / "trials" / trial
    _append(directory, kind="trial_started", trial=trial, candidate_sha256=candidate,
            incumbent_sha256=incumbent, hypothesis=hypothesis, proposal_seconds=proposal_seconds)
    started = time.monotonic()
    result = {"kind": "trial_finished", "trial": trial, "candidate_sha256": candidate,
              "incumbent_sha256": incumbent, "hypothesis": hypothesis,
              "decision": "discard", "development": None, "confirmation": None,
              "proposal_seconds": proposal_seconds}
    try:
        trial_path.mkdir(parents=True)
        if candidate in previous_sources:
            result.update(decision="duplicate", reason="Source already evaluated or is the incumbent; no timing lottery")
        else:
            development = _read(directory / "development-suite.json")
            result["development"] = _phase(directory, trial_path, "development", development,
                                            incumbent, candidate, config, deadline, progress)
            if not result["development"]["passes"]:
                result["reason"] = "Development: " + result["development"]["reason"]
            else:
                # Generate after immutable source passes screening. Do not
                # intentionally reuse any previous campaign confirmation case.
                fresh = _suite(config, config["confirmation_repeats"], _seen_cases(directory))
                result["confirmation"] = _phase(directory, trial_path, "confirmation", fresh,
                                                 incumbent, candidate, config, deadline, progress)
                if result["confirmation"]["passes"]:
                    result.update(decision="keep", reason="Passed development and fresh paired confirmation")
                else:
                    result["reason"] = "Confirmation: " + result["confirmation"]["reason"]
    except (ValueError, OSError, TimeoutError) as exc:
        result.update(decision="aborted", reason=str(exc))
    result["elapsed_seconds"] = time.monotonic() - started
    _write(trial_path / "decision.json", result)
    _append(directory, **result)
    _refresh(directory)
    return result


def evaluate(directory, candidate, hypothesis, progress=None):
    directory = Path(directory).resolve()
    with _lock(directory):
        return _evaluate(directory, Path(candidate).read_text(), hypothesis, progress=progress)


def status(directory):
    directory = Path(directory).resolve()
    config = _config(directory, guard=False)
    state = _state(directory)
    return {**state, "directory": str(directory), "config": config,
            "harness_unchanged": source_digest() == config["harness_sha256"],
            "machine_unchanged": machine() == config["machine"]}


def _propose(command, request, timeout):
    """Run an explicitly supplied TRUSTED agent adapter with its normal env.

    Unlike solver processes it may need the user's model credentials. Source
    returned by it is evaluated separately with the scrubbed solver environment.
    """
    started = time.monotonic()
    with tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as error:
        process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=output, stderr=error,
                                   cwd=ROOT, start_new_session=(os.name == "posix"))
        try:
            process.communicate((canonical(request) + "\n").encode(), timeout=timeout)
        finally:
            if os.name == "posix":
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            elif process.poll() is None:
                process.kill()
            process.wait()
        output.seek(0)
        raw = output.read(MAX_SOURCE * 2 + 1)
        if len(raw) > MAX_SOURCE * 2:
            raise ValueError("Proposal exceeds output limit")
        if process.returncode:
            error.seek(0)
            raise ValueError("Proposer failed: " + error.read(2048).decode(errors="replace"))
    proposal = json.loads(raw)
    if not isinstance(proposal, dict) or not isinstance(proposal.get("source"), str) or not isinstance(proposal.get("hypothesis"), str):
        raise ValueError("Proposer must return a JSON object with source and hypothesis strings")
    return proposal, time.monotonic() - started


def auto(directory, proposer_command, max_experiments, max_seconds, proposer_timeout=300, progress=None):
    directory = Path(directory).resolve()
    command = shlex.split(proposer_command) if isinstance(proposer_command, str) else proposer_command
    if not command or type(max_experiments) is not int or max_experiments < 1:
        raise ValueError("Supply a proposer command and a positive experiment cap")
    if any(not math.isfinite(v) or v <= 0 for v in (max_seconds, proposer_timeout)):
        raise ValueError("Campaign and proposer time budgets must be positive and finite")
    deadline = time.monotonic() + max_seconds
    completed, errors = [], []
    with _lock(directory):
        config = _config(directory)
        _recover(directory)
        _append(directory, kind="auto_started", command=command, max_experiments=max_experiments,
                max_seconds=max_seconds, proposer_timeout=proposer_timeout)
        for index in range(max_experiments):
            if time.monotonic() + config["timeout_seconds"] >= deadline:
                break
            state = _state(directory)
            request = {"schema": "btcbench-proposal-v1", "iteration": index + 1,
                       "config": config, "incumbent_source": _candidate(directory, state["incumbent_sha256"]).read_text(),
                       "incumbent_sha256": state["incumbent_sha256"], "recent_trials": state["recent"],
                       "development_suite": _read(directory / "development-suite.json"),
                       "instructions": "Return JSON {source, hypothesis}; one Python file, stdlib + pinned btcbench only. "
                                       "Optimize the exact fixed track; retain correct stdio protocol; charge all setup. "
                                       "No evaluator edits, stored answers, local-file reads, dynamic imports, network, or external data. "
                                       "Keep mechanism/complexity claims separate from implementation speed."}
            proposal_start = time.monotonic()
            try:
                proposal, seconds = _propose(command, request, min(proposer_timeout, deadline - time.monotonic()))
                _config(directory)
                result = _evaluate(directory, proposal["source"], proposal["hypothesis"],
                                   deadline=deadline, progress=progress, proposal_seconds=seconds)
                completed.append(result)
            except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
                message = str(exc)
                errors.append(message)
                _append(directory, kind="proposal_failed", iteration=index + 1, reason=message,
                        elapsed_seconds=time.monotonic() - proposal_start)
                # A broken adapter/config needs repair, not another charged retry.
                break
        _append(directory, kind="auto_finished", evaluated=len(completed), errors=errors,
                remaining_seconds=max(0.0, deadline - time.monotonic()))
        _refresh(directory)
    return {"experiments": len(completed), "decisions": [r["decision"] for r in completed],
            "errors": errors, "state": status(directory)}


def render_report(directory):
    current = status(directory)
    config = current["config"]
    lines = ["# Local research campaign", "",
             "**Local, adaptive, unreviewed measurements. No production security claim.**", "",
             f"Track: \u0060{config['track']}\u0060; bits: {config['bits']}. "
             f"Development: {config['repeats']} cases/cell; fresh confirmation: {config['confirmation_repeats']} cases/cell.",
             f"Per case: {config['timeout_seconds']} s; {config['budget']} declared operations; "
             f"{config['memory_mb']} MiB requested address-space cap (enforced only on Linux).",
             f"CPU: {config['machine']['cpu']}; Python {config['machine']['python']}.",
             f"Harness: \u0060{config['harness_sha256']}\u0060.", "",
             "Primary measure is complete-process PAR2 time. The geometric mean of per-cell ratios guides this "
             "single-track search; it is not an aggregate Bitcoin-security score. Bootstrap bounds are exploratory. "
             "Group/hash counters are self-declared. Full cases, witnesses, pair orders and decisions are retained.", "",
             "| Trial | Decision | Development speedup | Confirmation speedup | Hypothesis |",
             "|---|---|---:|---:|---|"]
    for event in _events(Path(directory).resolve()):
        if event["kind"] != "trial_finished":
            continue
        scores = [f"{event[key]['speedup']:.3f}×" if event.get(key) else "—" for key in ("development", "confirmation")]
        hypothesis = event["hypothesis"].replace("|", "/").replace("\n", " ")
        lines.append(f"| {event['trial']} | {event['decision']} | {scores[0]} | {scores[1]} | {hypothesis} |")
    lines.extend(["", f"Incumbent: \u0060candidates/{current['incumbent_sha256']}.py\u0060.",
                  "All attempts remain in \u0060journal.jsonl\u0060 and \u0060trials/\u0060. "
                  "\u0060results.tsv\u0060 and \u0060state.json\u0060 are derived views.", ""])
    return "\n".join(lines)
