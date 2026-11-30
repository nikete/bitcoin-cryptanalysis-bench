"""Versioned ingestion, current-record reconciliation and forecast view assembly.

Upstream records are data, never executable code. A complete successful snapshot
replaces its source scope; a failed/partial fetch cannot erase prior evidence.
Current records and superseded revisions use deterministic gzip for a small repo.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import tempfile

from .forecast import forecast_series
from .transfer import assess_transfer
from .upstream import collect

SCHEMA = "btc-observatory-ledger-v1"
ROOT = Path(__file__).resolve().parents[1]
_TRANSACTION_DIRECTORY = ".ledger-transaction"
_TRANSACTION_SCHEMA = "btc-observatory-ledger-transaction-v1"
_LEDGER_FILES = ("revisions.jsonl.gz", "observations.json.gz", "current.json")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat()


def read_json(path):
    path = Path(path)
    raw = gzip.decompress(path.read_bytes()) if path.suffix == ".gz" else path.read_bytes()
    return json.loads(raw, parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


def write(path, value, compact=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(value, bytes):
        raw = value
    elif isinstance(value, str):
        raw = value.encode()
    else:
        raw = (canonical(value) if compact else json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)).encode() + b"\n"
    if path.suffix == ".gz":
        raw = gzip.compress(raw, compresslevel=9, mtime=0)
    if path.exists() and path.read_bytes() == raw:
        return
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _sync_directory(path):
    """Make directory entries durable along with the already-fsynced files."""
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _recover_ledger(directory):
    """Finish a committed write-ahead transaction before exposing its ledger.

    Before intent.json exists, staging cannot change the published ledger. Once
    that marker is durable, every file is recoverable either in staging or at
    its final path. Check all bytes before advancing, then publish the manifest
    last. Repeating recovery after another interruption is safe. This protocol
    assumes one writer, as enforced by the scheduled refresh workflow.
    """
    directory = Path(directory)
    staging = directory / _TRANSACTION_DIRECTORY
    marker = staging / "intent.json"
    if not marker.exists():
        return
    intent = read_json(marker)
    files = intent.get("files") if isinstance(intent, dict) else None
    if (not isinstance(intent, dict) or intent.get("schema") != _TRANSACTION_SCHEMA
            or not isinstance(files, list) or len(files) != len(_LEDGER_FILES)
            or any(not isinstance(item, dict) or item.get("name") != name
                   or not isinstance(item.get("sha256"), str)
                   or len(item["sha256"]) != 64
                   or any(c not in "0123456789abcdef" for c in item["sha256"])
                   for item, name in zip(files, _LEDGER_FILES))):
        raise ValueError("Invalid pending ledger transaction; published data was not changed")
    # A missing staging file is valid only when its exact bytes have already
    # been moved into place by this same transaction.
    for item in files:
        staged = staging / item["name"]
        available = staged if staged.exists() else directory / item["name"]
        if not available.is_file() or hashlib.sha256(available.read_bytes()).hexdigest() != item["sha256"]:
            raise ValueError("Pending ledger transaction is incomplete or corrupt; recovery stopped")
    for item in files:
        staged = staging / item["name"]
        if staged.exists():
            os.replace(staged, directory / item["name"])
            _sync_directory(directory)
            _sync_directory(staging)
    marker.unlink()
    _sync_directory(staging)
    staging.rmdir()
    _sync_directory(directory)


def load_ledger(directory):
    directory = Path(directory)
    _recover_ledger(directory)
    path = directory / "current.json"
    if not path.exists():
        return {"schema": SCHEMA, "observations": [], "challenges": [], "sources": [], "errors": []}
    ledger = read_json(path)
    if ledger.get("schema") != SCHEMA:
        raise ValueError("Unsupported observatory ledger schema")
    archive = directory / "observations.json.gz"
    rows = read_json(archive)
    if digest(rows) != ledger["observations_sha256"] or len(rows) != ledger["observation_count"]:
        raise ValueError("Observation archive does not match the readable manifest")
    ledger["observations"] = rows
    return ledger


def merge_snapshot(previous, snapshot, as_of):
    """Revisions replace stable record keys, including withdrawals/rejections."""
    scopes = {s["benchmark_id"] for s in snapshot["sources"]
              if s.get("benchmark_id") and s.get("success") and s.get("complete")}
    # Quarantine a failed scope as a whole: a partial parse must not overwrite
    # a good status or switch its protected evaluator metadata.
    incoming = [r for r in snapshot.get("observations", []) if r.get("benchmark_id") in scopes]
    if not all(isinstance(row, dict) and isinstance(row.get("record_key"), str)
               and isinstance(row.get("observation_id"), str) for row in incoming):
        raise ValueError("Observation identity is missing")
    if len({r["record_key"] for r in incoming}) != len(incoming):
        raise ValueError("Duplicate record keys in a source snapshot")
    old = {row["record_key"]: row for row in previous["observations"]}
    new = dict(old)
    incoming_keys = {row["record_key"] for row in incoming}
    events = []
    for key, row in old.items():
        if row["benchmark_id"] in scopes and key not in incoming_keys:
            del new[key]
            events.append({"kind": "withdrawn", "record_key": key, "previous": row,
                           "reason": "Absent from a complete authoritative source snapshot"})
    for row in incoming:
        key = row["record_key"]
        prior = old.get(key)
        if prior is None:
            events.append({"kind": "added", "record_key": key, "observation_id": row["observation_id"]})
        elif prior["observation_id"] != row["observation_id"]:
            events.append({"kind": "revised", "record_key": key, "previous": prior,
                           "observation_id": row["observation_id"]})
        new[key] = row
    sources = {s["source_id"]: s for s in previous.get("sources", [])}
    for source in snapshot["sources"]:
        prior = sources.get(source["source_id"], {})
        current = dict(source)
        current["last_successful_at"] = (source.get("fetched_at") if source.get("success") and source.get("complete")
                                         else prior.get("last_successful_at"))
        sources[source["source_id"]] = current
    challenges = {c["benchmark_id"]: c for c in previous.get("challenges", [])}
    challenges.update({c["benchmark_id"]: c for c in snapshot.get("challenges", []) if c["benchmark_id"] in scopes})
    errors = snapshot.get("errors", [])
    ledger = {"schema": SCHEMA, "as_of": as_of, "updated_at": now(),
              "observations": sorted(new.values(), key=lambda row: (row["series_id"], row["date"], row["record_key"])),
              "sources": sorted(sources.values(), key=lambda source: source["source_id"]),
              "challenges": sorted(challenges.values(), key=lambda c: c["benchmark_id"]), "errors": errors,
              "status": "partial" if errors or any(not s.get("complete") for s in sources.values()) else "complete",
              "refresh_changes": dict(Counter(e["kind"] for e in events))}
    return ledger, events


def _evidence(row, kind):
    if kind == "human":
        return row["status"] == "accepted" and row["evidence_kind"] == "human-reviewed-analytic-claim"
    if kind == "executed":
        return row["status"] in {"accepted", "evaluated"} and row["evidence_kind"] == "executed-circuit-evaluator"
    if kind == "published":
        return row["status"] in {"accepted", "ai-qualified"} and row["evidence_kind"] in {
            "human-reviewed-analytic-claim", "ai-reviewed-analytic-claim", "upstream-accepted-analytic-claim"}
    return False


def _budget(row, view):
    ceiling = view.get("cost_ceiling_log2")
    if ceiling is None:
        return True
    cost = row.get("details", {}).get("normalized_time_memory_log2")
    return type(cost) in (int, float) and math.isfinite(cost) and cost <= ceiling


def _forecast_row(row):
    return {"date": row["date"], "value": row["value"], "source_id": row["observation_id"]}


def build_forecasts(ledger, config, as_of=None):
    as_of = as_of or ledger["as_of"]
    views = []
    for view in config["views"]:
        rows = [r for r in ledger["observations"] if r["series_id"] == view["series_id"] and r["date"] <= as_of]
        benchmark_id = view.get("benchmark_id")
        if benchmark_id is None:
            ids = {r["benchmark_id"] for r in rows}
            if len(ids) > 1:
                raise ValueError("A forecast view must select exactly one benchmark_id")
            benchmark_id = next(iter(ids), None)
        challenge = next((c for c in ledger["challenges"] if c["benchmark_id"] == benchmark_id), {})
        if benchmark_id is not None:
            rows = [r for r in rows if r["benchmark_id"] == benchmark_id]
        active = set(challenge.get("current_cohort_ids", []))
        current = [r for r in rows if r["cohort_id"] in active]
        # Select a current contract using broadly qualified records BEFORE the
        # display's human-only or resource-budget filter. Never silently fall
        # back to an older evaluator because it has nicer evidence.
        candidates = [r for r in current if _evidence(r, "published") or _evidence(r, "executed")] or current
        cohort = max(candidates, key=lambda r: (r["evidence_available_at"], r["cohort_id"]))["cohort_id"] if candidates else "no-current-observed-cohort"
        selected = [r for r in current if r["cohort_id"] == cohort and _evidence(r, view["evidence_filter"]) and _budget(r, view)]
        context = [r for r in rows if r["cohort_id"] != cohort and _evidence(r, view["evidence_filter"]) and _budget(r, view)]
        baseline = view["baseline_value"]
        unit = rows[0]["unit"] if rows else ("log2(SHA256d-evaluations)" if view.get("coverage_gap") else "declared metric units")
        direction = rows[0]["direction"] if rows else "lower"
        if view["series_id"].endswith(":rounds"):
            direction, unit = "higher", "rounds"
        warnings = list(challenge.get("warnings", []))
        if not selected:
            warnings.append("No qualifying observations in this current evidence cohort: the stated baseline and zero pace are explicit fallbacks.")
        if context:
            warnings.append(f"{len(context)} older/incompatible-cohort observations are retained as context, excluded from the fit.")
        if any(r.get("details", {}).get("comparability") == "unverified-evaluator-history" for r in selected):
            warnings.append("Pooling the legacy circuit history assumes evaluator comparability; the upstream API cannot verify that assumption.")
        source = next((s for s in ledger["sources"] if s.get("benchmark_id") == challenge.get("benchmark_id")), {})
        view_as_of = as_of
        if source and not source.get("complete"):
            warnings.append("The latest source snapshot is incomplete or failed; retained data may be stale.")
            if source.get("last_successful_at"):
                view_as_of = min(as_of, source["last_successful_at"][:10])
                selected = [r for r in selected if r["date"] <= view_as_of]
        if view.get("coverage_gap"):
            warnings.append(view["claim_scope"])
        series = {"series_id": view["view_id"], "cohort_id": cohort,
                  "metric_version": "upstream-normalized-v1:" + cohort, "direction": direction, "unit": unit,
                  "baseline_value": baseline, "scenario_threshold": view["scenario_threshold"],
                  "threshold_kind": view["threshold_kind"], "threshold_label": view["threshold_label"],
                  "observations": [_forecast_row(row) for row in selected]}
        forecast = forecast_series(series, as_of=view_as_of, policy=config.get("forecast_policy"))
        views.append({**view, "forecast": forecast, "selected_observation_ids": [r["observation_id"] for r in selected],
                      "context_points": [{**_forecast_row(r), "evidence_kind": r["evidence_kind"], "cohort_id": r["cohort_id"]}
                                         for r in context],
                      "warnings": warnings, "challenge": challenge,
                      "source_data_complete": source.get("complete", False)})
    return {"schema": "btc-observatory-forecasts-v1", "as_of": as_of, "updated_at": ledger["updated_at"],
            "config_sha256": digest(config), "observations_sha256": digest(ledger["observations"]),
            "status": ledger["status"], "assumptions": config["assumptions"], "views": views}


def build_transfers(ledger):
    """Retain every frontier improvement as a source-attributed research lead.

    Non-record evaluated points remain in the observation archive, including
    circuit qubit/Toffoli components. No source code or claimed local score is
    imported by this function.
    """
    best, leads = {}, []
    eligibility = Counter()
    for row in sorted(ledger["observations"], key=lambda r: (r["date"], r["evidence_available_at"], r["observation_id"])):
        assessment = assess_transfer(row)
        eligibility[assessment.get("production_claim_kind") or "unclassified"] += 1
        key = (row["series_id"], row["cohort_id"], row["evidence_kind"])
        oriented = row["value"] if row["direction"] == "higher" else -row["value"]
        if row["status"] not in {"accepted", "evaluated", "ai-qualified"} or oriented <= best.get(key, -math.inf):
            continue
        best[key] = oriented
        leads.append({"observation_id": row["observation_id"], "date": row["date"],
                      "project": row["project"], "series_id": row["series_id"], "cohort_id": row["cohort_id"],
                      "value": row["value"], "unit": row["unit"], "status": row["status"],
                      "source": row["source"], "assessment": assessment})
    return {"schema": "btc-observatory-transfer-queue-v1", "as_of": ledger["as_of"],
            "policy": "Automatically import attributed metrics and scope-preserving projections; local execution and code reuse require separate verification and license review.",
            "all_observation_scope_counts": dict(eligibility), "frontier_improvements": leads,
            "local_leaderboard_changes": 0}


def persist_ledger(directory, ledger, events):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    _recover_ledger(directory)
    history_path = directory / "revisions.jsonl.gz"
    old_history = gzip.decompress(history_path.read_bytes()).decode() if history_path.exists() else ""
    additions = [canonical({"observed_at": ledger["updated_at"], **e}) + "\n" for e in events]
    manifest = {k: v for k, v in ledger.items() if k != "observations"}
    manifest.update(observation_count=len(ledger["observations"]), observations_file="observations.json.gz",
                    observations_sha256=digest(ledger["observations"]),
                    evidence_counts=dict(Counter(r["evidence_kind"] for r in ledger["observations"])),
                    status_counts=dict(Counter(r["status"] for r in ledger["observations"])))
    staging = directory / _TRANSACTION_DIRECTORY
    # An unmarked directory is abandoned preparation, never a published commit.
    # Completed transactions remove their staging directory; no snapshots accrue.
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir()
    write(staging / "revisions.jsonl.gz", old_history + "".join(additions))
    write(staging / "observations.json.gz", ledger["observations"], compact=True)
    write(staging / "current.json", manifest)
    intent = {"schema": _TRANSACTION_SCHEMA,
              "files": [{"name": name, "sha256": hashlib.sha256((staging / name).read_bytes()).hexdigest()}
                        for name in _LEDGER_FILES]}
    _sync_directory(staging)
    _sync_directory(directory)
    write(staging / "intent.json", intent)
    _sync_directory(staging)
    _recover_ledger(directory)


def refresh(config, data_dir, cache_dir, as_of=None, snapshot=None):
    as_of = as_of or datetime.now(timezone.utc).date().isoformat()
    incoming = snapshot if snapshot is not None else collect(config, cache_dir, as_of=as_of)
    previous = load_ledger(data_dir)
    ledger, events = merge_snapshot(previous, incoming, as_of)
    forecasts = build_forecasts(ledger, config)
    transfers = build_transfers(ledger)
    # Validate/derive everything before publishing a new readable manifest.
    persist_ledger(data_dir, ledger, events)
    write(Path(data_dir) / "forecasts.json", forecasts)
    write(Path(data_dir) / "transfers.json.gz", transfers, compact=True)
    return ledger, forecasts, transfers
