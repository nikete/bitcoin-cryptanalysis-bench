"""Command line entry points; all result formats are ordinary JSON."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shlex
import sys

from .leaderboard import render, summarize
from .protocol import ALGORITHMS, generate, verify
from .runner import audit_results, run_suite
from .suites import make_suite


def load(path):
    return json.loads(Path(path).read_text(), parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


def save(path, value):
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="btcbench", description="Reproducible reduced-instance Bitcoin cryptanalysis experiments")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("tracks", help="List tracks and reference algorithms")
    suite = sub.add_parser("suite", help="Generate fresh public cases; hidden witnesses are discarded")
    suite.add_argument("--preset", choices=("smoke", "starter", "scaling"), default="smoke")
    suite.add_argument("--repeats", type=int, default=3)
    suite.add_argument("--output", required=True)
    gen = sub.add_parser("generate", help="Generate one challenge")
    gen.add_argument("--track", choices=ALGORITHMS, required=True)
    gen.add_argument("--bits", type=int, required=True)
    gen.add_argument("--inner-rounds", type=int, default=64)
    gen.add_argument("--outer-rounds", type=int, default=64)
    gen.add_argument("--output", required=True)
    check = sub.add_parser("verify", help="Verify one public witness")
    check.add_argument("--challenge", required=True)
    check.add_argument("--answer", required=True)
    run = sub.add_parser("run", help="Run baselines or a stdio solver; process limits are NOT a security sandbox")
    run.add_argument("--suite", required=True)
    run.add_argument("--output", required=True)
    run.add_argument("--algorithm", default="all")
    run.add_argument("--solver-command", help="Command parsed with shlex, never a shell. Use a container for untrusted code.")
    run.add_argument("--solver-name")
    run.add_argument("--submission", help="Optional provenance/preprocessing disclosure JSON")
    run.add_argument("--track", action="append", choices=ALGORITHMS)
    run.add_argument("--budget", type=int, default=1000000)
    run.add_argument("--timeout", type=float, default=5)
    run.add_argument("--memory-mb", type=int, default=1024)
    run.add_argument("--quiet", action="store_true")
    replay = sub.add_parser("replay", help="Reverify saved witnesses and bookkeeping without executing solvers")
    replay.add_argument("results", nargs="+")
    board = sub.add_parser("leaderboard", help="Generate Markdown tables grouped into comparable cohorts")
    board.add_argument("results", nargs="+")
    board.add_argument("--output", required=True)
    board.add_argument("--json-output")
    research = sub.add_parser("research", help="Bounded autoresearch campaigns with frozen candidates and fresh confirmation")
    research_sub = research.add_subparsers(dest="research_action", required=True)
    init = research_sub.add_parser("init", help="Freeze a baseline and measure public development cases")
    init.add_argument("--directory", required=True)
    init.add_argument("--candidate", default="research/solver.py")
    init.add_argument("--track", choices=ALGORITHMS, default="ecdlp-interval")
    init.add_argument("--bits", type=int, nargs="+", default=[16, 20, 24])
    init.add_argument("--repeats", type=int, default=5)
    init.add_argument("--confirmation-repeats", type=int, default=10)
    init.add_argument("--timeout", type=float, default=3)
    init.add_argument("--budget", type=int, default=1000000)
    init.add_argument("--memory-mb", type=int, default=1024)
    init.add_argument("--inner-rounds", type=int, default=64)
    init.add_argument("--outer-rounds", type=int, default=64)
    init.add_argument("--min-speedup", type=float, default=1.05)
    init.add_argument("--max-cell-regression", type=float, default=1.05)
    evaluate = research_sub.add_parser("evaluate", help="Snapshot a proposal, compare, confirm and keep/discard")
    evaluate.add_argument("--directory", required=True)
    evaluate.add_argument("--candidate", default="research/solver.py")
    evaluate.add_argument("--hypothesis", required=True)
    evaluate.add_argument("--quiet", action="store_true")
    status = research_sub.add_parser("status", help="Read incumbent, config and recent experiment memory")
    status.add_argument("--directory", required=True)
    auto = research_sub.add_parser("auto", help="Run a trusted JSON proposer within explicit experiment/time budgets")
    auto.add_argument("--directory", required=True)
    auto.add_argument("--proposer-command", required=True)
    auto.add_argument("--max-experiments", type=int, required=True)
    auto.add_argument("--max-seconds", type=float, required=True)
    auto.add_argument("--proposer-timeout", type=float, default=300)
    auto.add_argument("--quiet", action="store_true")
    report = research_sub.add_parser("report", help="Render the complete local campaign history as Markdown")
    report.add_argument("--directory", required=True)
    report.add_argument("--output")
    args = parser.parse_args(argv)
    try:
        if args.action == "research":
            from . import research as controller
            action = args.research_action
            if action == "init":
                names = ("directory", "candidate", "track", "bits", "repeats", "confirmation_repeats",
                         "timeout", "budget", "memory_mb", "inner_rounds", "outer_rounds",
                         "min_speedup", "max_cell_regression")
                result = controller.initialize(**{name: getattr(args, name) for name in names})
            elif action == "status":
                result = controller.status(args.directory)
            elif action == "report":
                rendered = controller.render_report(args.directory)
                if args.output:
                    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
                    Path(args.output).write_text(rendered)
                else:
                    print(rendered)
                return 0
            else:
                progress = None if args.quiet else lambda r: print(
                    f"{r['phase']} {r['parameters']['bits']} {r['role']}: {r['status']} ({r['wall_seconds']:.3f}s)",
                    file=sys.stderr, flush=True)
                if action == "evaluate":
                    result = controller.evaluate(args.directory, args.candidate, args.hypothesis, progress=progress)
                else:
                    result = controller.auto(args.directory, args.proposer_command, args.max_experiments,
                                             args.max_seconds, args.proposer_timeout, progress=progress)
            print(json.dumps(result, indent=2, allow_nan=False))
            return 1 if result.get("decision") == "aborted" or result.get("errors") else 0
        elif args.action == "tracks":
            print(json.dumps(ALGORITHMS, indent=2))
        elif args.action == "suite":
            value = make_suite(args.preset, args.repeats)
            save(args.output, value)
            print(f"Wrote {len(value['cases'])} fresh cases to {args.output}; suite {value['suite_id']}")
        elif args.action == "generate":
            options = {"inner_rounds": args.inner_rounds, "outer_rounds": args.outer_rounds} if args.track.startswith("sha256d-") else {}
            save(args.output, generate(args.track, args.bits, **options))
        elif args.action == "verify":
            ok = verify(load(args.challenge), load(args.answer))
            print("VALID" if ok else "INVALID")
            return 0 if ok else 1
        elif args.action == "run":
            command = shlex.split(args.solver_command) if args.solver_command else None
            progress = None if args.quiet else lambda r: print(f"{r['track']} {r['parameters']['bits']} {r['solver']}: {r['status']} ({r['wall_seconds']:.3f}s)", file=sys.stderr, flush=True)
            result = run_suite(load(args.suite), budget=args.budget, timeout=args.timeout,
                               algorithm=args.algorithm, command=command, solver_name=args.solver_name,
                               tracks=args.track, memory_mb=args.memory_mb, progress=progress,
                               submission=load(args.submission) if args.submission else None)
            save(args.output, result)
            print(json.dumps(audit_results(result)))
        elif args.action == "replay":
            for path in args.results:
                print(json.dumps({"file": path, **audit_results(load(path))}))
        elif args.action == "leaderboard":
            results = [load(path) for path in args.results]
            Path(args.output).parent.mkdir(parents=True, exist_ok=True)
            Path(args.output).write_text(render(results))
            if args.json_output:
                save(args.json_output, summarize(results))
            print(f"Wrote {args.output}")
    except (ValueError, KeyError, OSError, TypeError) as exc:
        parser.error(str(exc))
    return 0
