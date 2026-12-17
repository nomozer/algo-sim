# -*- coding: utf-8 -*-
"""Phase 8 Dynamic Construction Coverage & Eligibility Audit (`dynamic-construction-coverage-audit/1`).

Freezes `ELIGIBILITY_RULE_V1` before any Phase 8 code edits, replays all served cases from:
1) Exposed prospective corpus (`local-first-cutover-acceptance/inputs/prospective_manifest.json`), and
2) `IP-3` positive corpus (`semantic-grounding-adaptive-construction/inputs/ip3_manifest.json`),

running the real `/api/analyze` hook logic (`verified_construction_for_served_result` / `_hook_work` + `_agreement`)
under `ALLOW_LIVE_AI=0` and zero external calls, attributing every `SKIPPED` case to its exact stage.
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

import argparse
import hashlib
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

os.environ.setdefault("ALLOW_LIVE_AI", "0")
os.environ.setdefault("GEMINI_API_KEY", "")

from app.ai import function_route
from app.ai.local_geometry_parser import parse_geometry_problem_locally
from app.ai.local_slm_extractor import V9_CLOSURE_MODE, run_local_slm_extraction
from app.ai.slm_verified_normalizer import normalize_for_slm_grounding
from app.simulation.construction.answer_equivalence import EQUIVALENT, NOT_EQUIVALENT
from app.simulation.construction.integration import (
    _agreement,
    _hook_work,
    verified_construction_for_served_result,
)
from app.simulation.geometry_functions.typed_fact_next_bridge import bridge_v2

AUDIT_SCHEMA = "dynamic-construction-coverage-audit/1"

#: Frozen Phase 8 Dynamic Construction Eligibility Rule (defined BEFORE post-fix coverage replay).
ELIGIBILITY_RULE_V1 = {
    "rule_id": "dynamic-construction-eligibility/1",
    "polyhedral_solid_types": ["pyramid", "prism", "cube", "box", "cuboid", "tetrahedron"],
    "eligible_scalar_math_goal_types": ["volume", "length", "distance", "angle", "area"],
    "excluded_goal_types": ["length_ratio", "area_ratio", "volume_ratio"],
    "requires_single_solid": True,
    "requires_at_least_one_math_goal": True,
    "notes": (
        "A served Hybrid case is ELIGIBLE iff its verified TypedFactNext /2 payload declares a single "
        "polyhedral solid and >=1 scalar metric math_goal (volume, length, distance, angle, area); "
        "pure simulation-only (0 math_goals), ratio goals, or curved solids are EXCLUDED_INELIGIBLE."
    ),
}

RUN_DIR = resolve_script_out_dir("semantic-grounding-adaptive-construction", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
LFC_DIR = REPO_ROOT / "tests" / "fixtures" / "geometry" / "runs" / "local-first-cutover-acceptance"


def classify_eligibility(payload: dict[str, Any] | None) -> tuple[bool, str]:
    """Deterministic pre-registered eligibility classifier over verified `typed-fact-next/2` payload."""
    if not isinstance(payload, dict):
        return False, "NO_VERIFIED_PAYLOAD"
    solids = list(payload.get("solids") or [])
    if len(solids) != 1:
        return False, "MULTI_OR_NO_SOLID"
    stype = str(solids[0].get("solid_type") or "").strip().lower()
    if stype not in ELIGIBILITY_RULE_V1["polyhedral_solid_types"]:
        return False, f"NON_POLYHEDRAL_SOLID:{stype}"
    mgoals = list(payload.get("math_goals") or [])
    if not mgoals:
        return False, "SIMULATION_ONLY_NO_MATH_GOAL"
    for g in mgoals:
        kind = g.get("kind")
        gt = g.get("goal_type") if kind == "measurement" else kind
        if gt not in ELIGIBILITY_RULE_V1["eligible_scalar_math_goal_types"]:
            return False, f"INELIGIBLE_GOAL_KIND:{gt}"
    return True, "ELIGIBLE"


def _payload_to_dict(payload_obj: Any) -> dict[str, Any] | None:
    if payload_obj is None:
        return None
    if isinstance(payload_obj, dict):
        return payload_obj
    if hasattr(payload_obj, "model_dump"):
        return payload_obj.model_dump(mode="json")
    return None


def _load_served_inputs(
    *,
    manifest_path: Path,
    known_served_ids: set[str] | None = None,
    slm_cache: dict[str, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    out: list[dict[str, Any]] = []
    for c in manifest.get("valid_cases", []):
        cid = str(c["case_id"])
        if known_served_ids is not None and cid not in known_served_ids:
            continue
        txt = str(c["original_input"])
        norm = normalize_for_slm_grounding(txt, normalizer_version="v4")
        ct = norm.canonical_text if (not norm.typo_detected and norm.changed) else txt
        parsed = parse_geometry_problem_locally(ct)
        if parsed.status == "LOCAL_PARSE_COMPLETE" and not parsed.reason_code and parsed.payload is not None:
            tf = bridge_v2(parsed.payload)
            kq = function_route.run_fact_route(ct, tf)
            if kq.status == "SERVED":
                out.append({
                    "case_id": cid,
                    "stratum": c.get("acceptance_stratum"),
                    "problem_text": ct,
                    "raw_facts_payload": parsed.parsed_contract or parsed.payload,
                    "payload_dict": parsed.payload,
                    "authority": kq,
                    "extraction_mode": "LOCAL_DETERMINISTIC_PARSER",
                })
                continue
        cached = (slm_cache or {}).get(cid)
        if cached is not None:
            norm_text = str(cached["norm_text"])
            p_dict = cached["payload"]
        else:
            slm_res = run_local_slm_extraction(
                ct,
                model_key="v9-active",
                closure_mode=V9_CLOSURE_MODE,
                normalizer_version="v4",
                allow_download=False,
            )
            if not (slm_res.ok and isinstance(slm_res.canonical_payload, dict)):
                continue
            norm_text = slm_res.norm_text
            p_dict = slm_res.canonical_payload
            if slm_cache is not None:
                slm_cache[cid] = {"norm_text": norm_text, "payload": p_dict}
        tf = bridge_v2(p_dict)
        kq = function_route.run_fact_route(norm_text, tf)
        if kq.status == "SERVED":
            out.append({
                "case_id": cid,
                "stratum": c.get("acceptance_stratum"),
                "problem_text": norm_text,
                "raw_facts_payload": p_dict,
                "payload_dict": p_dict,
                "authority": kq,
                "extraction_mode": "LOCAL_SLM_GROUNDED",
            })
    return out


def _evaluate_dataset(name: str, items: list[dict[str, Any]], *, max_plans: int = 3, use_worker_pool: bool = False) -> dict[str, Any]:
    skip_counts: Counter[str] = Counter()
    elig_skip_counts: Counter[str] = Counter()
    inelig_counts: Counter[str] = Counter()
    rows: list[dict[str, Any]] = []
    attached = 0
    elig_total = 0
    elig_attached = 0
    not_equiv = 0
    latencies: list[float] = []

    old_exec = os.environ.get("AXO_CONSTRUCTION_EXECUTION")
    if not use_worker_pool:
        os.environ["AXO_CONSTRUCTION_EXECUTION"] = "inline"
    elif "AXO_CONSTRUCTION_EXECUTION" in os.environ:
        del os.environ["AXO_CONSTRUCTION_EXECUTION"]
    try:
        for item in items:
            eligible, elig_reason = classify_eligibility(item["payload_dict"])
            if eligible:
                elig_total += 1
            else:
                inelig_counts[elig_reason] += 1

            t0 = time.perf_counter()
            dc = verified_construction_for_served_result(
                raw_facts_payload=item["raw_facts_payload"],
                problem_text=item["problem_text"],
                authority=item["authority"],
                case_id=item["case_id"],
                max_plans=max_plans,
                mode="experimental",
            )
            dt_ms = round((time.perf_counter() - t0) * 1000.0, 3)
            latencies.append(dt_ms)
            st = dc.get("status")
            reason = dc.get("reason_code")
            if st == "ATTACHED":
                attached += 1
                if eligible:
                    elig_attached += 1
            else:
                if reason == f"ANSWER_{NOT_EQUIVALENT}":
                    not_equiv += 1
                comp = dc.get("comparator_reason")
                full_reason = f"{reason}:{comp}" if comp else str(reason or "UNKNOWN_SKIP")
                skip_counts[full_reason] += 1
                if eligible:
                    elig_skip_counts[full_reason] += 1

            rows.append({
                "case_id": item["case_id"],
                "stratum": item["stratum"],
                "extraction_mode": item["extraction_mode"],
                "eligible": eligible,
                "eligibility_reason": elig_reason,
                "dynamic_status": st,
                "reason_code": reason,
                "comparator_reason": dc.get("comparator_reason"),
                "plans_count": ((dc.get("dynamic_construction") or {}).get("plans_count") if st == "ATTACHED" else 0),
                "elapsed_ms": dt_ms,
            })
    finally:
        if old_exec is None:
            os.environ.pop("AXO_CONSTRUCTION_EXECUTION", None)
        else:
            os.environ["AXO_CONSTRUCTION_EXECUTION"] = old_exec

    lat_sorted = sorted(latencies)
    n = len(lat_sorted)
    p50 = lat_sorted[n // 2] if n else 0.0
    p95 = lat_sorted[min(n - 1, int(0.95 * (n - 1)))] if n else 0.0
    return {
        "dataset": name,
        "served_total": len(items),
        "eligible_total": elig_total,
        "ineligible_total": len(items) - elig_total,
        "ineligible_reasons": dict(inelig_counts),
        "attached_total": attached,
        "attached_rate_over_served": round(attached / max(1, len(items)), 4),
        "attached_over_eligible": elig_attached,
        "attached_rate_over_eligible": round(elig_attached / max(1, elig_total), 4),
        "answer_not_equivalent_count": not_equiv,
        "skip_reasons_all_served": dict(skip_counts.most_common()),
        "skip_reasons_eligible": dict(elig_skip_counts.most_common()),
        "latency_ms": {"p50": p50, "p95": p95, "max": max(latencies, default=0.0)},
        "rows": rows,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", choices=["before", "after"], required=True)
    ap.add_argument("--out", default=str(RUN_DIR / "DYNAMIC_CONSTRUCTION_COVERAGE_REPORT.json"))
    ap.add_argument("--slm-cache", default="", help="Optional path to cache SLM extracts across before/after runs.")
    ap.add_argument("--worker-sanity", action="store_true", help="Also run 5 representative attached cases via real worker_pool.")
    args = ap.parse_args()

    out_path = Path(args.out)
    existing: dict[str, Any] = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else {}

    slm_cache_path = Path(args.slm_cache) if args.slm_cache else None
    slm_cache: dict[str, dict[str, Any]] | None = None
    if slm_cache_path is not None:
        slm_cache = json.loads(slm_cache_path.read_text(encoding="utf-8")) if slm_cache_path.exists() else {}

    # Load known served sets to avoid unnecessary SLM calls on already-known refused items
    ip3_arm_b_rows = json.loads((RUN_DIR / "results" / "ip3_arm_b_local_only_inproc.json").read_text(encoding="utf-8"))["rows"]
    ip3_served_ids = {r["case_id"] for r in ip3_arm_b_rows if r.get("kind") == "positive" and r.get("served")}

    exp_off = json.loads((LFC_DIR / "results" / "exposed_tier_d_http_dyn_off.json").read_text(encoding="utf-8"))
    exp_served_ids = {r["case_id"] for r in exp_off["passes"][0]["rows"] if r.get("kind") in ("valid", "positive") and r.get("served")}

    exp_items = _load_served_inputs(manifest_path=LFC_DIR / "inputs" / "prospective_manifest.json", known_served_ids=exp_served_ids, slm_cache=slm_cache)
    ip3_items = _load_served_inputs(manifest_path=RUN_DIR / "inputs" / "ip3_manifest.json", known_served_ids=ip3_served_ids, slm_cache=slm_cache)
    if slm_cache_path is not None and slm_cache is not None:
        slm_cache_path.parent.mkdir(parents=True, exist_ok=True)
        slm_cache_path.write_text(json.dumps(slm_cache, ensure_ascii=False, indent=2), encoding="utf-8")

    exp_eval = _evaluate_dataset("exposed_prospective_served", exp_items)
    ip3_eval = _evaluate_dataset("ip3_served_positives", ip3_items)

    snap_payload = {
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "allow_live_ai": os.environ.get("ALLOW_LIVE_AI"),
        "exposed_prospective": {k: v for k, v in exp_eval.items() if k != "rows"},
        "ip3_positives": {k: v for k, v in ip3_eval.items() if k != "rows"},
        "exposed_rows": exp_eval["rows"],
        "ip3_rows": ip3_eval["rows"],
    }

    worker_sanity: dict[str, Any] | None = existing.get("worker_pool_sanity_check")
    if args.worker_sanity:
        rep_items = [it for it in exp_items if any(r["case_id"] == it["case_id"] and r["dynamic_status"] == "ATTACHED" for r in exp_eval["rows"])][:5]
        ws = _evaluate_dataset("worker_pool_sanity_5", rep_items, use_worker_pool=True)
        worker_sanity = {k: v for k, v in ws.items() if k != "rows"}

    report = {
        "schema_version": AUDIT_SCHEMA,
        "eligibility_rule": ELIGIBILITY_RULE_V1,
        "before_fixes": snap_payload if args.snapshot == "before" else existing.get("before_fixes"),
        "after_fixes": snap_payload if args.snapshot == "after" else existing.get("after_fixes"),
        "worker_pool_sanity_check": worker_sanity,
    }
    if report["before_fixes"] and report["after_fixes"]:
        b_exp, a_exp = report["before_fixes"]["exposed_prospective"], report["after_fixes"]["exposed_prospective"]
        b_ip3, a_ip3 = report["before_fixes"]["ip3_positives"], report["after_fixes"]["ip3_positives"]
        report["delta_summary"] = {
            "exposed_attached_delta": a_exp["attached_total"] - b_exp["attached_total"],
            "exposed_eligible_rate_before": b_exp["attached_rate_over_eligible"],
            "exposed_eligible_rate_after": a_exp["attached_rate_over_eligible"],
            "ip3_attached_delta": a_ip3["attached_total"] - b_ip3["attached_total"],
            "ip3_eligible_rate_before": b_ip3["attached_rate_over_eligible"],
            "ip3_eligible_rate_after": a_ip3["attached_rate_over_eligible"],
            "answer_not_equivalent_total": a_exp["answer_not_equivalent_count"] + a_ip3["answer_not_equivalent_count"],
        }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "snapshot": args.snapshot,
        "exposed": snap_payload["exposed_prospective"],
        "ip3": snap_payload["ip3_positives"],
        "worker_sanity": worker_sanity,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
