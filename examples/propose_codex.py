#!/usr/bin/env python3
"""Optional trusted JSON proposer using an already configured Codex CLI.

Run through ``btcbench research auto`` for campaign deadlines. Codex inherits
the user's CLI configuration/authentication and proposes source in read-only,
ephemeral mode. No model or API call is required by the benchmark itself.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile


MAX_SOURCE_BYTES = 262144
MAX_RESPONSE_BYTES = 2 * MAX_SOURCE_BYTES
OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "source": {"type": "string", "description": "Complete single-file Python solver source"},
        "hypothesis": {"type": "string", "description": "Mechanism and expected measurable effect"},
    },
    "required": ["source", "hypothesis"],
    "additionalProperties": False,
}
PROMPT = """Propose one candidate for the supplied Bitcoin cryptanalysis research campaign.
Use the incumbent, exact task, public development cases and previous observations
below. The benchmark controller will execute and score your returned source.

Work read-only: do not modify files, execute proposed solvers, change the evaluator,
run git resets, or change configuration. You may inspect repository code if useful.
Return only the structured JSON response required by the output schema.

The source must be one complete Python solver using the existing JSON stdio
protocol, with only standard-library and pinned btcbench imports. Solver source
must not read local files or external data, use dynamic imports or network calls,
hardcode development answers, or change benchmark definitions. Charge all setup
and explain the proposed mechanism in the hypothesis. Keep complexity claims
separate from implementation speed. Source must fit 256 KiB; the hypothesis must
contain 1 to 8192 characters. Propose a substantive change, not a cosmetic retry.

REQUEST_JSON:
"""


class AdapterError(ValueError):
    """A failed CLI invocation or invalid structured response."""


def _reject_constant(value):
    raise AdapterError(f"Non-finite JSON value is unsupported: {value}")


def propose(request, codex_bin="codex", model=None, profile=None):
    if not isinstance(request, dict) or request.get("schema") != "btcbench-proposal-v1":
        raise AdapterError("Expected one btcbench-proposal-v1 request on stdin")
    if not isinstance(request.get("incumbent_source"), str) or not request["incumbent_source"].strip():
        raise AdapterError("Request must contain nonempty incumbent_source")
    if not isinstance(request.get("config"), dict):
        raise AdapterError("Request must contain a campaign config object")
    prompt = PROMPT + json.dumps(request, ensure_ascii=False, allow_nan=False) + "\n"
    with tempfile.TemporaryDirectory(prefix="btcbench-codex-") as temporary:
        schema_path = Path(temporary) / "response-schema.json"
        response_path = Path(temporary) / "response.json"
        schema_path.write_text(json.dumps(OUTPUT_SCHEMA), encoding="utf-8")
        command = [codex_bin, "exec", "--sandbox", "read-only", "--ephemeral",
                   "--color", "never", "--output-schema", str(schema_path),
                   "--output-last-message", str(response_path)]
        if model:
            command.extend(["--model", model])
        if profile:
            command.extend(["--profile", profile])
        command.append("-")
        try:
            # Inherit the controller's process group so its deadline also kills
            # this CLI and its descendants. Preserve existing CLI configuration.
            result = subprocess.run(command, input=prompt, text=True, encoding="utf-8",
                                    stdout=sys.stderr, stderr=sys.stderr, check=False)
        except OSError as exc:
            raise AdapterError(f"Could not launch Codex CLI {codex_bin!r}: {exc}") from exc
        if result.returncode:
            raise AdapterError(f"Codex exited with status {result.returncode}; see stderr diagnostics")
        if not response_path.is_file():
            raise AdapterError("Codex did not write its structured final response")
        with response_path.open("rb") as stream:
            raw = stream.read(MAX_RESPONSE_BYTES + 1)
        if len(raw) > MAX_RESPONSE_BYTES:
            raise AdapterError("Codex response exceeds the proposal output limit")
        try:
            proposal = json.loads(raw, parse_constant=_reject_constant)
        except (json.JSONDecodeError, UnicodeError) as exc:
            raise AdapterError("Codex final response was not valid JSON") from exc
    if not isinstance(proposal, dict) or set(proposal) != {"source", "hypothesis"}:
        raise AdapterError("Codex response must contain exactly source and hypothesis")
    source, hypothesis = proposal["source"], proposal["hypothesis"]
    if not isinstance(source, str) or not source.strip() or len(source.encode("utf-8")) > MAX_SOURCE_BYTES:
        raise AdapterError("Codex source must be nonempty Python text of at most 256 KiB")
    if not isinstance(hypothesis, str) or not hypothesis.strip() or len(hypothesis) > 8192:
        raise AdapterError("Codex hypothesis must contain 1 to 8192 characters")
    return proposal


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codex-bin", default="codex", help="Executable name or path; no shell arguments")
    parser.add_argument("--model", help="Optional model override; otherwise use the existing Codex configuration")
    parser.add_argument("--profile", help="Optional existing Codex profile")
    args = parser.parse_args(argv)
    try:
        request = json.load(sys.stdin, parse_constant=_reject_constant)
        proposal = propose(request, args.codex_bin, args.model, args.profile)
        encoded = json.dumps(proposal, ensure_ascii=False, allow_nan=False)
        if len((encoded + "\n").encode("utf-8")) > MAX_RESPONSE_BYTES:
            raise AdapterError("Encoded proposal exceeds the controller output limit")
        print(encoded)
    except (ValueError, OSError, UnicodeError) as exc:
        print(f"Codex proposer: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
