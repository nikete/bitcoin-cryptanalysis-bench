"""Read-only Yukon ingestion: public JSON in, numeric/provenance records out.

No upstream programs, claim text, installers, or source files are executed or
imported. Raw public responses live in the caller's ignored cache; observations
contain only bounded metadata, dates and numbers. Fetch failures return explicit
incomplete source manifests so callers can retain their previous good snapshot.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, time, timezone
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import re
import tempfile
import urllib.error
import urllib.parse
import urllib.request

VERSION = "yukon-observations-v1"
HOSTS = {"api.yukon.org", "api.ecdsa.fail"}
PROJECT_REPOSITORIES = {
    "ecdsafail": {"https://github.com/Layr-Labs/ecdsafail-challenge"},
    "curvesmash": {"https://github.com/Layr-Labs/curvesma.sh"},
    "hashsmash": {"https://github.com/Layr-Labs/hash-smash", "https://github.com/Layr-Labs/hash-smash-pareto"},
}
DEFAULT_TARGETS = [
    {"project": "ecdsafail", "benchmark_id": "1ffb695a-309b-46b6-a728-2f97d8c7be74"},
    {"project": "curvesmash", "benchmark_id": "3cd7f30b-4288-4174-b09e-666853c0ca14"},
    {"project": "hashsmash", "benchmark_id": "29c9499d-9f4d-47e6-b99f-c8424cc534a5"},
]


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _sha(value):
    return hashlib.sha256(value if isinstance(value, bytes) else _json(value).encode()).hexdigest()


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _object(value):
    return value if isinstance(value, dict) else {}


def _stamp(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            return None
        return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    except ValueError:
        return None


def _first_stamp(*values):
    return next((stamp for value in values if (stamp := _stamp(value))), None)


def _cutoff(value):
    if value is None:
        return None
    if isinstance(value, str) and len(value) == 10:
        value = datetime.combine(date.fromisoformat(value), time.max, timezone.utc)
    elif isinstance(value, date) and not isinstance(value, datetime):
        value = datetime.combine(value, time.max, timezone.utc)
    elif isinstance(value, str):
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if not isinstance(value, datetime) or value.tzinfo is None:
        raise ValueError("as_of must be a UTC date or timezone-aware datetime")
    return value.astimezone(timezone.utc)


def _atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _check_url(url):
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname not in HOSTS or parsed.username or parsed.password or parsed.port not in (None, 443):
        raise ValueError("Only the public HTTPS Yukon/ECDSA.Fail API hosts are supported")
    if not re.fullmatch(r"/api/benchmarks(?:/[0-9a-f-]{36}/submissions)?", parsed.path) or parsed.query or parsed.fragment:
        raise ValueError("Only public benchmark JSON endpoints are supported")


class _PublicRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, url):
        _check_url(url)
        return super().redirect_request(request, fp, code, message, headers, url)


def _fetch_json(url, cache_dir, timeout=45, max_bytes=134217728):
    """One bounded GET, optionally conditional; preserve content-addressed bytes."""
    _check_url(url)
    cache_dir = Path(cache_dir)
    pointer = cache_dir / "requests" / (_sha(url) + ".json")
    old = {}
    if pointer.exists():
        old = json.loads(pointer.read_text())
    headers = {"User-Agent": "bitcoin-cryptanalysis-observatory/1.0", "Accept": "application/json"}
    if old.get("etag"):
        headers["If-None-Match"] = old["etag"]
    request = urllib.request.Request(url, headers=headers)
    fetched = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    opener = urllib.request.build_opener(_PublicRedirect())
    try:
        with opener.open(request, timeout=timeout) as response:
            kind = response.headers.get("Content-Type", "").split(";", 1)[0].strip()
            if kind != "application/json" and not kind.endswith("+json"):
                raise ValueError(f"Unexpected API content type: {kind}")
            raw = response.read(max_bytes + 1)
            etag = response.headers.get("ETag")
    except urllib.error.HTTPError as exc:
        if exc.code != 304 or not old.get("raw_path"):
            raise
        with gzip.open(cache_dir / old["raw_path"], "rb") as stream:
            raw = stream.read(max_bytes + 1)
        if _sha(raw) != old["raw_sha256"]:
            raise ValueError("Conditional-response cache content hash mismatch")
        etag = old.get("etag")
    if len(raw) > max_bytes:
        raise ValueError(f"API response exceeds {max_bytes} byte cap")
    document = json.loads(raw, parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))
    raw_sha = _sha(raw)
    raw_path = "raw/" + raw_sha + ".json.gz"
    if not (cache_dir / raw_path).exists():
        _atomic(cache_dir / raw_path, gzip.compress(raw, compresslevel=6, mtime=0))
    manifest = {"api_url": url, "fetched_at": fetched, "raw_sha256": raw_sha,
                "raw_path": raw_path, "bytes": len(raw), "etag": etag}
    _atomic(pointer, (_json(manifest) + "\n").encode())
    return document, manifest


def _evidence(row, project):
    evaluation = _object(row.get("evaluation"))
    human = _object(evaluation.get("human"))
    scores = _object(evaluation.get("scores"))
    score_evidence = _object(scores.get("evidence"))
    validity = _object(evaluation.get("validity"))
    valid = validity.get("valid", _object(row.get("judgment")).get("valid"))
    published = _first_stamp(evaluation.get("publishedAt"), row.get("scorePublishedAt"), score_evidence.get("evaluatedAt"))
    human_date = _stamp(human.get("reviewedAt"))
    if project == "ecdsafail":
        if row.get("status") == "accepted" or row.get("promotionStatus") == "promoted":
            status = "accepted"
        elif row.get("rejectionReason") == "score did not improve current best" and _number(row.get("officialScore")):
            status = "evaluated"
        else:
            status = "rejected"
        return status, "executed-circuit-evaluator", published, evaluation, score_evidence
    if human.get("decision") == "reject" or row.get("status") in {"rejected", "failed", "cancelled"} or valid is False:
        return "rejected", "rejected-analytic-claim", human_date or published, evaluation, score_evidence
    if human.get("decision") == "accept":
        # Never backdate a human qualification to the earlier AI publication.
        return "accepted", "human-reviewed-analytic-claim", human_date, evaluation, score_evidence
    if row.get("status") == "accepted":
        return "accepted", "upstream-accepted-analytic-claim", _first_stamp(row.get("promotionFinishedAt"), published), evaluation, score_evidence
    if valid is True:
        return "ai-qualified", "ai-reviewed-analytic-claim", published, evaluation, score_evidence
    return "unqualified", "unqualified-analytic-claim", published, evaluation, score_evidence


def normalize_benchmark(benchmark, rows, project, raw_sha256, api_url, as_of=None, include_rejected=True,
                        catalog_raw_sha256=None):
    """Pure parser used by tests and collection; never interprets claim text."""
    if project not in PROJECT_REPOSITORIES or benchmark.get("sourceUrl") not in PROJECT_REPOSITORIES[project]:
        raise ValueError("Benchmark repository does not match the explicitly supported project")
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise ValueError("Expected the API's complete submissions list")
    row_ids = [row.get("id") for row in rows]
    if any(not isinstance(ident, str) or not ident for ident in row_ids) or len(row_ids) != len(set(row_ids)):
        raise ValueError("Submission identities must be nonempty and unique")
    cutoff = _cutoff(as_of)
    observations, errors = [], []
    bid = benchmark["id"]
    track = "point-add" if project == "ecdsafail" else benchmark.get("trackName")
    if not isinstance(track, str) or not track:
        raise ValueError("Missing track identity")
    active = benchmark.get("activeEvaluationId")
    current_cohorts = set()

    def add(row, metric, suffix, value, unit, scale, details, status, evidence_kind, available, evaluation, evidence):
        if not _number(value) or available is None:
            return
        if cutoff is not None and datetime.fromisoformat(available.replace("Z", "+00:00")) > cutoff:
            return
        if not include_rejected and status in {"rejected", "unqualified"}:
            return
        metrics = _object(row.get("officialMetrics"))
        evaluation_id = row.get("evaluationId") or evaluation.get("evaluationId") or evidence.get("evaluatorId")
        cohort = {"benchmark_id": bid, "evaluation_id": evaluation_id or "legacy-unversioned",
                  "validity_version": evaluation.get("validityVersionId") or evidence.get("policyVersionId"),
                  "cost_model": metrics.get("costModelId"), "scoring_policy": metrics.get("scoringPolicyId"),
                  "scoring_policy_sha256": metrics.get("scoringPolicySha256"),
                  "qualification_policy": metrics.get("qualificationPolicy"), "metric": metric}
        if project == "hashsmash" and metric != "rounds":
            cohort.update(target_profile=metrics.get("targetProfile"), target_sha256=metrics.get("targetConfigSha256"),
                          judge_sha256=metrics.get("judgeConfigSha256"))
        cohort_id = project + ":" + _sha(cohort)[:24]
        if evaluation_id == active:
            current_cohorts.add(cohort_id)
        commit = row.get("evaluatedCommitSha") or evidence.get("commitSha") or row.get("submissionCommitSha") or row.get("promotedSourceRef")
        if commit is not None and (not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40,64}", commit)):
            raise ValueError("Malformed public source commit identity")
        series_id = project + ":" + track + ":" + suffix
        source = {"url": row.get("_source_url", api_url), "repository": benchmark["sourceUrl"], "commit": commit,
                  "submission_id": row["id"], "evaluation_id": evaluation_id,
                  "evaluation_source_ref": row.get("evaluationSourceRef") or evidence.get("sourceRef"),
                  "validity_version_id": evaluation.get("validityVersionId"),
                  "policy_version_id": evidence.get("policyVersionId"),
                  "score_published_at": _first_stamp(evaluation.get("publishedAt"), row.get("scorePublishedAt")),
                  "evaluated_at": _stamp(evidence.get("evaluatedAt")),
                  "human_reviewed_at": _stamp(_object(evaluation.get("human")).get("reviewedAt"))}
        record_key = _sha({"provider": "yukon", "benchmark_id": bid, "submission_id": row["id"], "series_id": series_id})
        observation = {"record_key": record_key, "project": project, "benchmark_id": bid, "track": track,
                       "series_id": series_id, "cohort_id": cohort_id, "date": available[:10],
                       "evidence_available_at": available, "updated_at": _stamp(row.get("updatedAt")) or available,
                       "value": value, "direction": "higher" if metric == "rounds" else "lower",
                       "unit": unit, "metric": metric, "metric_scale": scale,
                       "evidence_kind": evidence_kind, "status": status, "source": source,
                       "details": {**details, "metric": metric, "metric_scale": scale,
                                   "upstream_status": row.get("status"), "cohort": cohort}}
        # A new raw response or fetch time alone must not create new history.
        observation["observation_id"] = _sha(observation)
        observation["raw_sha256"] = row.get("_raw_sha256", raw_sha256)
        observations.append(observation)

    for row in rows:
        try:
            if row.get("benchmarkId") != bid or not isinstance(row.get("id"), str):
                raise ValueError("Submission identity does not match benchmark")
            metrics = _object(row.get("officialMetrics"))
            status, kind, available, evaluation, evidence = _evidence(row, project)
            values = _object(evaluation.get("scores")).get("values")
            values = values if isinstance(values, list) else []
            if project == "ecdsafail":
                product, q, t = row.get("officialScore"), metrics.get("qubits"), metrics.get("toffoli")
                if product is None:
                    continue
                if not all(_number(v) and v > 0 for v in (product, q, t)):
                    raise ValueError("Circuit score and components must be positive finite numbers")
                if available is None:
                    raise ValueError("Scored circuit has no authoritative publication timestamp")
                if not math.isclose(product, q * t, rel_tol=1e-6, abs_tol=1):
                    raise ValueError("Q-times-Toffoli score disagrees with reported components")
                details = {"model": "quantum", "property": "reversible-point-addition", "curve": "secp256k1",
                           "interface": "quantum-target-plus-classical-offset", "execution_scope": "simulated-component",
                           "qubits": q, "toffoli": t, "qubit_toffoli_product": product,
                           "comparability": "unverified-evaluator-history", "artifacts": []}
                add(row, "qubit_toffoli_product", "log2-qubit-toffoli", math.log2(product),
                    "log2(logical-qubits*Toffoli-gates)", "log2", details, status, kind, available, evaluation, evidence)
            elif project == "curvesmash":
                if values and (len(values) != 1 or not _number(values[0])):
                    raise ValueError("Curve track expects one finite work objective")
                value = values[0] if len(values) == 1 and _number(values[0]) else row.get("officialScore")
                if value is None:
                    continue
                if not _number(value):
                    raise ValueError("Curve work objective must be finite")
                if values and _number(row.get("officialScore")) and not math.isclose(value, row["officialScore"], rel_tol=1e-9, abs_tol=1e-9):
                    raise ValueError("Curve official score disagrees with evaluation objective")
                if available is None:
                    raise ValueError("Scored curve claim has no authoritative evidence timestamp")
                details = {"model": "classical", "property": "ecdlp" if "ecdlp" in track else "pairing-or-target-group-problem",
                           "curve": "secp256k1" if track == "secp256k1-ecdlp" else track,
                           "target_scope": "unrestricted-production", "execution_scope": "analytical-full-size-bound",
                           "required_success_probability": 0.39, "success": metrics.get("successProbability") if _number(metrics.get("successProbability")) else None,
                           "memory_log2_bytes": metrics.get("memoryLog2Bytes") if _number(metrics.get("memoryLog2Bytes")) else None,
                           "comparability": "versioned-evaluator", "artifacts": []}
                add(row, "time_log2", "time-log2", value, "log2(target-group-operation-equivalents)", "log2",
                    details, status, kind, available, evaluation, evidence)
            else:
                rounds, runtime, memory = metrics.get("rounds"), metrics.get("timeLog2"), metrics.get("memoryLog2Bytes")
                if all(value is None for value in (rounds, runtime, memory)):
                    continue
                if not (type(rounds) is int and rounds > 0 and _number(runtime) and _number(memory)):
                    raise ValueError("Hash rounds/time/memory must have complete finite numeric fields")
                family = metrics.get("familyId") or ("sha256" if track.startswith("sha256") else track.split("-r")[0])
                upper = {"sha256": 64, "sha3-256": 24, "blake3": 7}.get(family)
                if upper is not None and rounds > upper:
                    raise ValueError(f"{family} round count exceeds its full-round target")
                if runtime < 0 or memory < 0:
                    raise ValueError("Hash work and memory logarithms must be nonnegative")
                if available is None:
                    raise ValueError("Scored hash claim has no authoritative evidence timestamp")
                normalized = runtime + max(0, memory - 20)
                if benchmark.get("mode") == "pareto" and values:
                    if len(values) != 2 or not all(_number(v) for v in values) or values[0] != rounds or not math.isclose(values[1], normalized, rel_tol=1e-8, abs_tol=1e-6):
                        raise ValueError("Hash Pareto objectives disagree with rounds/time/memory")
                ordinary = metrics.get("attackClass") == "ordinary-collision"
                known_profile = family == "sha256" and metrics.get("targetProfile") == f"sha256-r{rounds}-prefix-v1" and ordinary
                details = {"model": "classical", "property": "collision", "hash_family": family, "rounds": rounds,
                           "time_log2": runtime, "normalized_time_memory_log2": normalized, "memory_log2_bytes": memory,
                           "success": metrics.get("successProbability") if _number(metrics.get("successProbability")) else None,
                           "standard_iv": True if known_profile else None, "full_output": True if known_profile else None,
                           "output_bits": 256 if known_profile else None, "message_domain": metrics.get("targetProfile"),
                           "execution_scope": "analytical-full-size-bound", "attack_class": metrics.get("attackClass"),
                           "formally_verified": metrics.get("formallyVerified") is True,
                           "unresolved_obligations_count": len(metrics["unresolvedObligations"]) if isinstance(metrics.get("unresolvedObligations"), list) else None,
                           "comparability": "versioned-evaluator", "artifacts": []}
                for metric, suffix, value, unit, scale in (
                    ("normalized_time_memory_log2", f"r{rounds}:normalized-time-memory-log2", normalized, "log2(target-compressions*max(1,memory-bytes/2^20))", "log2"),
                    ("time_log2", f"r{rounds}:time-log2", runtime, "log2(target-compressions)", "log2"),
                    ("rounds", "rounds", rounds, "rounds", "raw")):
                    add(row, metric, suffix, value, unit, scale, details, status, kind, available, evaluation, evidence)
        except (KeyError, TypeError, ValueError, OverflowError) as exc:
            errors.append({"benchmark_id": bid, "submission_id": row.get("id"), "error": str(exc)})

    # Only the ECDSA catalog provides a measured baseline and a known opening
    # date with these exact metric semantics. Other baselines are not invented.
    if project == "ecdsafail" and catalog_raw_sha256 and _number(benchmark.get("baselineScore")) and benchmark["baselineScore"] > 0 and _stamp(benchmark.get("openedAt")):
        m = _object(benchmark.get("baselineMetrics"))
        if all(_number(m.get(k)) and m[k] > 0 for k in ("qubits", "toffoli")):
            row = {"id": "baseline", "status": "baseline", "updatedAt": benchmark["openedAt"],
                   "_raw_sha256": catalog_raw_sha256, "_source_url": api_url.split("/api/benchmarks")[0] + "/api/benchmarks"}
            details = {"model": "quantum", "property": "reversible-point-addition", "curve": "secp256k1",
                       "interface": "quantum-target-plus-classical-offset", "execution_scope": "simulated-component",
                       "qubits": m["qubits"], "toffoli": m["toffoli"], "qubit_toffoli_product": benchmark["baselineScore"],
                       "comparability": "unverified-evaluator-history", "baseline": True, "artifacts": []}
            add(row, "qubit_toffoli_product", "log2-qubit-toffoli", math.log2(benchmark["baselineScore"]),
                "log2(logical-qubits*Toffoli-gates)", "log2", details, "evaluated", "executed-circuit-evaluator",
                _stamp(benchmark["openedAt"]), {}, {})
    challenge = {"project": project, "benchmark_id": bid, "track": track, "repository": benchmark["sourceUrl"],
                 "source_ref": benchmark.get("sourceRef"), "active_evaluation_id": active,
                 "current_cohort_ids": sorted(current_cohorts), "mode": benchmark.get("mode"),
                 "objectives": benchmark.get("objectives"), "pareto_policies": benchmark.get("paretoPolicies"),
                 "admission": benchmark.get("submissionAdmission"),
                 "opened_at": _stamp(benchmark.get("openedAt")), "created_at": _stamp(benchmark.get("createdAt")),
                 "status": benchmark.get("status"), "source_url": api_url,
                 "warnings": (["Legacy API exposes no evaluator version: historical circuit scores may cross contract changes."]
                              if project == "ecdsafail" else [])}
    return observations, challenge, errors


def collect(config, cache_dir, as_of=None):
    """Collect configured public histories; errors never delete old caller data."""
    output = {"observations": [], "challenges": [], "sources": [], "errors": []}
    _cutoff(as_of)
    for source in config.get("sources", []):
        if not source.get("enabled", True):
            continue
        if source.get("adapter", "yukon") != "yukon":
            output["errors"].append({"error": "Unsupported upstream adapter", "adapter": source.get("adapter")})
            continue
        base = source.get("base_url", "https://api.yukon.org").rstrip("/")
        targets = source.get("targets", DEFAULT_TARGETS)
        timeout, cap = source.get("timeout_seconds", 45), source.get("max_bytes", 134217728)
        if not _number(timeout) or not 0 < timeout <= 120 or type(cap) is not int or not 1024 <= cap <= 268435456:
            output["errors"].append({"error": "Invalid upstream resource limits"})
            continue
        try:
            catalog, catalog_manifest = _fetch_json(base + "/api/benchmarks", cache_dir, timeout, cap)
            benchmarks = catalog["benchmarks"]
            if not isinstance(benchmarks, list) or not all(isinstance(b, dict) and isinstance(b.get("id"), str) for b in benchmarks):
                raise ValueError("Malformed benchmark catalog")
            lookup = {b["id"]: b for b in benchmarks}
            output["sources"].append({**catalog_manifest, "source_id": "yukon:catalog", "success": True, "complete": True})
        except (OSError, ValueError, KeyError) as exc:
            for target in targets:
                output["sources"].append({"source_id": "yukon:" + target.get("benchmark_id", "unknown"),
                    "benchmark_id": target.get("benchmark_id"), "project": target.get("project"),
                    "success": False, "complete": False, "api_url": base + "/api/benchmarks",
                    "fetched_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                    "raw_sha256": None, "raw_path": None})
            output["errors"].append({"source": "yukon:catalog", "error": str(exc)})
            continue

        def fetch_target(target):
            bid = target["benchmark_id"]
            if not re.fullmatch(r"[0-9a-f-]{36}", bid) or bid not in lookup:
                raise ValueError("Configured public benchmark identity is missing or malformed")
            url = base + "/api/benchmarks/" + bid + "/submissions"
            document, manifest = _fetch_json(url, cache_dir, timeout, cap)
            if not isinstance(document, dict) or set(document) != {"submissions"}:
                raise ValueError("Unknown/paginated submissions envelope: refusing an incomplete replacement")
            normalized, challenge, errors = normalize_benchmark(lookup[bid], document["submissions"], target["project"],
                manifest["raw_sha256"], url, as_of, source.get("include_rejected", True), catalog_manifest["raw_sha256"])
            return normalized, challenge, errors, {**manifest, "source_id": "yukon:" + bid,
                "benchmark_id": bid, "project": target["project"], "success": not errors, "complete": not errors,
                "submission_count": len(document["submissions"]), "observation_count": len(normalized),
                "normalizer_version": VERSION}

        with ThreadPoolExecutor(max_workers=min(3, max(1, len(targets)))) as pool:
            futures = {pool.submit(fetch_target, target): target for target in targets}
            for future in as_completed(futures):
                target = futures[future]
                try:
                    observations, challenge, errors, manifest = future.result()
                    output["observations"].extend(observations)
                    output["challenges"].append(challenge)
                    output["sources"].append(manifest)
                    output["errors"].extend(errors)
                except (OSError, ValueError, KeyError, TypeError) as exc:
                    bid = target.get("benchmark_id")
                    output["sources"].append({"source_id": "yukon:" + str(bid), "benchmark_id": bid,
                        "project": target.get("project"), "success": False, "complete": False,
                        "api_url": base + "/api/benchmarks/" + str(bid) + "/submissions",
                        "fetched_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                        "raw_sha256": None, "raw_path": None})
                    output["errors"].append({"benchmark_id": bid, "error": str(exc)})
    output["observations"].sort(key=lambda row: (row["series_id"], row["evidence_available_at"], row["record_key"]))
    output["challenges"].sort(key=lambda row: row["benchmark_id"])
    output["sources"].sort(key=lambda row: row["source_id"])
    return output
