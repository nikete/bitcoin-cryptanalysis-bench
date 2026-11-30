#!/usr/bin/env python3
"""Static JSON proposal adapter for exercising the bounded research loop.

This example does not call an LLM or develop a new algorithm. It reads one
protocol request, then returns the explicitly supplied candidate and hypothesis.
Repeated invocations propose identical bytes; the controller detects duplicates.
Replace its selection logic with a coding-agent adapter to generate new ideas.
"""
import argparse
import json
from pathlib import Path
import sys


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True, type=Path, help="Python candidate source to propose")
    parser.add_argument("--hypothesis", required=True, help="Mechanism and expected measurable effect")
    args = parser.parse_args()
    request = json.load(sys.stdin)
    if not isinstance(request, dict) or request.get("schema") != "btcbench-proposal-v1":
        parser.error("expected one btcbench-proposal-v1 JSON request on stdin")
    source = args.candidate.read_text(encoding="utf-8")
    if not source.strip() or not args.hypothesis.strip():
        parser.error("candidate and hypothesis must be nonempty")
    print(json.dumps({"source": source, "hypothesis": args.hypothesis}, allow_nan=False))


if __name__ == "__main__":
    main()
