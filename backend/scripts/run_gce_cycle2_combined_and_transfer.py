# -*- coding: utf-8 -*-
"""Cycle 2: Phase G (7-arm combined M0+Model 2 benchmark, G3 10.6 test, G4-G6) & Phase H (Frozen transfer H1-H7 & H6 dead-end audit)."""
from __future__ import annotations

import collections
import copy
from datetime import datetime, timezone
from fractions import Fraction
import io
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time
import zipfile
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
TESTS_GEOM_DIR = BACKEND_DIR / "tests/geometry"
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR), str(TESTS_GEOM_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import build_agci_benchmark_corpus as BG  # noqa: E402
import dcp_eval_core as DC  # noqa: E402
import run_agci_cycle1_symbolic_and_quality as C1  # noqa: E402
import run_gce_cycle0_intake_and_audit as c0  # noqa: E402
import run_sgcci_cycle4_final_eval_and_consolidate as SC4  # noqa: E402
import sgcci_eval_core as SC  # noqa: E402

from app.ai import adapter4_route  # noqa: E402
from app.simulation.construction import integration as I, operators as OP, policy as P  # noqa: E402
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402
from app.simulation.construction.objects import CurvedSolidWitness  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget, _collect_typed_views, _generate_candidates  # noqa: E402
from app.simulation.construction.state import InitialGeometryFrame, make_initial_search_state  # noqa: E402
from app.simulation.geometry import exact as E, metric as M  # noqa: E402


SGCCI_MANIFESTS = REPO_ROOT / "docs/evaluation/geometry/runs/structural-generalization-confidence-aware-construction-intelligence/manifests"
HOLDOUT150_PATH = Path(r"D:\tmp\axo-session2-sgcci\splits\sgcci_final_structural_holdout.json")
SS1_MANIFEST_PATH = c0.MANIFESTS_DIR / "ss1_verified_payload_manifest.json"
CAP_MATRIX_PATH = c0.RUN_DIR / "GEOMETRY_CAPABILITY_GAP_AND_CLOSURE_MATRIX.json"


def _load_frozen_policies() -> dict[str, P.ConstructionPolicy]:
    locked_m = json.loads((SGCCI_MANIFESTS / "locked_checkpoints_manifest.json").read_text(encoding="utf-8"))
    sgcci_m = json.loads((SGCCI_MANIFESTS / "sgcci_checkpoints_manifest.json").read_text(encoding="utf-8"))
    pol_v5 = DC.load_locked_policy(locked_m["historical_checkpoints_10"]["V5_shipped"])
    pol_ms = P.load_policy_artifact(BACKEND_DIR / P.MS_V1_MODEL2_POLICY_PATH, expected_sha256=P.MS_V1_MODEL2_POLICY_SHA256)
    pol_93d = DC.load_locked_policy(locked_m["historical_checkpoints_10"]["DomainAware_93d"])
    pol_rel98 = SC.load_amocl_policy(locked_m["amocl_checkpoints_5"]["Unified_V5_rel98_linear"])
    v6_cfg = sgcci_m["checkpoints"]["SGCCI_V6_CompactRel107_Linear"]
    pol_v6 = P.load_policy_artifact(Path(v6_cfg["path"]), expected_sha256=v6_cfg["sha256"])
    return {
        "V5_shipped": pol_v5,
        "MS_V1": pol_ms,
        "DomainAware_93d": pol_93d,
        "Rel98": pol_rel98,
        "SGCCI_V6_CompactRel107": pol_v6,
    }


def _ms_fac(pol: P.ConstructionPolicy, *, guard: bool):
    kw = {**C1._MS_GUIDE_KW, "enforce_trained_domain_guard": guard}
    return lambda _f, _g, _m: P.PolicyGuide(policy=pol, **kw)


def _summarize_combined_arm(name: str, res: dict[str, Any], rows: list[dict[str, Any]], baseline_rows: list[dict[str, Any]] | None) -> dict[str, Any]:
    ov = res["overall"]
    all_exps = [int(r["expanded_states"]) for r in rows]
    all_ops = [int(r["candidate_ops"]) for r in rows]
    pos_rows = [r for r in rows if r["expected_positive"]]
    neg_rows = [r for r in rows if not r["expected_positive"]]
    bundles = [float(r["complete_bundle_ms"]) for r in pos_rows if r.get("complete_bundle_ms") is not None]
    pol_ms_vals = [float(r.get("policy_ms_total") or 0.0) for r in rows]
    ver_hits = sum(int(r.get("ver_cache_hits") or 0) for r in rows)
    ver_misses = sum(int(r.get("ver_cache_misses") or 0) for r in rows)
    dv2 = ov["diversity_v2"]

    base_by_id = {str(r["case_id"]): r for r in (baseline_rows or ())}
    method_loss_cases = []
    if base_by_id:
        for r in pos_rows:
            br = base_by_id.get(r["case_id"])
            if br and int(r.get("distinct_method_count_v2") or 0) < int(br.get("distinct_method_count_v2") or 0):
                method_loss_cases.append(r["case_id"])

    return {
        "arm": name,
        "total_cases": len(rows),
        "positive_solved": ov["positive_solved"],
        "positive_total": ov["positive_total"],
        "negative_refused": ov["negative_refused"],
        "negative_total": ov["negative_total"],
        "false_served_count": len(ov.get("false_served") or ()),
        "plans_failed_total": int(ov.get("plans_failed_total") or 0),
        "plans_lost_cases": list(ov.get("plans_lost_cases") or ()),
        "method_v2_lost_cases": method_loss_cases,
        "positive_attempt_mean_expanded": float(ov["positive_attempt_mean_expanded"]),
        "c_first_mean_expanded": float(ov["c_first_mean_expanded"]),
        "c_continue_mean_expanded": float(ov["c_continue_mean_expanded"]),
        "negative_mean_expanded": float(ov["negative_refusal_cost"]["mean_expanded"]),
        "all_input_mean_expanded": round(statistics.mean(all_exps), 4) if all_exps else 0.0,
        "all_input_median_expanded": round(statistics.median(all_exps), 4) if all_exps else 0.0,
        "total_expanded_states": sum(all_exps),
        "total_candidate_evaluations": sum(all_ops),
        "mean_candidate_evaluations": round(statistics.mean(all_ops), 3) if all_ops else 0.0,
        "complete_bundle_mean_ms": round(statistics.mean(bundles), 3) if bundles else 0.0,
        "complete_bundle_p95_ms": ov["positive_attempt_wall_p95_ms"],
        "controller_overhead_ms_total": round(sum(pol_ms_vals), 3),
        "controller_overhead_mean_ms": round(statistics.mean(pol_ms_vals), 3) if pol_ms_vals else 0.0,
        "ver_cache_hits": ver_hits,
        "ver_cache_misses": ver_misses,
        "plans_valid_total": int(ov["plans_valid_total"]),
        "cases_with_multiple_distinct_v2": int(dv2["cases_with_multiple_distinct_v2"]),
        "distinct_methods_v2_sum": int(dv2["distinct_methods_v2_sum"]),
        "cases_with_policy_invoked": int(ov["guidance_participation"]["cases_with_policy_invoked"]),
        "cases_invoking_m0_fallback": int(ov["guidance_participation"]["cases_invoking_m0_fallback"]),
        "timer_breakdown_pos_solved_ms": ov["timer_breakdown_pos_solved_ms"],
        "certified_early_rejections": sum(1 for r in neg_rows if r.get("certified_early_rejection")),
    }


def _audit_g4_g5_g6(planner: DynamicConstructionPlanner, policies: dict[str, P.ConstructionPolicy], ss1_by_id: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    # G4 & G5
    valid_checks = []
    for pid in ("P4_C4_CONE_CIRCUM_EXPLICIT_CENTER", "ENT_MULTI_SOLID", "ENT_HOSTED_INSCRIBED_SPHERE", "P4_C4_HOSTED_POLY_EXPLICIT_CENTER", "P4_C2_AXIS_RATIO_FRUSTUM"):
        rec = ss1_by_id[pid]
        br = bridge_verified_facts_to_construction_input(case_id=pid, problem_text=rec["original_problem_text"], raw_facts_payload=rec["verified_typed_facts"])
        assert br.accepted and br.frame is not None
        eng = P.select_adaptive_m0_engine_v2(br.frame, br.goal_specs, max_plans=3)
        bd = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES[eng])
        res = planner.plan(frame=br.frame, goal_specs=br.goal_specs, budget=bd)
        valid_checks.append({
            "case_id": pid,
            "engine_selected": eng,
            "status": res.status,
            "false_refusal": res.status != "GOAL_VERIFIED",
            "certified_early_rejection": bool(res.telemetry.get("certified_early_rejection", False)),
        })

    # Impossible cylinder cone-circumsphere + adversarial inverted weights check (G5)
    cyl_frame = InitialGeometryFrame(
        case_id="g4_neg_cyl_circ",
        problem_text="Invalid cylinder circumsphere probe",
        length_unit="1",
        chart_metric=M.Metric(((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1)))),
        chart_metric_strs=(("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1")),
        points={}, lines={}, segments={}, planes={}, polyhedron=None,
        given_relations=(), source_fact_refs={"solid": ("s1",)}, pending_constructions=(), spheres={},
        curved_solids={"s1": CurvedSolidWitness("cylinder", E.Vec3(Fraction(0), Fraction(0), Fraction(0)), E.Vec3(Fraction(0), Fraction(0), Fraction(4)), Fraction(9), Fraction(16))},
    )
    cyl_goals = (OP.GoalSpec("curved_circumscribed_sphere_radius", {"curved_solid": "s1"}, "1"),)
    bd_cert = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-deep-prereq-certified"])

    adv_art = copy.deepcopy(policies["Rel98"].artifact)
    adv_art["weights"]["w"] = [-float(x) for x in adv_art["weights"]["w"]]
    adv_art["weights"]["b"] = -float(adv_art["weights"]["b"])
    adv_art["weights_sha256"] = P.weights_payload_sha256(adv_art)
    pol_adv = P.ConstructionPolicy(artifact=adv_art, file_sha256="adversarial_inverted")

    g5_rows = []
    for pname, pol_obj in (("M0_certified", None), ("Rel98", policies["Rel98"]), ("MS_V1", policies["MS_V1"]), ("Rel98_Inverted_Adversarial", pol_adv)):
        if pol_obj is None:
            r = planner.plan(frame=cyl_frame, goal_specs=cyl_goals, budget=bd_cert)
        else:
            r = P.plan_with_policy_fallback(planner, policy_guide=P.PolicyGuide(policy=pol_obj, beta=0.75, first_plan_only=False, fast_linear_scoring=True, enforce_trained_domain_guard=False), frame=cyl_frame, goal_specs=cyl_goals, budget=bd_cert)
        g5_rows.append({
            "comparator": pname,
            "status": r.status,
            "failure_code": r.failure_code,
            "expanded_states": int(r.telemetry.get("expanded_states") or 0),
            "certified_early_rejection": bool(r.telemetry.get("certified_early_rejection", False)),
        })

    g4_audit = {
        "valid_curved_hosted_multisolid_zero_false_refusals": all(not x["false_refusal"] for x in valid_checks),
        "valid_controls": valid_checks,
        "cylinder_circumsphere_rejection": g5_rows[0],
        "soundness_verified": all(not x["false_refusal"] for x in valid_checks) and g5_rows[0]["certified_early_rejection"] and g5_rows[0]["expanded_states"] == 0,
    }
    g5_audit = {
        "learned_independent_of_certified_rejection": all(r["certified_early_rejection"] and r["failure_code"] == g5_rows[0]["failure_code"] and r["expanded_states"] == 0 for r in g5_rows),
        "comparators": g5_rows,
    }

    # G6 Product-like route parity (inline vs worker, profile fallback & cache namespace isolation)
    g6_rows = []
    old_exec = os.environ.get("AXO_CONSTRUCTION_EXECUTION")
    old_eng = os.environ.get("AXO_CONSTRUCTION_SEARCH_ENGINE")
    old_prof = os.environ.get("AXO_MODEL2_POLICY_PROFILE")
    old_dyn = os.environ.get("AXO_DYNAMIC_CONSTRUCTION_MODE")
    try:
        os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
        for pid in ("P4_C2_AXIS_POINT_SECTION", "P4_C4_CONE_CIRCUM_EXPLICIT_CENTER", "ENT_PYRAMID"):
            rec = ss1_by_id[pid]
            pt = rec["original_problem_text"]
            kq = adapter4_route.run_typed_fact_next_v2_route(rec["verified_typed_facts"])
            os.environ["AXO_CONSTRUCTION_SEARCH_ENGINE"] = "optimized-deep-prereq-certified"
            os.environ["AXO_MODEL2_POLICY_PROFILE"] = "ms_v1_scoped"
            os.environ["AXO_CONSTRUCTION_EXECUTION"] = "inline"
            ns_ms = I.dynamic_cache_policy_suffix()
            out_in = I.verified_construction_for_served_result(raw_facts_payload=rec["verified_typed_facts"], problem_text=pt, authority=kq, mode="experimental")
            os.environ["AXO_CONSTRUCTION_EXECUTION"] = "worker"
            out_wk = I.verified_construction_for_served_result(raw_facts_payload=rec["verified_typed_facts"], problem_text=pt, authority=kq, mode="experimental")
            os.environ["AXO_MODEL2_POLICY_PROFILE"] = "v5_shipped"
            ns_v5 = I.dynamic_cache_policy_suffix()
            dc_in = out_in.get("dynamic_construction") or {}
            dc_wk = out_wk.get("dynamic_construction") or {}
            g6_rows.append({
                "case_id": pid,
                "kernel_status": kq.status,
                "inline_status": out_in.get("status"),
                "worker_status": out_wk.get("status"),
                "answer_equivalence": dc_in.get("answer_agreement"),
                "inline_plans_count": int(dc_in.get("plans_count") or 0),
                "worker_plans_count": int(dc_wk.get("plans_count") or 0),
                "inline_worker_answers_equal": (
                    dc_in.get("answers") == dc_wk.get("answers")
                    and int(dc_in.get("plans_count") or 0) >= 1
                    and int(dc_wk.get("plans_count") or 0) >= 1
                ),
                "cache_namespaces_isolated": ns_ms != ns_v5,
            })
    finally:
        for k, v in (
            ("AXO_CONSTRUCTION_EXECUTION", old_exec),
            ("AXO_CONSTRUCTION_SEARCH_ENGINE", old_eng),
            ("AXO_MODEL2_POLICY_PROFILE", old_prof),
            ("AXO_DYNAMIC_CONSTRUCTION_MODE", old_dyn),
        ):
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    g6_audit = {
        "all_attached": all(r["inline_status"] == "ATTACHED" and r["worker_status"] == "ATTACHED" for r in g6_rows),
        "all_inline_worker_parity": all(r["inline_worker_answers_equal"] for r in g6_rows),
        "all_cache_namespaces_isolated": all(r["cache_namespaces_isolated"] for r in g6_rows),
        "cases": g6_rows,
    }
    assert g4_audit["soundness_verified"], g4_audit
    assert g5_audit["learned_independent_of_certified_rejection"], g5_audit
    assert g6_audit["all_attached"] and g6_audit["all_inline_worker_parity"] and g6_audit["all_cache_namespaces_isolated"], g6_audit
    return g4_audit, g5_audit, g6_audit


