"""Bounded subprocess execution and reference verification.

This is a measurement harness, NOT a sandbox. Run untrusted implementations in
a disposable no-secret container/VM. Reference verification remains outside it.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import platform
import signal
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone

from . import __version__
from .protocol import ALGORITHMS, PROTOCOL_VERSION, RESULT_SCHEMA, canonical, digest, validate_suite, verify

MAX_OUTPUT = 1_048_576


def source_digest() -> str:
    root = Path(__file__).parent
    h = hashlib.sha256()
    for path in sorted(root.glob("*.py")):
        h.update(path.name.encode())
        h.update(b"\0")
        h.update(path.read_bytes())
        h.update(b"\0")
    return h.hexdigest()


def machine() -> dict:
    cpu = platform.processor() or platform.machine()
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    return {"system": platform.system(), "release": platform.release(),
            "machine": platform.machine(), "cpu": cpu,
            "logical_cpus": os.cpu_count(), "python": platform.python_version()}


def _limits(timeout: float, memory_mb: int):
    def apply():
        import resource
        resource.setrlimit(resource.RLIMIT_FSIZE, (MAX_OUTPUT, MAX_OUTPUT))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        resource.setrlimit(resource.RLIMIT_CPU, (math.ceil(timeout) + 1, math.ceil(timeout) + 2))
        if memory_mb:
            resource.setrlimit(resource.RLIMIT_AS, (memory_mb * 1048576, memory_mb * 1048576))
    return apply


def execute(command: list[str], request: dict, timeout: float, memory_mb: int = 1024,
            cwd: str | Path | None = None) -> dict:
    if not command or timeout <= 0 or not math.isfinite(timeout) or memory_mb < 0:
        raise ValueError("Need a command, positive finite timeout and nonnegative memory limit")
    env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "WINDIR", "LANG", "LC_ALL") if k in os.environ}
    env["PYTHONHASHSEED"] = "0"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    status, response, detail = "protocol-error", None, ""
    started = time.perf_counter()
    with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
        kwargs = {"start_new_session": True} if os.name == "posix" else {}
        if sys.platform.startswith("linux"):
            kwargs["preexec_fn"] = _limits(timeout, memory_mb)
        try:
            process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=stdout, stderr=stderr,
                                       env=env, cwd=cwd, **kwargs)
            try:
                process.communicate((canonical(request) + "\n").encode(), timeout=timeout)
                status = "completed" if process.returncode == 0 else "error"
            except subprocess.TimeoutExpired:
                status = "timeout"
            finally:
                # Clean up descendants even if the direct child exits first.
                if os.name == "posix":
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                elif process.poll() is None:
                    process.kill()
                process.wait()
            elapsed = time.perf_counter() - started
            stdout.seek(0)
            raw = stdout.read(MAX_OUTPUT + 1)
            stderr.seek(0)
            detail = stderr.read(2048).decode(errors="replace")
            if status == "completed":
                if len(raw) > MAX_OUTPUT:
                    status, detail = "protocol-error", "Solver output exceeds limit"
                else:
                    try:
                        response = json.loads(raw, parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))
                        if not isinstance(response, dict) or "answer" not in response:
                            raise ValueError("Response must be an object containing answer")
                        if not isinstance(response.get("metrics", {}), dict):
                            raise ValueError("metrics must be an object")
                    except (ValueError, TypeError, UnicodeError) as exc:
                        status, detail, response = "protocol-error", str(exc), None
        except OSError as exc:
            elapsed = time.perf_counter() - started
            status, detail = "error", str(exc)
    return {"process_status": status, "wall_seconds": elapsed,
            "response": response, "diagnostic": detail[:2048]}


def run_suite(suite: dict, budget: int = 1000000, timeout: float = 5,
              algorithm: str = "all", command: list[str] | None = None,
              solver_name: str | None = None, tracks: list[str] | None = None,
              memory_mb: int = 1024, progress=None, submission: dict | None = None,
              cwd: str | Path | None = None) -> dict:
    validate_suite(suite)
    if type(budget) is not int or budget < 1:
        raise ValueError("Budget must be positive")
    if tracks and any(track not in ALGORITHMS for track in tracks):
        raise ValueError("Unknown track filter")
    if command and not solver_name:
        raise ValueError("External solver needs a name")
    records = []
    trial_plan = []
    for challenge in suite["cases"]:
        if tracks and challenge["track"] not in tracks:
            continue
        names = (solver_name,) if command else ALGORITHMS[challenge["track"]]
        if not command and algorithm != "all":
            names = tuple(a for a in names if a == algorithm)
        trial_plan.extend({"case_id": challenge["case_id"], "solver": name} for name in names)
    for challenge in suite["cases"]:
        track = challenge["track"]
        if tracks and track not in tracks:
            continue
        algorithms = (solver_name,) if command else ALGORITHMS[track]
        if not command and algorithm != "all":
            algorithms = tuple(a for a in algorithms if a == algorithm)
        for name in algorithms:
            cmd = command or [sys.executable, "-m", "btcbench.worker", name]
            measured = execute(cmd, {"protocol_version": PROTOCOL_VERSION,
                                    "challenge": challenge, "budget": budget}, timeout, memory_mb, cwd=cwd)
            response = measured["response"] or {}
            answer = response.get("answer")
            checked = verify(challenge, answer)
            status = measured["process_status"]
            if status == "completed":
                status = "solved" if checked else ("unsolved" if answer is None else "invalid")
            record = {"case_id": challenge["case_id"], "track": track,
                      "parameters": challenge["parameters"], "solver": name,
                      "status": status, "verified": status == "solved",
                      "wall_seconds": measured["wall_seconds"],
                      "declared_metrics": response.get("metrics", {}),
                      "answer": answer}
            if measured["diagnostic"]:
                record["diagnostic"] = measured["diagnostic"]
            records.append(record)
            if progress:
                progress(record)
    if not records:
        raise ValueError("No cases match the selected track/algorithm")
    return {"schema": RESULT_SCHEMA, "created_at": datetime.now(timezone.utc).isoformat(),
            "benchmark_version": __version__, "harness_sha256": source_digest(),
            "suite": suite, "machine": machine(),
            "settings": {"budget": budget, "timeout_seconds": timeout, "memory_mb": memory_mb,
                         "execution": "fresh process per case; startup included; no security sandbox"},
            "selection": {"algorithm": algorithm, "tracks": tracks, "external": bool(command)},
            "trial_plan": trial_plan,
            "measurement_status": "local-unreviewed",
            "solver_metadata": submission or {"kind": "reference-baseline" if not command else "external",
                                              "command": command or "python -m btcbench.worker ALGORITHM"},
            "records": records}


def audit_results(result: dict) -> dict:
    """Recheck witnesses and bookkeeping, without executing solver code.

    This cannot authenticate claimed timings, failure histories, or machine data.
    """
    if not isinstance(result, dict) or result.get("schema") != RESULT_SCHEMA:
        raise ValueError("Unsupported results schema")
    validate_suite(result["suite"])
    cases = {c["case_id"]: c for c in result["suite"]["cases"]}
    settings = result.get("settings", {})
    timeout = settings.get("timeout_seconds")
    if not isinstance(timeout, (int, float)) or isinstance(timeout, bool) or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("Invalid recorded timeout")
    if type(settings.get("budget")) is not int or settings["budget"] < 1:
        raise ValueError("Invalid recorded budget")
    seen = set()
    plan = result.get("trial_plan")
    if not isinstance(plan, list) or not plan:
        raise ValueError("Missing trial plan")
    expected = {(item["case_id"], item["solver"]) for item in plan}
    if len(expected) != len(plan) or any(case not in cases for case, _ in expected):
        raise ValueError("Invalid trial plan")
    statuses = {"solved", "unsolved", "invalid", "timeout", "error", "protocol-error"}
    solved = 0
    for record in result["records"]:
        case_id, solver = record["case_id"], record["solver"]
        if case_id not in cases or not isinstance(solver, str) or not solver:
            raise ValueError("Unknown case or missing solver name")
        if (case_id, solver) in seen:
            raise ValueError("Duplicate case/solver record")
        seen.add((case_id, solver))
        challenge = cases[case_id]
        if record["track"] != challenge["track"] or record["parameters"] != challenge["parameters"]:
            raise ValueError("Record parameters disagree with challenge")
        wall = record["wall_seconds"]
        if isinstance(wall, bool) or not isinstance(wall, (int, float)) or not math.isfinite(wall) or wall < 0:
            raise ValueError("Invalid recorded wall time")
        if record["status"] not in statuses:
            raise ValueError("Invalid status")
        ok = verify(challenge, record.get("answer"))
        if record["status"] == "solved" and not ok:
            raise ValueError("Claimed solution failed independent verification")
        if type(record.get("verified")) is not bool or record["verified"] != (record["status"] == "solved"):
            raise ValueError("Inconsistent verification flag")
        if record["status"] == "unsolved" and record.get("answer") is not None:
            raise ValueError("Unsolved record unexpectedly contains an answer")
        solved += record["status"] == "solved"
    if not result["records"]:
        raise ValueError("Empty result set")
    if seen != expected:
        raise ValueError("Results do not match the complete declared trial plan")
    return {"records": len(result["records"]), "valid_solutions": solved,
            "note": "Witnesses rechecked; runtime and provenance still require maintainer rerun."}
