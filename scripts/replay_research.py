#!/usr/bin/env python3
"""Recheck saved research evidence and decisions without executing any solver.

This verifies mathematical witnesses and internal provenance consistency. It does
not authenticate recorded runtimes, the claimed machine, or resistance to fraud.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from btcbench import research
from btcbench.protocol import RESULT_SCHEMA, canonical, validate_suite
from btcbench.runner import audit_results, source_digest


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    try:
        return research._read(path)
    except (OSError, ValueError) as exc:
        raise ValueError(f"Cannot read required artifact {path}: {exc}") from exc


def same(actual, expected, label):
    """Structural equality with a small tolerance for replayed floating math."""
    if isinstance(expected, dict):
        require(isinstance(actual, dict) and actual.keys() == expected.keys(), f"{label}: fields differ")
        for key in expected:
            same(actual[key], expected[key], f"{label}.{key}")
    elif isinstance(expected, list):
        require(isinstance(actual, list) and len(actual) == len(expected), f"{label}: length differs")
        for index, (left, right) in enumerate(zip(actual, expected)):
            same(left, right, f"{label}[{index}]")
    elif isinstance(expected, float):
        require(type(actual) in (int, float) and math.isfinite(actual)
                and math.isclose(actual, expected, rel_tol=1e-10, abs_tol=1e-12),
                f"{label}: numeric value differs ({actual!r} != {expected!r})")
    else:
        require(type(actual) is type(expected) and actual == expected, f"{label}: value differs")


def cell(case):
    return canonical({"track": case["track"], "parameters": case["parameters"]})


def check_report(report, suite, config, sha, role, label, phase=None):
    checked = audit_results(report)
    same(report["suite"], suite, f"{label}.suite")
    same(report["machine"], config["machine"], f"{label}.recorded_machine")
    require(report["harness_sha256"] == config["harness_sha256"], f"{label}: harness differs from campaign")
    for key in ("budget", "timeout_seconds", "memory_mb"):
        require(report["settings"][key] == config[key], f"{label}: resource cap {key} differs")
    metadata = report["solver_metadata"]
    require(metadata["candidate_sha256"] == sha, f"{label}: wrong candidate identity")
    if phase is not None:
        require(metadata.get("phase") == phase, f"{label}: wrong phase metadata")
    require(len(report["records"]) == len(suite["cases"]), f"{label}: incomplete case coverage")
    require(all(row["solver"] == role for row in report["records"]), f"{label}: wrong solver role")
    return checked


def check_order(order, suite, complete=True):
    require(isinstance(order, list), "Pair order must be a list")
    expected = [case["case_id"] for case in suite["cases"]]
    require([entry["case_id"] for entry in order] == expected[:len(order)], "Pair order differs from suite order")
    require(len(order) == len(expected) if complete else len(order) <= len(expected), "Pair order has wrong coverage")
    last = {}
    for case, entry in zip(suite["cases"], order):
        roles = entry["order"]
        require(roles in (["incumbent", "candidate"], ["candidate", "incumbent"]), "Invalid pair roles")
        key = cell(case)
        require(last.get(key) != roles, "Pair order does not alternate within a parameter cell")
        last[key] = roles


def check_phase(path, phase, config, development, seen, start, expected_summary):
    """Return counters and an independently recomputed summary, if complete."""
    require(path.is_dir(), f"Missing {phase} phase directory: {path}")
    suite = read(path / "suite.json")
    validate_suite(suite)
    if phase == "development":
        same(suite, development, "fixed development suite")
    else:
        counts = Counter(cell(case) for case in suite["cases"])
        require(set(counts) == {cell(case) for case in development["cases"]}, "Confirmation changed parameter cells")
        require(all(count == config["confirmation_repeats"] for count in counts.values()), "Wrong confirmation repetition count")
        ids = {case["case_id"] for case in suite["cases"]}
        require(not ids & seen, "Confirmation reused a development or earlier confirmation case")
        seen.update(ids)

    required = ("incumbent.json", "candidate.json", "order.json", "summary.json", "partial.json")
    complete = all((path / name).is_file() for name in required)
    require(complete or expected_summary is None, f"Completed {phase} claim is missing required artifacts")
    stats = {"records": 0, "valid_solutions": 0, "complete_phases": int(complete), "partial_phases": int(not complete)}
    if not complete:
        # An interrupted/aborted trial can legitimately stop between artifact
        # writes. Independently validate every saved partial witness.
        partial_path = path / "partial.json"
        partial = None
        if partial_path.exists():
            partial = read(partial_path)
            require(partial["suite_id"] == suite["suite_id"], "Partial suite identity differs")
            check_order(partial["order"], suite, complete=False)
            lengths = {role: len(partial["records"][role]) for role in ("incumbent", "candidate")}
            begun = len(partial["order"])
            require(begun > 0 and max(lengths.values()) == begun and min(lengths.values()) >= begun - 1,
                    "Partial records disagree with begun pairs")
            if len(set(lengths.values())) > 1:
                require(lengths[partial["order"][-1]["order"][0]] == begun, "Partial pair ran in the wrong order")
            for role in ("incumbent", "candidate"):
                records = partial["records"][role]
                require([row["case_id"] for row in records] == [c["case_id"] for c in suite["cases"][:len(records)]], "Partial records are not a case prefix")
                require(all(row["solver"] == role for row in records), "Partial record has wrong solver role")
                if records:
                    checked = audit_results({"schema": RESULT_SCHEMA, "suite": suite,
                        "settings": {"budget": config["budget"], "timeout_seconds": config["timeout_seconds"]},
                        "records": records,
                        "trial_plan": [{"case_id": row["case_id"], "solver": role} for row in records]})
                    for key in ("records", "valid_solutions"):
                        stats[key] += checked[key]
        for role in ("incumbent", "candidate"):
            report_path = path / (role + ".json")
            if report_path.exists():
                require(partial is not None, "Phase report is missing its preceding partial evidence")
                report = read(report_path)
                sha = start["incumbent_sha256"] if role == "incumbent" else start["candidate_sha256"]
                check_report(report, suite, config, sha, role, str(report_path), phase)
                same(report["records"], partial["records"][role], "saved report and partial evidence")
        if (path / "order.json").exists():
            require(partial is not None, "Pair order is missing its preceding partial evidence")
            order = read(path / "order.json")
            check_order(order, suite)
            same(order, partial["order"], "saved and partial pair order")
        require(not (path / "summary.json").exists(), "Scored phase is missing its supporting artifacts")
        return stats, None

    reports = {}
    for role in ("incumbent", "candidate"):
        reports[role] = read(path / (role + ".json"))
        sha = start["incumbent_sha256"] if role == "incumbent" else start["candidate_sha256"]
        checked = check_report(reports[role], suite, config, sha, role, str(path / role), phase)
        for key in ("records", "valid_solutions"):
            stats[key] += checked[key]
    order = read(path / "order.json")
    check_order(order, suite)
    same(read(path / "partial.json"), {"suite_id": suite["suite_id"], "order": order,
         "records": {role: reports[role]["records"] for role in reports}}, "completed partial record")
    summary = research.compare(reports["incumbent"], reports["candidate"], config)
    same(read(path / "summary.json"), summary, f"{phase} recomputed summary")
    if expected_summary is not None:
        same(expected_summary, summary, f"journal {phase} summary")
    return stats, summary


def replay(directory):
    directory = Path(directory).resolve()
    config = research._config(directory, guard=False)
    events = research._events(directory)
    development = read(directory / "development-suite.json")
    counts = Counter(cell(case) for case in development["cases"])
    require(len(counts) == len(config["bits"]) and all(n == config["repeats"] for n in counts.values()), "Wrong development cells or repetition count")
    require(all(case["track"] == config["track"] for case in development["cases"]), "Development track differs from config")
    candidate_paths = list((directory / "candidates").glob("*.py"))
    for path in candidate_paths:
        research._candidate(directory, path.stem)
    incumbent = events[0]["candidate_sha256"]
    research._candidate(directory, incumbent)
    baseline = check_report(read(directory / "baseline.json"), development, config, incumbent, "incumbent", "baseline")
    same(events[0]["baseline_summary"], baseline, "initial baseline summary")
    require(not any(row["status"] in research.BAD_STATUSES for row in read(directory / "baseline.json")["records"]), "Invalid initial baseline")
    totals = Counter(records=baseline["records"], valid_solutions=baseline["valid_solutions"],
                     candidates=len(candidate_paths), trials=0, complete_phases=0, partial_phases=0)
    seen = {case["case_id"] for case in development["cases"]}
    starts, finished, completed_sources = {}, set(), {incumbent}
    for event in events[1:]:
        kind = event["kind"]
        require(kind in {"trial_started", "trial_finished", "auto_started", "auto_finished", "proposal_failed"}, "Unknown journal event")
        if kind == "trial_started":
            trial = event["trial"]
            require(isinstance(trial, str) and trial.isdigit() and int(trial) > 0, "Invalid trial identity")
            require(trial not in starts and set(starts) == finished, "Duplicate or overlapping trial start")
            require(event["incumbent_sha256"] == incumbent, "Trial used the wrong incumbent")
            research._candidate(directory, event["candidate_sha256"])
            starts[trial] = event
        elif kind == "trial_finished":
            trial = event["trial"]
            require(trial in starts and trial not in finished, "Unmatched or duplicate trial finish")
            start = starts[trial]
            for key in ("candidate_sha256", "hypothesis"):
                require(event[key] == start[key], f"Finished trial changed {key}")
            if "incumbent_sha256" in event:
                require(event["incumbent_sha256"] == start["incumbent_sha256"], "Finished trial changed incumbent")
            decision = event["decision"]
            require(decision in {"keep", "discard", "duplicate", "aborted", "interrupted"}, "Unknown decision")
            trial_path = directory / "trials" / trial
            if decision != "interrupted":
                recorded = {key: value for key, value in event.items() if key not in {"at", "previous", "event_sha256"}}
                same(read(trial_path / "decision.json"), recorded, "decision artifact")
            summaries = {}
            for phase in ("development", "confirmation"):
                phase_path = trial_path / phase
                expected = event.get(phase)
                if phase_path.exists() or expected is not None:
                    phase_stats, summaries[phase] = check_phase(phase_path, phase, config, development, seen, start, expected)
                    totals.update(phase_stats)
            if "confirmation" in summaries:
                require(summaries.get("development") is not None and summaries["development"]["passes"],
                        "Confirmation lacks a passed development screen")
            if decision == "keep":
                require(all(event.get(phase) is not None and summaries.get(phase) is not None
                            and summaries[phase]["passes"] for phase in ("development", "confirmation")),
                        "Keep did not pass both recorded and independently recomputed gates")
                incumbent = event["candidate_sha256"]
            elif decision == "discard":
                dev = summaries.get("development")
                conf = summaries.get("confirmation")
                require(event.get("development") is not None, "Discard is missing its development summary")
                require("confirmation" not in summaries or event.get("confirmation") is not None,
                        "Discard is missing its confirmation summary")
                require(dev is not None and (not dev["passes"] or (conf is not None and not conf["passes"])), "Discard has no failed completed gate")
            elif decision == "duplicate":
                require(event["candidate_sha256"] in completed_sources or event["candidate_sha256"] == incumbent, "Duplicate source was not previously completed")
                require(not summaries and event.get("development") is None and event.get("confirmation") is None, "Duplicate unexpectedly contains evaluated phases")
            if decision in {"keep", "discard", "duplicate"}:
                completed_sources.add(event["candidate_sha256"])
            finished.add(trial)
            totals["trials"] += 1
            totals[decision] += 1
    require(set(starts) == finished, "Campaign has an unfinished trial; replay after completion or recovery")
    trial_dirs = {path.name for path in (directory / "trials").glob("*") if path.is_dir()}
    require(trial_dirs <= set(starts), "Trial artifact directory lacks journal provenance")
    state = research._state(directory)
    saved = read(directory / "state.json")
    # Absolute local paths are expected to relocate when CI checks out the repo.
    for entry in (state, saved):
        pointer = Path(entry.pop("incumbent_path"))
        require(pointer.name == incumbent + ".py" and pointer.parent.name == "candidates", "Wrong incumbent path")
    same(saved, state, "latest state pointer and derived history")
    require(state["incumbent_sha256"] == incumbent, "Latest incumbent does not match replayed promotions")
    totals["unique_cases"] = len(seen)
    return {"campaign": str(directory), **totals,
            "harness_matches_current": source_digest() == config["harness_sha256"],
            "incumbent_sha256": incumbent,
            "note": "Witnesses and recorded decision consistency checked; timings and machine provenance are not authenticated."}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaigns", nargs="*", type=Path, help="Completed campaign directories")
    args = parser.parse_args(argv)
    directories = args.campaigns or [ROOT / "results/research-interval", ROOT / "results/research-sha256d"]
    try:
        for directory in directories:
            print(json.dumps(replay(directory), sort_keys=True))
    except (KeyError, IndexError, TypeError, ValueError, OSError) as exc:
        print(f"Research replay failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
