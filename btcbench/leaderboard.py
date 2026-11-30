"""Per-cell, failure-aware tables. No overall Bitcoin-security score."""
from __future__ import annotations

from collections import defaultdict
import math
import statistics

from .protocol import canonical, digest
from .runner import audit_results


def wilson(successes: int, total: int) -> tuple[float, float]:
    z = 1.959963984540054
    p = successes / total
    denominator = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denominator
    width = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denominator
    return max(0, center - width), min(1, center + width)


def _safe(text) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ").replace("\r", " ").replace("<", "&lt;").replace(">", "&gt;")


def _cell_label(track: str, parameters: dict) -> str:
    label = f"{track}, bits={parameters['bits']}"
    if track.startswith("sha256d-"):
        label += f", rounds={parameters['inner_rounds']}/{parameters['outer_rounds']}"
    if track == "ecdsa-nonce-reuse":
        label += " (positive control)"
    return label


def summarize(results: list[dict]) -> list[dict]:
    cohorts = {}
    for result in results:
        audit_results(result)
        cohort_data = {"suite_id": result["suite"]["suite_id"], "machine": result["machine"],
                       "settings": result["settings"], "harness_sha256": result["harness_sha256"]}
        cohort_id = digest(cohort_data)
        cohort = cohorts.setdefault(cohort_id, {"id": cohort_id, "metadata": cohort_data,
                                  "suite_name": result["suite"]["name"], "cells": {}, "records": defaultdict(dict)})
        for case in result["suite"]["cases"]:
            key = (case["track"], canonical(case["parameters"]))
            cell = cohort["cells"].setdefault(key, {"track": case["track"], "parameters": case["parameters"], "ids": set()})
            cell["ids"].add(case["case_id"])
        for record in result["records"]:
            key = (record["track"], canonical(record["parameters"]), record["solver"])
            if record["case_id"] in cohort["records"][key]:
                raise ValueError("Duplicate solver/case across reports in the same comparison cohort")
            cohort["records"][key][record["case_id"]] = record
    summaries = []
    for cohort in cohorts.values():
        timeout = cohort["metadata"]["settings"]["timeout_seconds"]
        rows = []
        for (track, params, solver), records in cohort["records"].items():
            cell = cohort["cells"][(track, params)]
            total = len(cell["ids"])
            solved = sum(r["status"] == "solved" for r in records.values())
            missing = total - len(records)
            penalty = sum(r["wall_seconds"] if r["status"] == "solved" else 2 * timeout for r in records.values())
            penalty += missing * 2 * timeout
            work_key = "sha256d_evaluations" if track.startswith("sha256d-") else "group_additions"
            counts = [r.get("declared_metrics", {}).get(work_key) for r in records.values()]
            count_valid = all(type(v) in (int, float) and math.isfinite(v) and v >= 0 for v in counts)
            work = sum(counts) / solved if count_valid and solved and not missing else None
            rows.append({"track": track, "parameters": cell["parameters"], "solver": solver,
                         "label": _cell_label(track, cell["parameters"]), "cell_digest": digest(cell["parameters"])[:10],
                         "solved": solved, "expected": total, "attempted": len(records),
                         "par2_seconds": penalty / total, "ci95": wilson(solved, total),
                         "declared_work_per_success": work, "work_unit": work_key,
                         "rankable": missing == 0})
        rows.sort(key=lambda r: (r["track"], r["parameters"]["bits"], canonical(r["parameters"]),
                                 not r["rankable"], -r["solved"], r["par2_seconds"], r["solver"]))
        summaries.append({"id": cohort["id"], "metadata": cohort["metadata"],
                          "suite_name": cohort["suite_name"], "rows": rows})
    return summaries


def render(results: list[dict]) -> str:
    cohorts = summarize(results)
    lines = ["# Benchmark leaderboard", "",
             "Generated from committed reports; every claimed answer is independently reverified.", "",
             "**Status: local, unreviewed baseline measurements.** Witness validity can be replayed; timings, declared work, and completeness of an original run require a trusted rerun. No production Bitcoin attack is claimed.", "",
             "Rows compare only the same saved suite, exact parameters, hardware/software metadata, and limits. Ordering within a cell: complete coverage, then solutions, then failure-penalized time. Different cells have no common rank.", "",
             "PAR-2 charges each failed, timed-out, or missing trial twice its time limit. Process startup is included. Declared work/success includes work from failed trials when counters are available; it is not an enforced cryptanalytic cost. Short trials are dominated by startup.", "",
             "bits means subgroup-order bit length (toy DLP), unknown scalar/nonce bits (interval/leak), compared final-output bits (hash), or target difficulty bits (PoW). Round pairs mean inner/outer. Nonce reuse is a positive control.", ""]
    for cohort in cohorts:
        meta = cohort["metadata"]
        lines += [f"## {_safe(cohort['suite_name'])} · cohort {cohort['id'][:12]}", "",
                  f"Suite `{meta['suite_id']}`  ",
                  f"Harness `{meta['harness_sha256']}`  ",
                  f"Machine: {_safe(meta['machine']['cpu'])}; Python {_safe(meta['machine']['python'])}; {_safe(meta['machine']['system'])}.  ",
                  f"Per case: {meta['settings']['timeout_seconds']:g}s wall limit, {meta['settings']['budget']:,} requested work budget, {meta['settings']['memory_mb']} MiB address-space limit.", "",
                  "| Parameter cell | Solver | Solved / required | 95% success interval | PAR-2 seconds ↓ | Declared work / success ↓ |",
                  "|---|---|---:|---:|---:|---:|"]
        for row in cohort["rows"]:
            low, high = row["ci95"]
            work = row["declared_work_per_success"]
            work_text = "unavailable" if work is None else f"{work:,.1f}"
            suffix = " (incomplete; unranked)" if not row["rankable"] else ""
            lines.append(f"| {_safe(row['label'])} `{row['cell_digest']}` | {_safe(row['solver'])}{suffix} | {row['solved']}/{row['expected']} | {low:.0%}–{high:.0%} | {row['par2_seconds']:.5f} | {work_text} |")
        lines.append("")
    lines += ["## How to improve a row", "",
              "Implement the stdio solver protocol, run on the same suite and limits, and submit code plus raw results. Maintainers rerun the baseline and candidate together on fresh cases before promoting a result. See [CONTRIBUTING.md](CONTRIBUTING.md), [AGENTS.md](AGENTS.md), and [methodology](docs/METHODOLOGY.md).", "",
              "Small sample intervals are deliberately wide. Increase independent trials and test several adjacent sizes before claiming a scaling improvement. Timing differences between Python implementations do not by themselves demonstrate a cryptographic weakness.", ""]
    return "\n".join(lines)
