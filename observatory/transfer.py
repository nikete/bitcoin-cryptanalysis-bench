"""Pure, conservative routing of external observations into research opportunities.

No downloads, imports, execution, or leaderboard writes happen here. Derived
rows are attributed mathematical/accounting projections, never local runs.
Only a separate independently verified local report can enter the local board.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import math
import re


TRANSFER_VERSION = "btcbench-transfer-v1"
CLASSICAL_LOG2_BUDGET = 80
QUANTUM_COMPONENT_BUDGET = 100_000_000


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _parts(observation):
    if not isinstance(observation, dict):
        raise ValueError("Observation must be an object")
    details, source = observation.get("details", {}), observation.get("source", {})
    if not isinstance(details, dict) or not isinstance(source, dict):
        raise ValueError("Observation details and source must be objects")
    return details, source


def _family(observation, details):
    project, track = observation.get("project"), observation.get("track", "")
    if (project == "ecdsafail" and details.get("model") == "quantum"
            and details.get("property") in ("point-addition", "reversible-point-addition")
            and details.get("curve") == "secp256k1"):
        return "quantum-component"
    if project == "curvesmash" and track == "secp256k1-ecdlp" and details.get("model") == "classical":
        return "classical-secp256k1"
    if project == "hashsmash" and isinstance(track, str) and re.fullmatch(r"sha256(?:-r\d+(?:-[a-z-]+)?)?", track):
        return "sha256-collision"
    return "other"


def _rounds(observation, details):
    value = details.get("rounds")
    if type(value) is int and 1 <= value <= 64:
        return value
    return None


def _accepted(observation, family):
    status, evidence = observation.get("status"), observation.get("evidence_kind", "")
    if family == "quantum-component":
        return status in ("accepted", "evaluated") and evidence == "executed-circuit-evaluator"
    return status == "accepted" and evidence in (
        "human-reviewed-analytic-claim", "executed-witness", "independently-reproduced-witness",
    )


def _source_identity(observation):
    # fetched_at / observed_at are deliberately absent: polling is not progress.
    return _digest({key: observation.get(key) for key in (
        "project", "benchmark_id", "track", "series_id", "cohort_id", "metric_version",
        "date", "value", "direction", "unit", "evidence_kind", "status", "source", "details",
    )})


def _full_secp(details):
    return (details.get("target_scope", details.get("scope")) == "unrestricted-production"
            and details.get("property") in ("ecdlp", "discrete-log", "discrete-logarithm")
            and details.get("curve", "secp256k1") == "secp256k1")


def _ordinary_sha(details):
    return (details.get("property") == "collision" and details.get("standard_iv") is True
            and details.get("full_output") is True
            and details.get("output_bits", 256) == 256
            and details.get("attack_class") in (None, "ordinary-collision")
            and details.get("compression_only", False) is False)


def _metric(observation):
    """Explicit adapter metric IDs, with version-one published series aliases."""
    details = observation.get("details", {})
    value = observation.get("metric", details.get("metric"))
    if value is None:
        value = str(observation.get("series_id", "")).rsplit(":", 1)[-1]
    if not isinstance(value, str):
        return None
    name = value.lower().replace("-", "_")
    aliases = {"time_log2": "time_log2", "rounds": "rounds",
               "qubit_toffoli_product": "qubit_toffoli_product",
               "qubit_toffoli": "qubit_toffoli_product",
               "log2_qubit_toffoli": "log2_qubit_toffoli_product",
               "log2_qubit_toffoli_product": "log2_qubit_toffoli_product"}
    metric = aliases.get(name)
    scale = observation.get("metric_scale", details.get("metric_scale"))
    if metric == "qubit_toffoli_product" and scale == "log2":
        metric = "log2_qubit_toffoli_product"
    elif metric == "log2_qubit_toffoli_product" and scale not in (None, "log2"):
        return None
    elif metric == "rounds" and scale not in (None, "raw"):
        return None
    return metric


def _base_derived(observation, transform, series_id, track):
    row = deepcopy(observation)
    parent = observation.get("observation_id") or observation.get("id") or _source_identity(observation)
    identity = _digest({"parent": parent, "content": _source_identity(observation),
                        "transform": transform, "version": TRANSFER_VERSION})
    directions = {"+": "higher", "-": "lower", "max": "higher", "min": "lower",
                  "maximize": "higher", "minimize": "lower", "higher": "higher", "lower": "lower"}
    row.update(id=identity, observation_id=identity, parent_observation_id=parent,
               record_key=str(observation.get("record_key", parent)) + ":" + transform,
               series_id=series_id, track=track,
               direction=directions.get(observation.get("direction"), observation.get("direction")),
               cohort_id=str(observation.get("cohort_id", "unknown")) + ":" + transform,
               local_leaderboard_eligible=False, local_validation="not-run",
               practical_attack_established=False)
    row["details"].update(derivation={"version": TRANSFER_VERSION, "transform": transform,
                                     "source_observation_id": parent},
                           source_execution_scope=observation.get("details", {}).get("execution_scope"),
                           execution_scope="derived-observation-not-local-execution")
    return row


def derive_observations(observation: dict) -> list[dict]:
    """Return justified scope-preserving projections; unknown facts stay unknown.

    SHA lifting uses only the rounds row, avoiding triplicate derived events when
    the same submission also publishes time and memory rows. Cost is not silently
    converted between compression counts, time-memory scores, and double hashes.
    """
    details, _ = _parts(observation)
    family = _family(observation, details)
    if details.get("derivation") or not _number(observation.get("value")) or not _accepted(observation, family):
        return []
    if family == "classical-secp256k1" and _full_secp(details) and _metric(observation) == "time_log2":
        unit = str(observation.get("unit", "")).lower()
        if "log2" not in unit or "group" not in unit:
            return []
        success = details.get("success")
        if _number(success) and success < 0.39:
            return []
        row = _base_derived(observation, "full-secp-work-v1",
                            "bitcoin-target:secp256k1:classical-work-log2", "secp256k1-ecdlp")
        row.update(production_claim=True, production_claim_kind="reviewed-analytical-bound",
                   forecast_eligible=True)
        row["details"].update(target_scope="unrestricted-production",
                              scenario_threshold=CLASSICAL_LOG2_BUDGET,
                              threshold_kind="explicit-classical-work-budget",
                              threshold_label="2^80 target-group-operation equivalents; scenario only",
                              cost_transfer="identity; preserve upstream accounting and success policy")
        return [row]
    if family == "sha256-collision" and _ordinary_sha(details) and _metric(observation) == "rounds":
        rounds = _rounds(observation, details)
        if rounds is None:
            return []
        row = _base_derived(observation, "inner-collision-lift-v1",
                            "bitcoin-relation:sha256d-inner-collision:rounds", "sha256d-inner-collision")
        row.update(value=rounds, unit="inner compression rounds", direction="higher",
                   production_claim=False, production_claim_kind="mathematical-lift-on-upstream-domain",
                   forecast_eligible=True)
        row["details"].update(construction="H_64(H_r(message))", inner_rounds=rounds,
                              outer_rounds=64, output_bits=256,
                              message_domain=details.get("message_domain", "same domain as the pinned upstream profile"),
                              local_message_domain_compatible=False,
                              local_message_domain_status="requires independent 55-byte/public-salt compatibility evidence",
                              full_round_primitive_coverage=rounds == 64,
                              scenario_threshold=64, threshold_kind="round-coverage-only",
                              threshold_label="64 inner rounds; outer fixed at 64; no attack-budget implication",
                              cost_transfer="not converted; two outer checks and source cost model require accounting",
                              implication="H_r(m0)=H_r(m1) implies H_64(H_r(m0))=H_64(H_r(m1)); source claim status preserved")
        return [row]
    if family == "quantum-component" and _metric(observation) in ("qubit_toffoli_product", "log2_qubit_toffoli_product"):
        logarithmic = _metric(observation) == "log2_qubit_toffoli_product"
        unit = str(observation.get("unit", "")).lower()
        if "qubit" not in unit or "toffoli" not in unit or logarithmic != ("log2" in unit):
            return []
        if (not logarithmic and observation["value"] <= 0) or (logarithmic and observation["value"] < 0):
            return []
        row = _base_derived(observation, "point-add-component-v1",
                            "bitcoin-component:secp256k1-point-addition:" + (
                                "log2-qubit-toffoli" if logarithmic else "qubit-toffoli-product"),
                            "secp256k1-point-addition")
        row.update(production_claim=False, production_claim_kind="quantum-component-only",
                   forecast_eligible=True)
        row["details"].update(scenario_threshold=math.log2(QUANTUM_COMPONENT_BUDGET) if logarithmic else QUANTUM_COMPONENT_BUDGET,
                              metric_scale="log2" if logarithmic else "raw",
                              component_budget_qubit_toffoli=QUANTUM_COMPONENT_BUDGET,
                              threshold_kind="quantum-point-add-proxy-only",
                              threshold_label="Q*T <= 10^8 for one point addition; not a full-Shor attack budget",
                              cost_transfer="identity within the same interface/evaluator cohort",
                              full_attack_threshold=None)
        return [row]
    return []


def assess_transfer(observation: dict) -> dict:
    """Classify one upstream row and produce an actionable, attributed queue item."""
    details, source = _parts(observation)
    family = _family(observation, details)
    eligible = _accepted(observation, family) and _number(observation.get("value"))
    result = {
        "schema": TRANSFER_VERSION, "observation_id": observation.get("observation_id") or _source_identity(observation),
        "family": family, "route": "metric-import", "routes": ["metric-import"],
        "metric_import_eligible": eligible, "related_local_tracks": [],
        "local_leaderboard_eligible": False, "local_validation": "not-run",
        "production_claim": False, "production_claim_kind": "not-established",
        "practical_attack_established": False, "code_import_requires_review": True,
        "source": deepcopy(source), "license": deepcopy(observation.get("license", details.get("license"))),
        "attribution": deepcopy(observation.get("attribution", details.get("attribution", source))),
        "assumptions": ["Keep the source target, evaluator, scoring/validity versions and hardware/model cohort.",
                        "An upstream score never supplies a local timing or an independently checked local report."],
    }
    if family == "classical-secp256k1":
        result["related_local_tracks"] = ["ecdlp-interval", "ecdlp-toy"]
        result["opportunity"] = "Review the submitted algorithm and supporting code; port a parameterized solver, then run fresh paired local cases."
        result["assumptions"].extend([
            "An unrestricted secp256k1 analytical bound is not an executed discrete logarithm.",
            "Interval restriction and toy-curve substitutions need an explicit algorithm adapter; neither inherits the production bound.",
            "Use the complete charged work, success requirement, memory and preprocessing of the upstream cost model.",
        ])
    elif family == "sha256-collision":
        result["route"] = "benchmark-extension"
        result["routes"].append("benchmark-extension")
        result["related_local_tracks"] = ["sha256d-collision"]
        result["opportunity"] = "Verify the upstream complete-message witness; request a versioned arbitrary-message double-hash track or prove compatibility with the fixed local payload/salt domain."
        result["assumptions"].extend([
            "A full inner-digest collision transfers through any deterministic outer hash on the same message domain.",
            "Appending the local public salt/domain separator to an arbitrary upstream witness need not preserve its collision.",
            "Truncated, free-start, compression-only and near-collision results do not satisfy this lift.",
            "Collision progress does not establish preimage, second-preimage, or proof-of-work progress.",
        ])
    elif family == "quantum-component":
        result["route"] = "benchmark-extension"
        result["routes"].append("benchmark-extension")
        result["opportunity"] = "Replay the exact upstream circuit against its pinned protected evaluator; propose a separate quantum-component benchmark if local execution is wanted."
        result["assumptions"].extend([
            "Preserve the classical-offset/coherent interface, ancilla, phase, exceptional-input and success conventions.",
            "Q*T is one point-addition proxy. Do not mix the best Q and T from different candidate circuits.",
            "A full Shor estimate additionally needs call counts, coherent correctness, error correction, state preparation, logical depth and physical execution assumptions.",
            "No classical group-operation or complete-attack threshold is inferred from this component score.",
        ])
    else:
        result["metric_import_eligible"] = False
        result["opportunity"] = "Retain the observation with attribution; review its exact target before defining a transfer."
        result["assumptions"].append("No implemented target adapter recognizes this observation.")

    artifacts = details.get("artifacts", [])
    if not isinstance(artifacts, list):
        artifacts = []
    available = [deepcopy(a) for a in artifacts if isinstance(a, dict)
                 and a.get("kind") in ("solver-source", "circuit-source", "algorithm-source")
                 and isinstance(a.get("url"), str) and a["url"].startswith("https://")
                 and isinstance(a.get("sha256"), str) and re.fullmatch(r"[0-9a-f]{64}", a["sha256"])]
    result["candidate_artifacts"] = available
    if available:
        result["routes"].append("executable-candidate-review")
        if result["route"] == "metric-import":
            result["route"] = "executable-candidate-review"
        result["assumptions"].append("Pinned source is available as data; verify each file's license/NOTICE, provenance and build path in a benchmark PR before importing or executing it.")
    else:
        result["assumptions"].append("A repository link alone is not a downloadable, digest-pinned submission artifact.")
    if not eligible:
        result["assumptions"].append("Missing acceptance/execution evidence: retain for observation and review, not an accepted metric frontier.")
    result["derived_observations"] = derive_observations(observation)
    production = [row for row in result["derived_observations"] if row.get("production_claim")]
    if production:
        result["production_claim"] = True
        result["production_claim_kind"] = production[0]["production_claim_kind"]
    return result
