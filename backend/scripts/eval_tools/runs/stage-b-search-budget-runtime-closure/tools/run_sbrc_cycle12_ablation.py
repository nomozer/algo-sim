# -*- coding: utf-8 -*-
"""SBRC Cycles 1-2 — Adaptive bounded continuation search + Model 2 Stage-B coordination ablation.

Deterministic work-unit evaluation (expansions / operators / plans / method signatures) on:
  * development: CICESQ powered 185 workload (thresholds were set from this workload in Cycle 0),
  * historical regression: SGCCI Holdout-150 and CICESQ Fresh-64 (exposed corpora; preservation only).
Wall-clock is recorded as a secondary single-pass diagnostic; runtime qualification is Cycle 3.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import platform
import statistics
import sys
import time
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sbrc_common as C  # noqa: E402

from app.simulation.construction.planner import DynamicConstructionPlanner  # noqa: E402
from app.simulation.construction.presentation_adapter import _method_theorem_family, canonical_method_signature_v2  # noqa: E402

RUN_DIR = C.RUN_DIR
ENG = "optimized-s2-deep-prereq-certified"


def variants() -> dict[str, dict[str, Any]]:
    rel98 = C.guide_factory("unified_rel98_consolidated")
    v5 = C.guide_factory("v5_shipped")
    return {
        "V5_shipped_optimized": {"engine": "optimized", "fac": v5, "extra": {}, "go": {}},
        "M0_S2_cert_frozen": {"engine": ENG, "fac": None, "extra": {}, "go": {}},
        "A_frozen_cicesq_rc": {"engine": ENG, "fac": rel98, "extra": {}, "go": {}},
        "B_fixed_stage_b_128": {"engine": ENG, "fac": rel98, "extra": {"stage_b_max_expansions": 128}, "go": {}},
        "C_progress_w128": {"engine": ENG, "fac": rel98, "extra": {"stage_b_progress_window": 128}, "go": {}},
        "C_progress_w96": {"engine": ENG, "fac": rel98, "extra": {"stage_b_progress_window": 96}, "go": {}},
        "C_progress_w160": {"engine": ENG, "fac": rel98, "extra": {"stage_b_progress_window": 160}, "go": {}},
        "D_progress_w128_method_novelty": {"engine": ENG, "fac": rel98, "extra": {"stage_b_progress_window": 128, "enable_method_novelty_continuation": True}, "go": {}},
        "E_progress_w128_rel98_stage_a_only": {"engine": ENG, "fac": rel98, "extra": {"stage_b_progress_window": 128}, "go": {"first_plan_only": True}},
        "F_progress_w128_bounded_b_policy16": {"engine": ENG, "fac": rel98, "extra": {"stage_b_progress_window": 128}, "go": {"post_first_plan_max_calls": 16}},
        "G_matched_m0_progress_w128": {"engine": ENG, "fac": None, "extra": {"stage_b_progress_window": 128}, "go": {}},
    }


def load_regression() -> dict[str, list[dict[str, Any]]]:
    src = (Path(__file__).resolve().parents[6] / "backend/scripts/eval_tools/runs/construction-intelligence-consolidation-educational-simulation-qualification/tools/run_cicesq_cycle2_consolidation.py")
    spec = importlib.util.spec_from_file_location("cicesq_cycle2", src)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    bm = mod._load_benchmarks()
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import run_sbrc_cycle0_diagnosis as D0  # noqa: E402

    f64 = [{**it, "uid": f"Fresh64::{it['case_id']}", "cohort": "Fresh64"} for it in D0.hydrate_fresh64()]
    h150 = [{**it, "uid": f"Holdout150::{it['case_id']}", "cohort": "Holdout150"} for it in bm["Holdout_150"]]
    return {"Holdout150": h150, "Fresh64": f64}


def run_variant(planner: Any, items: list[dict[str, Any]], v: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for it in items:
        res, ms = C.run_case(planner, it, engine=v["engine"], guide_fac=v["fac"], max_plans=3, budget_extra=v["extra"], guide_overrides=v["go"])
        tel = res.telemetry or {}
        sb = tel.get("stage_b") or {}
        fb = tel.get("policy_fallback") or {}
        sigs = sorted(canonical_method_signature_v2(p.proof_graph, it["goal_specs"]) for p in res.plans)
        fams = sorted({_method_theorem_family(p.proof_graph) for p in res.plans})
        out.append({
            "uid": it["uid"], "case_id": it["case_id"], "cohort": it.get("cohort"), "goal_count": len(it["goal_specs"]),
            "status": res.status, "plans": len(res.plans), "method_sigs_v2": sigs, "theorem_families": fams,
            "expanded": int(tel.get("expanded_states") or 0) + int(fb.get("guided_expanded_states") or 0),
            "full_request_fallback": bool(fb),
            "first_plan_expanded": tel.get("first_plan_expanded_states"),
            "first_plan_cand_ops": tel.get("first_plan_candidate_operators_evaluated"),
            "stage_b_expanded": sb.get("expanded"), "stage_b_plans": sb.get("plans_found"),
            "cand_ops_after_p1": tel.get("candidate_operators_evaluated_after_first_plan"),
            "policy_calls_after_p1": tel.get("policy_calls_after_first_plan"),
            "stop_reason": tel.get("stop_reason"),
            "plan_gaps": [b["expanded_states"] - a["expanded_states"] for a, b in zip(tel.get("plan_milestones") or [], (tel.get("plan_milestones") or [])[1:])],
            "wall_ms": round(ms, 3),
        })
    return out


def compare(ref: list[dict[str, Any]], cand: list[dict[str, Any]], hard_uids: set[str]) -> dict[str, Any]:
    rb = {r["uid"]: r for r in ref}
    losses, gains, stage_a_diff, status_diff = [], [], [], []
    for c in cand:
        r = rb[c["uid"]]
        if c["status"] != r["status"]:
            status_diff.append({"uid": c["uid"], "ref": r["status"], "cand": c["status"]})
        if c["status"] == "GOAL_VERIFIED" and r["status"] == "GOAL_VERIFIED":
            if (c["first_plan_expanded"], c["first_plan_cand_ops"]) != (r["first_plan_expanded"], r["first_plan_cand_ops"]):
                stage_a_diff.append({"uid": c["uid"], "ref": [r["first_plan_expanded"], r["first_plan_cand_ops"]], "cand": [c["first_plan_expanded"], c["first_plan_cand_ops"]]})
        missing = sorted(set(r["method_sigs_v2"]) - set(c["method_sigs_v2"]))
        if c["plans"] < r["plans"] or missing:
            losses.append({"uid": c["uid"], "ref_plans": r["plans"], "cand_plans": c["plans"], "missing_method_sigs_v2": missing, "ref_families": r["theorem_families"], "cand_families": c["theorem_families"], "cand_stop": c["stop_reason"], "ref_gaps": r["plan_gaps"]})
        if c["plans"] > r["plans"]:
            gains.append({"uid": c["uid"], "ref_plans": r["plans"], "cand_plans": c["plans"]})
    pos = [c for c in cand if c["status"] == "GOAL_VERIFIED"]
    pos_r = [r for r in ref if r["status"] == "GOAL_VERIFIED"]
    hard_c = [c for c in cand if c["uid"] in hard_uids]
    hard_r = [rb[c["uid"]] for c in hard_c]
    return {
        "cases": len(cand),
        "goal_verified": len(pos),
        "plan_slots": sum(c["plans"] for c in cand),
        "ref_plan_slots": sum(r["plans"] for r in ref),
        "distinct_method_sigs_total": sum(len(set(c["method_sigs_v2"])) for c in cand),
        "ref_distinct_method_sigs_total": sum(len(set(r["method_sigs_v2"])) for r in ref),
        "plan_or_method_losses": losses,
        "plan_gains": gains,
        "status_changes": status_diff,
        "stage_a_trajectory_differences": stage_a_diff,
        "expanded_total": sum(c["expanded"] for c in cand),
        "ref_expanded_total": sum(r["expanded"] for r in ref),
        "stage_b_expanded_total": sum(int(c["stage_b_expanded"] or 0) for c in pos),
        "ref_stage_b_expanded_total": sum(int(r["stage_b_expanded"] or 0) for r in pos_r),
        "hard_cohort_cases": len(hard_c),
        "hard_cohort_stage_b_expanded": sum(int(c["stage_b_expanded"] or 0) for c in hard_c),
        "ref_hard_cohort_stage_b_expanded": sum(int(r["stage_b_expanded"] or 0) for r in hard_r),
        "policy_calls_after_p1_total": sum(int(c["policy_calls_after_p1"] or 0) for c in cand),
        "stop_reasons": dict(sorted(Counter(str(c["stop_reason"]) for c in cand).items())),
        "wall_ms_total_single_pass": round(sum(c["wall_ms"] for c in cand), 1),
        "ref_wall_ms_total_single_pass": round(sum(r["wall_ms"] for r in ref), 1),
    }


def main() -> int:
    t0 = time.perf_counter()
    planner = DynamicConstructionPlanner(mode="v2")
    wl185, _ = C.load_cicesq_workloads()
    for it in wl185:
        it.setdefault("cohort", it.get("cohort"))
    reg = load_regression()
    pools = {"development_185": wl185, **reg}
    vs = variants()
    rows: dict[str, dict[str, list[dict[str, Any]]]] = {p: {} for p in pools}
    for pname, items in pools.items():
        for vname, v in vs.items():
            rows[pname][vname] = run_variant(planner, items, v)
    summary: dict[str, Any] = {}
    for pname in pools:
        ref = rows[pname]["A_frozen_cicesq_rc"]
        hard = {r["uid"] for r in ref if r["status"] == "GOAL_VERIFIED" and r["stage_b_expanded"] is not None and r["stop_reason"] in ("GLOBAL_EXPANSION_BUDGET_EXHAUSTED", "GLOBAL_OPERATOR_BUDGET_EXHAUSTED", "REQUEST_TIMEOUT")}
        summary[pname] = {"hard_continuation_uids": sorted(hard), "vs_frozen_rc": {vn: compare(ref, rows[pname][vn], hard) for vn in vs}}
    doc = {
        "schema_version": "sbrc-cycle12-controller-and-model2-ablation/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "host": platform.platform(),
        "max_plans": 3,
        "variants": {k: {"engine": v["engine"], "guide": ("unified_rel98_consolidated" if v["fac"] is not None and v["engine"] == ENG else ("v5_shipped" if v["fac"] is not None else None)), "budget_extra": v["extra"], "guide_overrides": v["go"]} for k, v in vs.items()},
        "summary": summary,
        "elapsed_s": round(time.perf_counter() - t0, 1),
    }
    C.write_json(RUN_DIR / "raw/cycle12_controller_ablation_summary.json", doc)
    C.write_json(RUN_DIR / "raw/cycle12_controller_ablation_per_case.json", {"schema_version": "sbrc-cycle12-per-case/1", "generated_at_utc": doc["generated_at_utc"], "rows": rows})
    brief = {p: {vn: {k: s[k] for k in ("plan_slots", "distinct_method_sigs_total", "stage_b_expanded_total", "hard_cohort_stage_b_expanded", "policy_calls_after_p1_total", "wall_ms_total_single_pass")} | {"losses": len(s["plan_or_method_losses"]), "gains": len(s["plan_gains"]), "stageA_diff": len(s["stage_a_trajectory_differences"]), "status_changes": len(s["status_changes"])} for vn, s in summary[p]["vs_frozen_rc"].items()} for p in summary}
    print(json.dumps(brief, indent=1))
    print("elapsed_s", doc["elapsed_s"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