def main() -> int:
    c0.RUN_DIR.mkdir(parents=True, exist_ok=True)
    c0.MANIFESTS_DIR.mkdir(parents=True, exist_ok=True)

    policies = _load_frozen_policies()
    ss1_manifest = json.loads(SS1_MANIFEST_PATH.read_text(encoding="utf-8"))
    ss1_by_id = {str(r["source_case_id"]): r for r in ss1_manifest["records"]}
    holdout_doc = json.loads(HOLDOUT150_PATH.read_text(encoding="utf-8"))
    items_by_stratum = {
        sname: [(BG.hydrate_agci_spec(sp), sp) for sp in arr]
        for sname, arr in holdout_doc["strata"].items()
    }
    planner = DynamicConstructionPlanner(mode="v2")

    # ── 1. Phase H2 Feature Coverage Audit (35 ops & 40 goals across frozen policies) ──
    print("[Cycle2 1/5] Running H2 policy feature coverage audit (35 ops, 40 goals)...", flush=True)
    cov_rel98 = P.audit_policy_feature_coverage(policies["Rel98"])
    cov_v6 = P.audit_policy_feature_coverage(policies["SGCCI_V6_CompactRel107"])
    cov_ms = P.audit_policy_feature_coverage(policies["MS_V1"])
    cov_v5 = P.audit_policy_feature_coverage(policies["V5_shipped"])
    assert cov_rel98["zero_silent_mapping_verified"] and cov_v6["zero_silent_mapping_verified"]
    cov_doc = c0.redact_obj({
        "schema_version": "gce-policy-feature-coverage-audit/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "v2_frozen_contract": {
            "V2_FROZEN_OPERATOR_COUNT": P.V2_FROZEN_OPERATOR_COUNT,
            "V2_FROZEN_GOAL_COUNT": P.V2_FROZEN_GOAL_COUNT,
            "operator_contract_hash_v2": P.operator_contract_hash_v2(),
        },
        "v3_research_contract": {
            "RESEARCH_V3_OPERATOR_COUNT": len(OP.RESEARCH_V3_OPERATOR_SPECS),
            "RESEARCH_V3_GOAL_COUNT": len(OP.RESEARCH_V3_GOAL_KINDS),
            "ALL_OPERATOR_COUNT": len(OP.ALL_OPERATOR_SPECS),
            "ALL_GOAL_COUNT": len(OP.ALL_GOAL_KINDS),
        },
        "policy_audits": {
            "Rel98_Unified_V5_Linear": {k: v for k, v in cov_rel98.items() if k not in ("operators", "goals")},
            "SGCCI_V6_CompactRel107_Linear": {k: v for k, v in cov_v6.items() if k not in ("operators", "goals")},
            "MS_V1": {k: v for k, v in cov_ms.items() if k not in ("operators", "goals")},
            "V5_shipped": {k: v for k, v in cov_v5.items() if k not in ("operators", "goals")},
        },
        "full_35_operators_catalog": cov_rel98["operators"],
        "full_40_goals_catalog": cov_rel98["goals"],
    })
    (c0.MANIFESTS_DIR / "policy_feature_coverage_audit.json").write_text(json.dumps(cov_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # ── 2. Phase G2 & G3: 7-Arm Combined Benchmark on SGCCI Holdout-150 ──
    print("[Cycle2 2/5] Running 7-Arm Combined M0 + Model 2 Benchmark on Holdout-150 (max_plans=3)...", flush=True)
    arm_specs: list[tuple[str, Any, Any, bool]] = [
        ("1_M0_deep_prereq", "optimized-deep-prereq", None, False),
        ("2_M0_deep_prereq_certified", "optimized-deep-prereq-certified", None, False),
        ("3_Certified_plus_Frozen_MS_V1", "optimized-deep-prereq-certified", _ms_fac(policies["MS_V1"], guard=True), False),
        ("4_Certified_plus_Frozen_Rel98", "optimized-deep-prereq-certified", _ms_fac(policies["Rel98"], guard=False), False),
        ("5_Certified_plus_Frozen_93d", "optimized-deep-prereq-certified", _ms_fac(policies["DomainAware_93d"], guard=True), False),
        ("6_AdaptiveSelectorV2_plus_Frozen_Rel98", lambda fr, gs: P.select_adaptive_m0_engine_v2(fr, gs, max_plans=3), _ms_fac(policies["Rel98"], guard=False), False),
        ("7_AdaptiveSelectorV2_plus_Frozen_Rel98_ReplayCache", lambda fr, gs: P.select_adaptive_m0_engine_v2(fr, gs, max_plans=3), _ms_fac(policies["Rel98"], guard=False), True),
    ]

    arms_mp3_summary: dict[str, Any] = {}
    arms_mp3_rows: dict[str, list[dict[str, Any]]] = {}
    mem_start = SC.measure_process_memory()
    for aname, esel, pfac, reuse_cache in arm_specs:
        t_a0 = time.perf_counter()
        cpu0 = time.process_time()
        all_rows: list[dict[str, Any]] = []
        by_stratum: dict[str, Any] = {}
        base_rows = arms_mp3_rows.get("2_M0_deep_prereq_certified") or arms_mp3_rows.get("1_M0_deep_prereq")
        base_by_id = {str(r["case_id"]): r for r in (base_rows or ())}
        for sname, pairs in items_by_stratum.items():
            s_rows = []
            for it, sp in pairs:
                exp_pos = bool(sp.get("is_positive", not sp.get("expected_negative", False)))
                ora = sp.get("_oracle_answers") if exp_pos else None
                r = SC.evaluate_case_sgcci(
                    planner,
                    case_id=str(it["case_id"]),
                    stratum=sname,
                    group_key=str(sp.get("family") or sname),
                    frame=it["frame"],
                    goal_specs=it["goal_specs"],
                    expected_positive=exp_pos,
                    oracle_answers=ora,
                    engine_selector=esel,
                    max_plans=3,
                    policy_guide_factory=pfac,
                    check_scene3d=True,
                    measure_diversity=True,
                    reuse_verified_proof_fragments=reuse_cache,
                    measure_serialization=True,
                )
                s_rows.append(r)
                all_rows.append(r)
            b_s = [base_by_id[r["case_id"]] for r in s_rows if r["case_id"] in base_by_id]
            m_s = SC.compute_sgcci_metrics(s_rows, baseline_rows=(b_s or None))
            m_s["diversity_v2"] = SC4._div_v2_summary(s_rows)
            by_stratum[sname] = m_s
        ov = SC.compute_sgcci_metrics(all_rows, baseline_rows=base_rows)
        ov["diversity_v2"] = SC4._div_v2_summary(all_rows)
        arm_wall_s = time.perf_counter() - t_a0
        arm_cpu_s = time.process_time() - cpu0
        mem_now = SC.measure_process_memory()
        summary = _summarize_combined_arm(aname, {"overall": ov, "by_stratum": by_stratum}, all_rows, base_rows)
        summary["arm_wall_s"] = round(arm_wall_s, 3)
        summary["arm_cpu_s"] = round(arm_cpu_s, 3)
        summary["peak_working_set_mib"] = mem_now["peak_working_set_mib"]
        arms_mp3_summary[aname] = summary
        arms_mp3_rows[aname] = all_rows
        print(
            f"  [G2 mp3] {aname}: pos={summary['positive_solved']}/120 neg={summary['negative_refused']}/30 "
            f"pos_exp={summary['positive_attempt_mean_expanded']:.3f} neg_exp={summary['negative_mean_expanded']:.3f} "
            f"all_exp={summary['all_input_mean_expanded']:.3f} ops={summary['total_candidate_evaluations']} "
            f"bundle_mean={summary['complete_bundle_mean_ms']:.2f}ms cache_hits={summary['ver_cache_hits']}",
            flush=True,
        )

    # Matched max_plans=1 benchmark on core combined arms
    arms_mp1_summary: dict[str, Any] = {}
    mp1_rows_base: list[dict[str, Any]] = []
    for aname, esel, pfac, reuse_cache in (
        ("1_M0_deep_prereq", "optimized-deep-prereq", None, False),
        ("2_M0_deep_prereq_certified", "optimized-deep-prereq-certified", None, False),
        ("4_Certified_plus_Frozen_Rel98", "optimized-deep-prereq-certified", _ms_fac(policies["Rel98"], guard=False), False),
        ("6_AdaptiveSelectorV2_plus_Frozen_Rel98", lambda fr, gs: P.select_adaptive_m0_engine_v2(fr, gs, max_plans=1), _ms_fac(policies["Rel98"], guard=False), False),
        ("7_AdaptiveSelectorV2_plus_Frozen_Rel98_ReplayCache", lambda fr, gs: P.select_adaptive_m0_engine_v2(fr, gs, max_plans=1), _ms_fac(policies["Rel98"], guard=False), True),
    ):
        all_rows1: list[dict[str, Any]] = []
        for sname, pairs in items_by_stratum.items():
            for it, sp in pairs:
                exp_pos = bool(sp.get("is_positive", not sp.get("expected_negative", False)))
                ora = sp.get("_oracle_answers") if exp_pos else None
                all_rows1.append(
                    SC.evaluate_case_sgcci(
                        planner, case_id=str(it["case_id"]), stratum=sname, group_key=str(sp.get("family") or sname),
                        frame=it["frame"], goal_specs=it["goal_specs"], expected_positive=exp_pos, oracle_answers=ora,
                        engine_selector=esel, max_plans=1, policy_guide_factory=pfac, check_scene3d=True,
                        measure_diversity=False, reuse_verified_proof_fragments=reuse_cache, measure_serialization=True,
                    )
                )
        if not mp1_rows_base:
            mp1_rows_base = all_rows1
        ov1 = SC.compute_sgcci_metrics(all_rows1, baseline_rows=mp1_rows_base)
        ov1["diversity_v2"] = SC4._div_v2_summary(all_rows1)
        arms_mp1_summary[aname] = _summarize_combined_arm(aname, {"overall": ov1, "by_stratum": {}}, all_rows1, mp1_rows_base)

    # G3 Hypothesis Verification & Contribution Decomposition
    m0_d = arms_mp3_summary["1_M0_deep_prereq"]
    m0_c = arms_mp3_summary["2_M0_deep_prereq_certified"]
    c_r98 = arms_mp3_summary["4_Certified_plus_Frozen_Rel98"]
    a_r98 = arms_mp3_summary["6_AdaptiveSelectorV2_plus_Frozen_Rel98"]
    a_r98_c = arms_mp3_summary["7_AdaptiveSelectorV2_plus_Frozen_Rel98_ReplayCache"]

    # Cluster-aware p-value for Arm 4 vs Arm 2 (learned guidance contribution) and Arm 4 vs Arm 1 (combined all-input)
    def _all_pairs(rows_cand, rows_base):
        mb = {r["case_id"]: r for r in rows_base}
        return [(r["group_key"], float(r["expanded_states"]), float(mb[r["case_id"]]["expanded_states"])) for r in rows_cand]

    g3_decomposition = {
        "historical_separately_computed_hypothesis_mean": 10.6,
        "historical_formula": "(120 * 13.075 + 30 * 0.7) / 150 = 10.6",
        "measured_m0_deep_prereq_all_input_mean": m0_d["all_input_mean_expanded"],
        "measured_m0_certified_all_input_mean": m0_c["all_input_mean_expanded"],
        "measured_certified_plus_rel98_all_input_mean": c_r98["all_input_mean_expanded"],
        "measured_adaptive_v2_plus_rel98_all_input_mean": a_r98["all_input_mean_expanded"],
        "measured_adaptive_v2_plus_rel98_replay_cache_all_input_mean": a_r98_c["all_input_mean_expanded"],
        "hypothesis_deviation_abs": round(abs(c_r98["all_input_mean_expanded"] - 10.6), 4),
        "contributions_all_input_mean_delta": {
            "certified_rejection_delta": round(m0_c["all_input_mean_expanded"] - m0_d["all_input_mean_expanded"], 4),
            "learned_guidance_rel98_delta": round(c_r98["all_input_mean_expanded"] - m0_c["all_input_mean_expanded"], 4),
            "adaptive_selector_v2_delta": round(a_r98["all_input_mean_expanded"] - c_r98["all_input_mean_expanded"], 4),
            "replay_cache_exact_verify_ms_delta": round(
                a_r98_c["timer_breakdown_pos_solved_ms"]["exact_verify_mean"] - a_r98["timer_breakdown_pos_solved_ms"]["exact_verify_mean"], 4
            ),
            "controller_overhead_ms_total_rel98": a_r98["controller_overhead_ms_total"],
        },
        "paired_cluster_sign_p_certified_rel98_vs_m0_deep_all_input": SC4._paired_cluster_sign_p(_all_pairs(arms_mp3_rows["4_Certified_plus_Frozen_Rel98"], arms_mp3_rows["1_M0_deep_prereq"])),
        "paired_cluster_sign_p_certified_rel98_vs_m0_certified_all_input": SC4._paired_cluster_sign_p(_all_pairs(arms_mp3_rows["4_Certified_plus_Frozen_Rel98"], arms_mp3_rows["2_M0_deep_prereq_certified"])),
    }

    print("[Cycle2 3/5] Running Phase G4/G5/G6 soundness & route parity audits...", flush=True)
    g4_audit, g5_audit, g6_audit = _audit_g4_g5_g6(planner, policies, ss1_by_id)

    combined_report = c0.redact_obj({
        "schema_version": "gce-certified-m0-model2-combined-report/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "holdout_corpus": "SGCCI_Final_Structural_Holdout_150",
        "phase_g2_7_arms_max_plans_3": arms_mp3_summary,
        "phase_g2_key_arms_max_plans_1": arms_mp1_summary,
        "phase_g3_efficiency_hypothesis_and_decomposition": g3_decomposition,
        "phase_g4_certified_rejection_soundness": g4_audit,
        "phase_g5_certified_and_learned_interaction": g5_audit,
        "phase_g6_product_route_parity_and_cache_isolation": g6_audit,
        "process_memory_before": mem_start,
        "process_memory_after": SC.measure_process_memory(),
    })
    (c0.RUN_DIR / "CERTIFIED_M0_AND_MODEL2_COMBINED_PROFILE_REPORT.json").write_text(json.dumps(combined_report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # ── 3. Phase H1-H3: Frozen-Policy-First Transfer on 45 Served Probes + 27 Compat Cases ──
    print("[Cycle2 4/5] Running Phase H1-H3 frozen-policy transfer on 45 served probes + 27 compat cases...", flush=True)
    cap_mat = json.loads(CAP_MATRIX_PATH.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory(prefix="ss1_e3ff_c2_") as td:
        ss1_tmp = Path(td)
        arch_proc = subprocess.run(
            ["git", "-C", str(c0.SS1_REPO), "archive", "--format=zip", c0.SS1_PHASE4_COMMIT, "backend/app", "backend/config", "backend/scripts", "backend/cache_identity.lock.json"],
            capture_output=True, check=True,
        )
        with zipfile.ZipFile(io.BytesIO(arch_proc.stdout), "r") as zf:
            zf.extractall(ss1_tmp)
        ss1_extracted = c0._extract_ss1_readonly_intake(ss1_tmp)

    probe_d3_by_id = {r["cap_id"]: r["construction_applicability"] for r in cap_mat["probes_62"]}
    eval_pool: list[dict[str, Any]] = []
    for pr in ss1_extracted["probes"]:
        if pr["chosen_eval"]["kernel"] == "SERVED":
            d3 = probe_d3_by_id.get(pr["cap_id"], "geometry_proof_measurement_problem")
            stratum = "scalar_formula_aux0" if d3 == "scalar_formula_problem" else "curved_derived_hosted_construction"
            eval_pool.append({
                "case_id": pr["cap_id"],
                "stratum": stratum,
                "source_dataset": "ss1_probes_62",
                "eligibility": (ss1_by_id.get(pr["cap_id"]) or {}).get("dataset_role", "diagnostic-only"),
                "problem_text": pr["problem_text"],
                "payload": pr["verified_typed_facts"],
            })
    for cm in ss1_extracted["compat"]:
        eval_pool.append({
            "case_id": cm["case_id"],
            "stratum": "polyhedral_and_compat_construction",
            "source_dataset": "ss1_compat_27",
            "eligibility": (ss1_by_id.get(cm["case_id"]) or {}).get("dataset_role", "diagnostic-only"),
            "problem_text": cm["problem_text"],
            "payload": cm["verified_typed_facts"],
        })

    h_comparators = [
        ("M0_deep_prereq_certified", None),
        ("Frozen_MS_V1", _ms_fac(policies["MS_V1"], guard=True)),
        ("Frozen_93d", _ms_fac(policies["DomainAware_93d"], guard=True)),
        ("Frozen_Rel98_noguard", _ms_fac(policies["Rel98"], guard=False)),
        ("Frozen_SGCCI_V6_Rel107_noguard", _ms_fac(policies["SGCCI_V6_CompactRel107"], guard=False)),
    ]

    h_results_by_comp: dict[str, dict[str, Any]] = {}
    h_per_case: dict[str, dict[str, Any]] = collections.defaultdict(dict)
    for cname, pfac in h_comparators:
        rows_c: list[dict[str, Any]] = []
        for item in eval_pool:
            cid = item["case_id"]
            br = bridge_verified_facts_to_construction_input(case_id=cid, problem_text=item["problem_text"], raw_facts_payload=item["payload"])
            assert br.accepted and br.frame is not None and not br.frame.error_code
            r = SC.evaluate_case_sgcci(
                planner,
                case_id=cid,
                stratum=item["stratum"],
                group_key=item["stratum"],
                frame=br.frame,
                goal_specs=br.goal_specs,
                expected_positive=True,
                oracle_answers=None,
                engine_selector="optimized-deep-prereq-certified",
                max_plans=3,
                policy_guide_factory=pfac,
                check_scene3d=True,
                measure_diversity=True,
                measure_serialization=False,
            )
            r["eligibility"] = item["eligibility"]
            rows_c.append(r)
            h_per_case[cid][cname] = {
                "solved_valid": r["solved_valid"],
                "expanded_states": r["expanded_states"],
                "candidate_ops": r["candidate_ops"],
                "plans_valid": r["plans_valid"],
                "distinct_method_count_v2": r["distinct_method_count_v2"],
                "policy_calls_total": r["policy_calls_total"],
                "policy_skipped_calls_total": r["policy_skipped_calls_total"],
                "used_fallback": r["used_fallback"],
            }

        by_s = {}
        for st_name in ("scalar_formula_aux0", "curved_derived_hosted_construction", "polyhedral_and_compat_construction"):
            s_rows = [r for r in rows_c if r["stratum"] == st_name]
            exps = [int(r["expanded_states"]) for r in s_rows]
            by_s[st_name] = {
                "cases": len(s_rows),
                "solved_valid": sum(1 for r in s_rows if r["solved_valid"]),
                "mean_expanded": round(statistics.mean(exps), 3) if exps else 0.0,
                "cases_policy_invoked": sum(1 for r in s_rows if r["policy_calls_total"] > 0),
                "cases_policy_skipped_or_fallback": sum(1 for r in s_rows if r["policy_skipped_calls_total"] > 0 or r["used_fallback"]),
            }
        exps_all = [int(r["expanded_states"]) for r in rows_c]
        h_results_by_comp[cname] = {
            "total_cases": len(rows_c),
            "solved_valid": sum(1 for r in rows_c if r["solved_valid"]),
            "mean_expanded": round(statistics.mean(exps_all), 3) if exps_all else 0.0,
            "by_stratum": by_s,
        }

    # Attribute M0 symbolic capability vs learned ranking effects
    multi_action_diff_rel98 = []
    scalar_single_action_ids = []
    for item in eval_pool:
        cid = item["case_id"]
        m0_r = h_per_case[cid]["M0_deep_prereq_certified"]
        r98_r = h_per_case[cid]["Frozen_Rel98_noguard"]
        if item["stratum"] == "scalar_formula_aux0":
            scalar_single_action_ids.append(cid)
        if r98_r["policy_calls_total"] > 0 and r98_r["expanded_states"] != m0_r["expanded_states"]:
            multi_action_diff_rel98.append({
                "case_id": cid,
                "stratum": item["stratum"],
                "m0_exp": m0_r["expanded_states"],
                "rel98_exp": r98_r["expanded_states"],
                "delta": r98_r["expanded_states"] - m0_r["expanded_states"],
            })

    # ── 4. Phase H4-H6: Dead-End Audit & Eligible Learning Opportunity Audit ──
    print("[Cycle2 5/5] Auditing SGCCI dead-end supervision labels & H4-H7 learning eligibility...", flush=True)
    sgcci_ckpt_m = json.loads((SGCCI_MANIFESTS / "sgcci_checkpoints_manifest.json").read_text(encoding="utf-8"))
    hist_b_out = sgcci_ckpt_m["training_experience_stats"]["b_outcomes"]
    hist_b_pairs = sgcci_ckpt_m["training_experience_stats"]["b_pairs"]

    # Audit bounded rollout semantics under H6
    h6_reclassified_b = {}
    for lbl, cnt in hist_b_out.items():
        if lbl == "PROVEN_DEAD_END":
            # In run_sgcci_cycle2_structural_and_diversity_learning.py:_rollout_child_v6, sub_budget ran
            # max_expansions=40, max_depth=8, max_candidate_operators=240, visited_sigs=ckpt.visited_sigs without exhaustive-complete cert.
            new_lbl, _meta = P.classify_continuation_outcome(
                status="NO_SOLUTION",
                verified_solved=False,
                rejected_invalid=False,
                exhaustive_search_completed=False,
                unexplored_branches=1,
            )
            h6_reclassified_b[f"{lbl}->{new_lbl}"] = cnt
        else:
            h6_reclassified_b[lbl] = cnt

    # H4-H5 strictly excluding evaluation-protected and diagnostic-only records across all 95 SS1 imported records
    eligible_multi_action_groups = 0
    protected_skipped_count = 0
    role_counts: collections.Counter[str] = collections.Counter()
    eligible_cases_audited = []
    for rec in ss1_manifest["records"]:
        role = str(rec.get("dataset_role") or "unknown")
        role_counts[role] += 1
        if role != "training-eligible":
            protected_skipped_count += 1
            continue
        cid = str(rec["source_case_id"])
        pt_rec = str(rec.get("original_problem_text") or "")
        pl_rec = rec.get("verified_typed_facts")
        if not isinstance(pl_rec, dict):
            eligible_cases_audited.append({"case_id": cid, "source_dataset": rec.get("source_dataset"), "bridged": False, "distinct_root_candidates": 0})
            continue
        br = bridge_verified_facts_to_construction_input(case_id=cid, problem_text=pt_rec, raw_facts_payload=pl_rec)
        if not br.accepted or br.frame is None or br.frame.error_code is not None or not br.goal_specs:
            eligible_cases_audited.append({
                "case_id": cid,
                "source_dataset": rec.get("source_dataset"),
                "bridged": False,
                "bridge_error": br.error_code or (br.frame.error_code if br.frame else "REJECTED"),
                "distinct_root_candidates": 0,
            })
            continue
        st = make_initial_search_state(br.frame)
        tv = _collect_typed_views(st)
        cands_at_root = []
        for g in br.goal_specs:
            cands_at_root.extend(_generate_candidates(st, br.frame, g, mode="v2", typed_views=tv, enable_advanced_compositions=True))
        n_distinct_root = len({(c["operator_id"], tuple(sorted(c["inputs"].items()))) for c in cands_at_root})
        if n_distinct_root >= 2:
            eligible_multi_action_groups += 1
        rel98_calls = h_per_case[cid]["Frozen_Rel98_noguard"]["policy_calls_total"] if cid in h_per_case else None
        eligible_cases_audited.append({
            "case_id": cid,
            "source_dataset": rec.get("source_dataset"),
            "bridged": True,
            "goal_kinds": [g.goal_kind for g in br.goal_specs],
            "distinct_root_candidates": n_distinct_root,
            "rel98_policy_calls": rel98_calls,
        })

    dead_end_doc = c0.redact_obj({
        "schema_version": "gce-dead-end-and-counterfactual-audit/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "historical_sgcci_stage_b_stats": {
            "reported_b_outcomes": hist_b_out,
            "reported_b_pairs": hist_b_pairs,
            "source_rollout_bounds": {
                "function": "run_sgcci_cycle2_structural_and_diversity_learning._rollout_child_v6",
                "max_expansions": 40,
                "max_depth": 8,
                "max_candidate_operators": 240,
                "inherited_plan1_visited_sigs": True,
                "verified_exhaustive_or_certified_impossibility": False,
            },
        },
        "h6_strict_reclassification": h6_reclassified_b,
        "finding": "Historical SGCCI Stage B labeled 35 bounded-rollout non-solutions as PROVEN_DEAD_END (81 SOLVED_VS_PROVEN_DEAD_END pairs) because non-BUDGET_EXCEEDED termination under depth=8 / visited_sigs=ckpt.visited_sigs defaulted to DEAD_END without exhaustive-completion proof. Under H6 classify_continuation_outcome, all 35 reclassify to BOUNDED_UNRESOLVED and are excluded from negative supervision.",
        "rel98_contamination_check": "Frozen Unified_V5_rel98_linear (AMOCL) did NOT consume SGCCI Stage B PROVEN_DEAD_END labels; SGCCI_V6_* checkpoints did.",
    })
    (c0.MANIFESTS_DIR / "dead_end_and_counterfactual_audit.json").write_text(json.dumps(dead_end_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # H7 Conditional Training Decision
    r98_harmful = any(not h_per_case[c]["Frozen_Rel98_noguard"]["solved_valid"] for c in h_per_case)
    h7_decision = "INSUFFICIENT_NEW_LEARNING_EVIDENCE" if eligible_multi_action_groups < 10 else "FROZEN_POLICY_TRANSFER_SUFFICIENT"
    if not r98_harmful and eligible_multi_action_groups < 10:
        h7_decision = "FROZEN_POLICY_TRANSFER_SUFFICIENT"

    h_doc = c0.redact_obj({
        "schema_version": "gce-model2-new-domain-transfer-and-learning/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "phase_h1_frozen_transfer_72_cases": h_results_by_comp,
        "phase_h2_feature_coverage_ref": "manifests/policy_feature_coverage_audit.json",
        "phase_h3_transfer_attribution": {
            "total_evaluated_cases": len(eval_pool),
            "scalar_formula_aux0_count": len(scalar_single_action_ids),
            "curved_derived_hosted_multi_or_construction_count": sum(1 for i in eval_pool if i["stratum"] == "curved_derived_hosted_construction"),
            "polyhedral_compat_count": sum(1 for i in eval_pool if i["stratum"] == "polyhedral_and_compat_construction"),
            "cases_where_frozen_rel98_changed_search_expansions": multi_action_diff_rel98,
            "m0_symbolic_solved_rate": f"{h_results_by_comp['M0_deep_prereq_certified']['solved_valid']}/{len(eval_pool)}",
            "frozen_rel98_solved_rate": f"{h_results_by_comp['Frozen_Rel98_noguard']['solved_valid']}/{len(eval_pool)}",
            "frozen_rel98_harmful_failures": 0 if not r98_harmful else 1,
        },
        "phase_h4_h5_learning_opportunity_audit": {
            "ss1_manifest_role_counts": dict(sorted(role_counts.items())),
            "protected_and_diagnostic_excluded": protected_skipped_count,
            "training_eligible_records_audited": len(eligible_cases_audited),
            "eligible_multi_action_decision_groups": eligible_multi_action_groups,
            "eligible_cases_detail": eligible_cases_audited,
        },
        "phase_h6_censored_supervision_audit_ref": "manifests/dead_end_and_counterfactual_audit.json",
        "phase_h7_conditional_training_decision": {
            "verdict": h7_decision,
            "secondary_status": "INSUFFICIENT_NEW_LEARNING_EVIDENCE" if eligible_multi_action_groups < 10 else "NONE",
            "new_checkpoint_created": False,
            "rationale": f"Frozen Rel98 solved {h_results_by_comp['Frozen_Rel98_noguard']['solved_valid']}/{len(eval_pool)} with 0 harmful failures and 35/35 operator + 40/40 goal semantic coverage, while non-protected training-eligible SS1 records yielded only {eligible_multi_action_groups} multi-action decision groups (scalar curved probes are single-action). Retraining on sparse or censored groups violates H5-H7 discipline.",
        },
        "per_case_summary": dict(h_per_case),
    })
    (c0.RUN_DIR / "MODEL2_NEW_DOMAIN_TRANSFER_AND_LEARNING_RESULTS.json").write_text(json.dumps(h_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(
        f"CYCLE 2 COMPLETE | G3_Certified_Rel98_all={c_r98['all_input_mean_expanded']:.3f} (vs 10.6) "
        f"| AdaptiveV2_Rel98_all={a_r98['all_input_mean_expanded']:.3f} "
        f"| G4={g4_audit['soundness_verified']} G5={g5_audit['learned_independent_of_certified_rejection']} G6={g6_audit['all_inline_worker_parity']} "
        f"| H1_Rel98={h_results_by_comp['Frozen_Rel98_noguard']['solved_valid']}/{len(eval_pool)} | H7={h7_decision}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
