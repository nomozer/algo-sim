# -*- coding: utf-8 -*-
"""SBRC Cycle 0 — Baseline receipt, CICESQ evidence reconciliation, and Stage-B root-cause diagnosis.

All search runs are offline (`ALLOW_LIVE_AI=0`). The planner patch present at this point is telemetry-only
(`stop_reason`, `stage_b` block); behaviour neutrality is proven here by replaying the CICESQ Fresh-64 corpus
and comparing per-case status / plan count / expanded states / candidate ops against the committed CICESQ raw rows.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sbrc_common as C  # noqa: E402

import amocl_eval_core as AC  # noqa: E402
import build_agci_benchmark_corpus as BG  # noqa: E402
from app.main import CACHE_VERSION  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner  # noqa: E402

RUN_DIR = C.RUN_DIR
CICESQ = C.CICESQ_DIR
FOCUS = ("P75_47_mg_rtri", "P75_46_mg_cuboid", "REL_ORTHOCENTER_DESC", "W2-EXP-06B", "P75_67_m0_cuboid_vol", "P75_70_m0_regtri_vol")


def _git(*a: str) -> str:
    return subprocess.run(["git", "-C", str(C.REPO_ROOT), *a], capture_output=True, text=True, check=True).stdout.strip()


def _arms() -> list[tuple[str, str, Any]]:
    v5 = C.guide_factory("v5_shipped")
    rel98 = C.guide_factory("unified_rel98_consolidated")
    return [
        ("v5_shipped_optimized", "optimized", v5),
        ("cicesq_rc", "optimized-s2-deep-prereq-certified", rel98),
        ("m0_s2_certified_deep", "optimized-s2-deep-prereq-certified", None),
        ("m0_deep_certified", "optimized-deep-prereq-certified", None),
    ]


def baseline_receipt() -> dict[str, Any]:
    rel98 = C.BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    art = json.loads(rel98.read_text(encoding="utf-8"))
    eff = dict(P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"])
    head = _git("rev-parse", "HEAD")
    anc = {}
    for name, sha in (("cicesq_handoff_75c119da8", "75c119da8ce0715f7ed32ec55688a88c76203af7"), ("cicesq_verified_subject_eff8ca2ce", "eff8ca2ce"), ("cicesq_fix_1f336aa7d", "1f336aa7d"), ("gce_3477da425", "3477da425d6a01d038a573dd5c11d2e74bd34909"), ("sgcci_8a31f8b37", "8a31f8b37de1233fee235f04e5524ac64139b9d0")):
        anc[name] = subprocess.run(["git", "-C", str(C.REPO_ROOT), "merge-base", "--is-ancestor", sha, "HEAD"]).returncode == 0
    app_diff_vs_subject = _git("diff", "--name-only", "eff8ca2ce", "--", "backend/app").splitlines()
    return {
        "schema_version": "sbrc-baseline-and-ownership-receipt/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": "stage-b-search-budget-runtime-closure",
        "branch": _git("rev-parse", "--abbrev-ref", "HEAD"),
        "starting_head_commit": head,
        "ancestry_verified": anc,
        "source_subjects": {
            "cicesq_fresh64_eval_and_full_sweep_subject": "eff8ca2ce (code identical to 1f336aa7d for backend/app; eff8ca2ce only amended the lock JSON)",
            "cicesq_runtime_cycle3_subject": "8f7d6b52f (pre-1f336aa7d; answer_equivalence.py is not on the planner hot path)",
            "cicesq_archive_subject": "75c119da8 (verifier-only commits after eff8ca2ce)",
            "backend_app_files_changed_since_eff8ca2ce_at_cycle0": app_diff_vs_subject,
            "note": "At Cycle 0 the only backend/app change is the telemetry-only planner patch (stop_reason + stage_b block); behaviour neutrality is verified below.",
        },
        "selected_candidate_artifact": {
            "path": P.UNIFIED_REL98_MODEL2_POLICY_PATH,
            "sha256_actual": C.sha256_file(rel98),
            "sha256_expected": "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580",
            "feature_schema_in_artifact": art.get("feature_schema"),
            "feature_dim": len(art.get("feature_names") or []),
            "architecture": art.get("architecture"),
            "model_id": art.get("model_id"),
        },
        "effective_search_engine_flags": {"optimized-s2-deep-prereq-certified": eff, "optimized": dict(P.SEARCH_ENGINES["optimized"])},
        "effective_rel98_profile": dict(P.MODEL2_POLICY_PROFILES["unified_rel98_consolidated"]),
        "product_invariants": {
            "DEFAULT_SEARCH_ENGINE": P.DEFAULT_SEARCH_ENGINE,
            "DEFAULT_MODEL2_POLICY_PROFILE": P.DEFAULT_MODEL2_POLICY_PROFILE,
            "operator_contract_hash_v2": P.operator_contract_hash_v2(),
            "CACHE_VERSION": str(CACHE_VERSION),
            "ALLOW_LIVE_AI": os.environ.get("ALLOW_LIVE_AI"),
        },
        "environment": {"python": sys.version.split()[0], "platform": platform.platform(), "machine": platform.machine(), "cpu_count": os.cpu_count()},
        "read_only_references": {
            "main_head": subprocess.run(["git", "-C", str(C.REPO_ROOT.parents[2]), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
            "ss1_head": subprocess.run(["git", "-C", str(C.REPO_ROOT.parent / "model1-development-optimization"), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
            "main_and_ss1_modified_by_ss2": False,
        },
        "ownership_boundaries": {
            "writable": ["backend/app/simulation/construction/**", "backend/tests/geometry/test_sbrc_*.py", "backend/scripts/verify_sbrc_archive.py", "docs/evaluation/geometry/runs/stage-b-search-budget-runtime-closure/**"],
            "forbidden": ["MAIN", "SS1 worktree", "backend/app/ai/**", "backend/app/main.py", "backend/app/runtime_identity.py", "backend/cache_identity.lock.json", "registry.py", "typed_fact_next.py", "frontend/**", "active_model.json", "historical archives", "Rel98 artifact bytes"],
        },
    }


def reconcile_fresh64() -> dict[str, Any]:
    ev = json.loads((CICESQ / "FRESH_EDUCATIONAL_SIMULATION_EVALUATION.json").read_text(encoding="utf-8"))
    raw = json.loads((CICESQ / "raw/fresh_per_case_results.json").read_text(encoding="utf-8"))
    m0 = raw["arms"]["m0_s2_certified_deep"]
    cand = raw["arms"]["unified_rel98_consolidated"]
    recomputed = AC.compute_amocl_metrics(cand, baseline_rows=m0)
    m0_by = {r["case_id"]: r for r in m0}
    common = [r for r in cand if r["expected_positive"] and r["solved_valid"] and m0_by[r["case_id"]]["solved_valid"]]
    w = sum(1 for r in common if r["first_plan_expanded"] < m0_by[r["case_id"]]["first_plan_expanded"])
    t = sum(1 for r in common if r["first_plan_expanded"] == m0_by[r["case_id"]]["first_plan_expanded"])
    lo = sum(1 for r in common if r["first_plan_expanded"] > m0_by[r["case_id"]]["first_plan_expanded"])
    js = ev["arms"]["unified_rel98_consolidated"]["summary"]
    return {
        "fresh64_first_plan_reconciliation": {
            "raw_source": "construction-intelligence-consolidation-educational-simulation-qualification/raw/fresh_per_case_results.json (generated 2026-12-05T01:54:38Z, committed 0c04e0051)",
            "estimand": "clustered ratio of mean first-plan expanded states, candidate vs matched M0 (same engine optimized-s2-deep-prereq-certified), common-solved positives, clusters = group_key family, bootstrap per amocl_eval_core.compute_amocl_metrics",
            "sample_size_common_solved": len(common),
            "n_clusters": recomputed["clustered_ci95_first_plan_ratio"]["n_clusters"],
            "independent_wins_ties_losses": {"wins": w, "ties": t, "losses": lo},
            "recomputed_from_raw": {
                "wins_ties_losses_first_plan_expanded": recomputed["wins_ties_losses_first_plan_expanded"],
                "clustered_ci95_first_plan_ratio": recomputed["clustered_ci95_first_plan_ratio"],
                "common_first_plan_mean_expanded": recomputed.get("common_first_plan_mean_expanded"),
                "common_baseline_first_plan_mean_expanded": recomputed.get("common_baseline_first_plan_mean_expanded"),
                "wins_ties_losses_total_expanded": recomputed["wins_ties_losses_total_expanded"],
                "clustered_ci95_total_ratio": recomputed["clustered_ci95_total_ratio"],
            },
            "committed_json_values": {
                "wins_ties_losses_first_plan_expanded": js["wins_ties_losses_first_plan_expanded"],
                "clustered_ci95_first_plan_ratio": js["clustered_ci95_first_plan_ratio"],
                "wins_ties_losses_total_expanded": js["wins_ties_losses_total_expanded"],
                "clustered_ci95_total_ratio": js["clustered_ci95_total_ratio"],
            },
            "cicesq_master_report_quoted_values": {
                "wins_ties_losses_first_plan": "15/35/0",
                "clustered_ratio": 0.7665,
                "ci95": [0.6657, 0.8824],
                "wins_ties_losses_total": "4/46/0",
                "total_ratio": 0.9339,
            },
            "finding": (
                "The CICESQ FINAL_MASTER_REPORT (Q6/Q9) quoted statistics from the FIRST Cycle-4.2 execution, in which the evaluation harness "
                "mis-filtered Scene3D section objects and counted CQ_38_CYL_AXIAL / CQ_41_CONE_AXIAL as unsolved (50 common-solved). "
                "The committed raw rows (52 common-solved after the harness filter fix) give 15/37/0, ratio 0.7701, CI95 [0.6712, 0.8861]; "
                "total-expansion 4/48/0, ratio 0.9345. The two added common cases are first-plan ties. The committed JSON is the authoritative value; "
                "the master-report numbers are superseded by this correction layer (CICESQ evidence bytes are not modified)."
            ),
            "corrected_values_authoritative": {
                "wins_ties_losses_first_plan": f"{w}/{t}/{lo}",
                "clustered_ci95_first_plan_ratio": recomputed["clustered_ci95_first_plan_ratio"],
                "wins_ties_losses_total": recomputed["wins_ties_losses_total_expanded"],
                "clustered_ci95_total_ratio": recomputed["clustered_ci95_total_ratio"],
            },
            "fresh64_role_from_now_on": "HISTORICAL_REGRESSION_AND_DIAGNOSTIC_ONLY (exposed and re-evaluated after corrections; not an untouched holdout)",
        }
    }


def hydrate_fresh64() -> list[dict[str, Any]]:
    corpus = json.loads((CICESQ / "inputs/fresh_educational_simulation_corpus.json").read_text(encoding="utf-8"))
    items = []
    for sp in corpus["cases"]:
        if sp.get("spec_kind") == "typed_fact_next_v2":
            if sp.get("expected_bridge_refusal"):
                continue
            br = bridge_verified_facts_to_construction_input(case_id=sp["problem_id"], problem_text=sp["problem_text"], raw_facts_payload=sp["verified_typed_facts"])
            items.append({"case_id": sp["problem_id"], "frame": br.frame, "goal_specs": tuple(br.goal_specs)})
        else:
            it = BG.hydrate_agci_spec(sp)
            items.append({"case_id": sp["problem_id"], "frame": it["frame"], "goal_specs": tuple(it["goal_specs"])})
    return items


def telemetry_neutrality(planner: Any) -> dict[str, Any]:
    raw = json.loads((CICESQ / "raw/fresh_per_case_results.json").read_text(encoding="utf-8"))
    items = hydrate_fresh64()
    arms = {a[0]: a for a in _arms()}
    mapping = {"v5_shipped_optimized": "v5_shipped_optimized", "m0_s2_certified_deep": "m0_s2_certified_deep", "unified_rel98_consolidated": "cicesq_rc"}
    out: dict[str, Any] = {}
    for raw_arm, arm in mapping.items():
        by = {r["case_id"]: r for r in raw["arms"][raw_arm]}
        _, eng, fac = arms[arm]
        mism = []
        for it in items:
            res, _ = C.run_case(planner, it, engine=eng, guide_fac=fac, max_plans=3, profiling=True)
            r = by[it["case_id"]]
            exp_now = int((res.telemetry or {}).get("expanded_states") or 0) + int(((res.telemetry or {}).get("policy_fallback") or {}).get("guided_expanded_states") or 0)
            ops_now = int((res.telemetry or {}).get("candidate_operators_evaluated") or 0)
            if res.status != r["status"] or len(res.plans) != r["plans_returned"] or exp_now != r["expanded_states"] or ops_now != r["candidate_ops"]:
                mism.append({"case_id": it["case_id"], "now": [res.status, len(res.plans), exp_now, ops_now], "cicesq": [r["status"], r["plans_returned"], r["expanded_states"], r["candidate_ops"]]})
        out[arm] = {"cases": len(items), "mismatches": mism}
    out["behaviour_neutral"] = all(not v["mismatches"] for k, v in out.items() if isinstance(v, dict))
    return out


def stage_b_profile_185(planner: Any, wl185: list[dict[str, Any]]) -> dict[str, Any]:
    rows: dict[str, list[dict[str, Any]]] = {}
    for aname, eng, fac in _arms():
        arr = []
        for it in wl185:
            res, ms = C.run_case(planner, it, engine=eng, guide_fac=fac, max_plans=3, profiling=True)
            s = C.stage_summary(res)
            s.update({"uid": it["uid"], "case_id": it["case_id"], "cohort": it["cohort"], "goal_count": len(it["goal_specs"]), "wall_ms": round(ms, 3), "expected_positive": it["expected_positive"]})
            arr.append(s)
        rows[aname] = arr
    agg: dict[str, Any] = {}
    for aname, arr in rows.items():
        pos = [r for r in arr if r["status"] == "GOAL_VERIFIED"]
        sb = [r for r in pos if r["stage_b"]]
        agg[aname] = {
            "goal_verified": len(pos),
            "plan_slots": sum(r["plans"] for r in arr),
            "stop_reasons": None,
            "stage_b_expanded_total": sum(r["stage_b"]["expanded"] for r in sb),
            "stage_b_ms_total": round(sum(r["stage_b"]["elapsed_ms"] for r in sb), 3),
            "stage_a_ms_total": round(sum(float(r["first_plan_verified_ms"] or 0.0) for r in pos), 3),
            "stage_b_budget_exhausted_no_new_plan": sum(1 for r in sb if r["stop_reason"] in ("GLOBAL_EXPANSION_BUDGET_EXHAUSTED", "GLOBAL_OPERATOR_BUDGET_EXHAUSTED", "REQUEST_TIMEOUT") and r["stage_b"]["plans_found"] == 0),
            "stage_b_budget_exhausted_any": sum(1 for r in sb if r["stop_reason"] in ("GLOBAL_EXPANSION_BUDGET_EXHAUSTED", "GLOBAL_OPERATOR_BUDGET_EXHAUSTED", "REQUEST_TIMEOUT")),
            "wall_ms_total": round(sum(r["wall_ms"] for r in arr), 3),
        }
        from collections import Counter

        agg[aname]["stop_reasons"] = dict(sorted(Counter(str(r["stop_reason"]) for r in arr).items()))
    # Hard continuation cohort: RC Stage-B wasted effort (budget exhausted after Plan 1)
    rc = {r["uid"]: r for r in rows["cicesq_rc"]}
    v5 = {r["uid"]: r for r in rows["v5_shipped_optimized"]}
    m0 = {r["uid"]: r for r in rows["m0_s2_certified_deep"]}
    hard = []
    for uid, r in rc.items():
        if r["stage_b"] and r["stop_reason"] in ("GLOBAL_EXPANSION_BUDGET_EXHAUSTED", "GLOBAL_OPERATOR_BUDGET_EXHAUSTED", "REQUEST_TIMEOUT"):
            hard.append({
                "uid": uid, "goal_count": r["goal_count"], "rc_plans": r["plans"], "v5_plans": v5[uid]["plans"], "m0_plans": m0[uid]["plans"],
                "rc_p1_exp": r["first_plan_expanded"], "rc_b_exp": r["stage_b"]["expanded"], "rc_b_ms": r["stage_b"]["elapsed_ms"],
                "rc_b_plans": r["stage_b"]["plans_found"], "rc_b_exp_since_last": r["stage_b"]["expanded_since_last_plan"],
                "rc_last_plan_found_at_b_exp": (r["plan_milestones"][-1]["expanded_states"] - r["first_plan_expanded"]) if r["plan_milestones"] else None,
                "rc_wall_ms": r["wall_ms"], "v5_wall_ms": v5[uid]["wall_ms"], "m0_wall_ms": m0[uid]["wall_ms"], "m0_stop": m0[uid]["stop_reason"],
                "stop_reason": r["stop_reason"],
            })
    hard.sort(key=lambda x: -x["rc_b_ms"])
    return {"aggregate_mp3": agg, "hard_continuation_candidates": hard, "per_case": rows}


def deep_dive(planner: Any, wl185: list[dict[str, Any]]) -> dict[str, Any]:
    by_id = {it["case_id"]: it for it in wl185}
    out: dict[str, Any] = {}
    arms = _arms()
    rel98 = C.guide_factory("unified_rel98_consolidated")
    for cid in FOCUS:
        it = by_id[cid]
        case_doc: dict[str, Any] = {"uid": it["uid"], "goal_kinds": [g.goal_kind for g in it["goal_specs"]]}
        for aname, eng, fac in arms:
            walls, summ = [], None
            for _ in range(3):
                res, ms = C.run_case(planner, it, engine=eng, guide_fac=fac, max_plans=3, profiling=True)
                walls.append(ms)
                summ = C.stage_summary(res)
            summ["wall_ms_median3"] = round(statistics.median(walls), 3)
            case_doc[aname] = summ
        # H3: multi-goal focus preservation off (RC engine otherwise identical)
        res_nf, ms_nf = C.run_case(planner, it, engine="optimized-s2-deep-prereq-certified", guide_fac=rel98, max_plans=3, budget_extra={"preserve_multigoal_focus_across_plans": False}, profiling=True)
        case_doc["h3_rc_without_multigoal_focus_preservation"] = {**C.stage_summary(res_nf), "wall_ms": round(ms_nf, 3)}
        # H4/H7: Rel98 forced off after Plan 1 for all goal counts (first_plan_only), RC engine identical
        res_fp, ms_fp = C.run_case(planner, it, engine="optimized-s2-deep-prereq-certified", guide_fac=rel98, max_plans=3, guide_overrides={"first_plan_only": True}, profiling=True)
        case_doc["h4_rc_rel98_stage_a_only_m0_stage_b"] = {**C.stage_summary(res_fp), "wall_ms": round(ms_fp, 3)}
        # Same-frontier comparison: identical post-Plan-1 checkpoint, continuation with Rel98 vs without
        bd = C.make_budget("optimized-s2-deep-prereq-certified", 3, enable_phase_profiling=True)
        g_a = rel98()
        r_a = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=bd, policy_guide=g_a, stop_after_first_plan=True)
        ck = r_a.continuation_checkpoint
        if ck is not None:
            sf = {}
            for lbl, gd in (("continue_rel98", rel98()), ("continue_m0", None)):
                t0 = time.perf_counter()
                r_b = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=bd, policy_guide=gd, resume_checkpoint=ck, rekey_on_resume=(gd is None))
                sf[lbl] = {**C.stage_summary(r_b), "wall_ms": round((time.perf_counter() - t0) * 1000.0, 3), "plans_total": len(r_b.plans)}
            case_doc["same_frontier_continuation"] = {"checkpoint_base_expanded": ck.base_expanded_states, "checkpoint_frontier": len(ck.frontier), **sf}
        out[cid] = case_doc
    return out


def main() -> int:
    t0 = time.perf_counter()
    planner = DynamicConstructionPlanner(mode="v2")
    receipt = baseline_receipt()
    recon = reconcile_fresh64()
    neutral = telemetry_neutrality(planner)
    recon["telemetry_patch_behaviour_neutrality_on_fresh64"] = neutral
    wl185, _wl24 = C.load_cicesq_workloads()
    hist = json.loads((CICESQ / "FINAL_MATCHED_RUNTIME_QUALIFICATION.json").read_text(encoding="utf-8"))
    d = hist["docker_linux_4c4g_qualification"]["primary_185_powered_workload"]
    recon["historical_runtime_problem_verified_from_committed_receipt"] = {
        "measurement_boundary": "planner search wall-clock only (P.plan_with_policy_fallback, share_deadline=True); NO presentation/Scene3D/projection in the 185 workload",
        "comparator": "v5_shipped_optimized (engine optimized + v5_shipped profile)",
        "mp1_vs_v5_all": d["max_plans_1"]["unified_rel98_consolidated"]["vs_v5_shipped_all"],
        "mp3_vs_v5_all": d["max_plans_3"]["unified_rel98_consolidated"]["vs_v5_shipped_all"],
        "mp3_vs_v5_plan_matched": d["max_plans_3"]["unified_rel98_consolidated"]["vs_v5_shipped_plan_matched"],
        "mp3_top5_plan_matched_deltas": d["max_plans_3"]["unified_rel98_consolidated"]["top_5_plan_matched_mp3_deltas_ms"],
    }
    profile = stage_b_profile_185(planner, wl185)
    dive = deep_dive(planner, wl185)
    C.write_json(RUN_DIR / "BASELINE_AND_OWNERSHIP_RECEIPT.json", receipt)
    C.write_json(RUN_DIR / "CICESQ_EVIDENCE_RECONCILIATION.json", {"schema_version": "sbrc-cicesq-evidence-reconciliation/1", "generated_at_utc": datetime.now(timezone.utc).isoformat(), "append_only_correction_layer": True, **recon})
    C.write_json(RUN_DIR / "raw/cycle0_stage_b_profile_185_mp3.json", {"schema_version": "sbrc-cycle0-stage-b-profile/1", "generated_at_utc": datetime.now(timezone.utc).isoformat(), "host": platform.platform(), **profile})
    C.write_json(RUN_DIR / "raw/cycle0_focus_case_deep_dive.json", {"schema_version": "sbrc-cycle0-focus-deep-dive/1", "generated_at_utc": datetime.now(timezone.utc).isoformat(), "host": platform.platform(), "cases": dive})
    print(json.dumps({"neutral": neutral["behaviour_neutral"], "agg": profile["aggregate_mp3"], "hard_n": len(profile["hard_continuation_candidates"]), "elapsed_s": round(time.perf_counter() - t0, 1)}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
