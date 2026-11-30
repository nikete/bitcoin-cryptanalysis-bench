"""Reproduce the initial evaluation with new random cases and the same recipe."""
import argparse
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from btcbench.cli import save
from btcbench.leaderboard import render
from btcbench.protocol import SUITE_SCHEMA, digest, generate
from btcbench.runner import audit_results, run_suite
from btcbench.suites import make_suite


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--output-dir", default="results")
    parser.add_argument("--leaderboard", default="LEADERBOARD.md")
    args = parser.parse_args()
    output = Path(args.output_dir)
    suite = make_suite("starter", args.repeats)
    save(output / "starter-suite.json", suite)
    print(f"Running reference baselines on {len(suite['cases'])} fresh cases...", flush=True)

    def progress(record):
        print(f"{record['track']} bits={record['parameters']['bits']} {record['solver']}: {record['status']}", flush=True)

    baselines = run_suite(suite, budget=1000000, timeout=5, progress=progress)
    save(output / "baselines.json", baselines)
    cases = [generate("sha256d-collision", 256, inner_rounds=4, outer_rounds=64) for _ in range(args.repeats)]
    structural_suite = {"schema": SUITE_SCHEMA, "name": "structural-positive-control",
                        "created_at": datetime.now(timezone.utc).isoformat(), "repeats": args.repeats,
                        "cases": cases, "suite_id": digest(cases),
                        "generation": "Fresh random salt; reduced inner rounds deliberately ignore payload word W7."}
    save(output / "structural-suite.json", structural_suite)
    generic = run_suite(structural_suite, budget=10000, timeout=5, progress=progress)
    save(output / "structural-baseline.json", generic)
    source = ROOT / "examples" / "early_round_collision.py"
    structural = run_suite(structural_suite, budget=10000, timeout=5,
                           command=[sys.executable, str(source)], solver_name="early-round-structure",
                           progress=progress, submission={"kind": "structural-positive-control",
                           "source_path": "examples/early_round_collision.py",
                           "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                           "preprocessing": "Analytic ignored-word construction; no tables or training.",
                           "claim": "Full output collision for <=7 inner rounds only, no full-round attack."})
    save(output / "structural-control.json", structural)
    reports = [baselines, generic, structural]
    Path(args.leaderboard).write_text(render(reports))
    for report in reports:
        print(audit_results(report), flush=True)


if __name__ == "__main__":
    main()
