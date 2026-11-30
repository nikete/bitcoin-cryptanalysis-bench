"""Commands for safe public-data refresh, offline reproduction and inspection."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .report import render_reports
from .sync import ROOT, build_forecasts, build_transfers, digest, load_ledger, read_json, refresh, write


def _draw(bundle, output):
    try:
        from .plots import render_all
        return render_all(bundle, output)
    except ImportError as exc:
        raise ValueError("Plotting needs requirements-observatory.txt; use --no-plots for data-only work") from exc


def main(argv=None):
    parser = argparse.ArgumentParser(prog="btc-observatory", description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("refresh", "build", "check", "status"):
        command = sub.add_parser(name)
        command.add_argument("--config", default=str(ROOT / "observatory/config.json"))
        command.add_argument("--data-dir", default="observatory/data")
        if name in {"refresh", "build"}:
            command.add_argument("--output", default="docs/observatory")
            command.add_argument("--report", default="OBSERVATORY.md")
            command.add_argument("--as-of")
            command.add_argument("--no-plots", action="store_true")
        if name == "refresh":
            command.add_argument("--cache-dir", default=".observatory-cache")
            command.add_argument("--snapshot", help="Previously collected JSON envelope; avoids network for this run")
    args = parser.parse_args(argv)
    try:
        config = read_json(args.config)
        if config.get("schema") != "btc-observatory-config-v1":
            raise ValueError("Unsupported configuration schema")
        if args.action == "refresh":
            ledger, bundle, transfers = refresh(config, args.data_dir, args.cache_dir, as_of=args.as_of,
                                                snapshot=read_json(args.snapshot) if args.snapshot else None)
        else:
            ledger = load_ledger(args.data_dir)
            if not ledger["observations"]:
                raise ValueError("No saved observations; run refresh first")
            if args.action == "status":
                print(json.dumps({key: value for key, value in ledger.items() if key != "observations"}, indent=2))
                return 0
            bundle = build_forecasts(ledger, config, as_of=getattr(args, "as_of", None))
            transfers = build_transfers(ledger)
            if args.action == "check":
                saved = read_json(Path(args.data_dir) / "forecasts.json")
                if digest(saved) != digest(bundle):
                    raise ValueError("Saved forecasts differ from a deterministic rebuild; run build and review the change")
                saved_transfers = read_json(Path(args.data_dir) / "transfers.json.gz")
                if digest(saved_transfers) != digest(transfers):
                    raise ValueError("Saved transfer queue differs from its current policy")
                print(json.dumps({"observations": len(ledger["observations"]), "views": len(bundle["views"]),
                                  "frontier_improvements": len(transfers["frontier_improvements"]),
                                  "forecast_reproduction": "identical", "upstream_code_executed": False}))
                return 0
            write(Path(args.data_dir) / "forecasts.json", bundle)
            write(Path(args.data_dir) / "transfers.json.gz", transfers, compact=True)
        render_reports(bundle, ledger, transfers, args.output, args.report,
                       data_dir=args.data_dir, config_path=args.config)
        if not args.no_plots:
            _draw(bundle, args.output)
        print(json.dumps({"status": ledger["status"], "observations": len(ledger["observations"]),
                          "views": len(bundle["views"]), "frontier_improvements": len(transfers["frontier_improvements"]),
                          "source_errors": ledger["errors"], "report": args.report}))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.error(str(exc))
    return 0

