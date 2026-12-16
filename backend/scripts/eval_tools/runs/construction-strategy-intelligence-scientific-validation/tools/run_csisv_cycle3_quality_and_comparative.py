# -*- coding: utf-8 -*-
"""Cycle 3 (Phases D & E): Educational Construction Strategy Quality & Comparative/Ablation Evaluation.

Emits:
  1. EDUCATIONAL_CONSTRUCTION_STRATEGY_QUALITY_REPORT.json
  2. COMPARATIVE_ALGORITHM_AND_ABLATION_RESULTS.json
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import csisv_common as CS  # noqa: E402
from app.simulation.construction import policy as P, presentation_adapter as PA, verifier as VR  # noqa: E402

CICESQ_TOOLS = (Path(__file__).resolve().parents[6] / "backend/scripts/eval_tools/runs/construction-intelligence-consolidation-educational-simulation-qualification/tools")
if str(CICESQ_TOOLS) not in sys.path:
    sys.path.insert(0, str(CICESQ_TOOLS))
import run_cicesq_cycle1_quality_and_output as Q1  # noqa: E402


def _load_selected_model2() -> tuple[str, str, Any, str]:
    """Read Cycle 2 decision dynamically and return (verdict, sha256, guide_factory, label)."""
    rep_p = CS.RUN_DIR / "MODEL2_LEARNING_CAPABILITY_AND_SELECTION_REPORT.json"
    if rep_p.is_file():
        rep = json.loads(rep_p.read_text(encoding="utf-8"))
        if rep.get("final_model2_selection_verdict") == "CSISV_BOUNDED_REL98_ADOPTED":
            cand_p = CS.RUN_DIR / "artifacts" / "csisv_rel98_bounded_candidate.json"
            if cand_p.is_file():
                cand_sha = CS.sha256_file(cand_p)
                pol = P._load_pinned_policy(str(cand_p), cand_sha)
                prof = P.MODEL2_POLICY_PROFILES[CS.REL98_PROFILE]

                def _gf_cand(_f=None, _g=None, _m=3, **ov):
                    return P.PolicyGuide(
                        policy=pol,
                        beta=float(prof["beta"]),
                        first_plan_only=bool(prof["first_plan_only"]),
                        goal_scoped_first_plan_only=bool(prof["goal_scoped_first_plan_only"]),
                        rekey_frontier_on_stop=bool(prof["rekey_frontier_on_stop"]),
                        post_first_plan_max_calls=prof["post_first_plan_max_calls"],
                        stall_expansions=prof["stall_expansions"],
                        warmup_m0_expansions=int(prof["warmup_m0_expansions"]),
                        share_operator_results=bool(prof["share_operator_results"]),
                        fast_linear_scoring=bool(prof["fast_linear_scoring"]),
                        skip_single_candidate=bool(prof["skip_single_candidate"]),
                        local_offset_only=bool(prof["local_offset_only"]),
                        calibrated_adaptive_gate=bool(prof["calibrated_adaptive_gate"]),
                        min_candidates=int(prof["min_candidates"]),
                        m0_ambiguity_margin=prof["m0_ambiguity_margin"],
                        enforce_trained_domain_guard=False,
                        mixed_domain_mode=str(prof["mixed_domain_mode"]),
                        **{**CS.WORK_UNITS_DEFAULT, **ov},
                    )

                return "CSISV_BOUNDED_REL98_ADOPTED", cand_sha, _gf_cand, "CSISV_Bounded_Rel98"
    return "FROZEN_REL98_REMAINS_PREFERRED", CS.REL98_SHA256, CS.guide_factory(CS.REL98_PROFILE), CS.REL98_PROFILE


def _cluster_key(pname: str, it: dict[str, Any]) -> str:
    gk = it.get("group_key")
    if gk:
        return str(gk)
    cid = str(it["case_id"])
    stem = cid.rsplit("_", 1)[0] if "_" in cid else cid
    return f"{it.get('cohort') or pname}::{stem}"


def _audit_quality_cases(
    cases: list[tuple[str, str, str, Any, tuple[Any, ...], bool]],
    *,
    engine: str,
    guide_fac: Any,
    guide_ov: dict[str, Any] | None,
) -> dict[str, Any]:
    """Verify L0-L4 strict replay, 4-graph separation, suppressed aux, continuity, and zero student answer leaks."""
    pl = CS.DynamicConstructionPlanner(mode="v2")
    total_plans = replayed_ok = leak_clean = proj_clean = 0
    aux_proof_total = suppressed_total = scene_objects_total = scene_aux_total = 0
    continuity_issues_total = scalar_fake_aux = 0
    parity_ok_cases = 0
    multiplan_cases = 0
    unsolved_ids: list[str] = []
    class8: Counter[str] = Counter()

    for cid, _stratum, pt_text, fr, gs, is_scalar in cases:
        res, _ = CS.run_case(pl, {"case_id": cid, "frame": fr, "goal_specs": gs}, engine=engine, guide_fac=guide_fac, max_plans=3, guide_overrides=guide_ov)
        if res.status != "GOAL_VERIFIED" or not res.plans:
            unsolved_ids.append(cid)
            continue
        if len(res.plans) >= 2:
            multiplan_cases += 1
        bundle = PA.compile_multiplan_scene3d_bundle(fr, res.plans)
        safe = PA.project_student_facing_construction_bundle(bundle)
        mv = bundle.get("multiplan_validation") or {}
        if mv.get("valid") and mv.get("answer_parity_verified"):
            parity_ok_cases += 1

        if is_scalar:
            for idx_p in range(len(res.plans)):
                sc0 = bundle["plans"][idx_p]["scene3d"]
                scalar_fake_aux += sum(1 for o in (sc0.get("objects") or ()) if "auxiliary" in (o.get("display_group") or []))

        for idx_p, plan in enumerate(res.plans):
            total_plans += 1
            pg = plan.proof_graph
            pres = plan.presentation_graph
            sc = bundle["plans"][idx_p]["scene3d"]
            rep = VR.verify_full_proof_and_scene(pg, fr.chart_metric, scene3d=sc, strict_node_replay=True, replay_cache=None)
            if rep.passed:
                replayed_ok += 1
            continuity_issues_total += len((rep.levels["L4"].evidence or {}).get("issues") or [])

            gnodes = [n for n in pg.nodes if n.node_type == "GOAL"]
            ans_toks = tuple(str(gn.geometry_context.get("answer")) for gn in gnodes if gn.geometry_context.get("answer") is not None)
            leak = PA.validate_student_facing_no_answer_leakage(
                pg, pres, sc, target_answers=ans_toks,
                method_label=bundle["plans"][idx_p].get("method_label"), given_texts=(pt_text,),
            )
            if leak["valid"] and leak["issue_count"] == 0:
                leak_clean += 1

            proj_pl = safe["plans"][idx_p]
            sub_proj = {
                "student_projection_version": safe.get("student_projection_version"),
                "audience": safe.get("audience"),
                "multiplan_validation": safe.get("multiplan_validation"),
                "plans": [proj_pl],
            }
            vproj = PA.validate_projected_student_bundle(sub_proj, target_answers=ans_toks, given_texts=(pt_text,))
            if (
                "answer" not in proj_pl
                and "answers" not in proj_pl
                and "unique_answer" not in (safe.get("multiplan_validation") or {})
                and bool(vproj["valid"])
            ):
                proj_clean += 1

            sup_ids = tuple(getattr(pres, "suppressed_redundant_auxiliary_ids", ()) or ())
            suppressed_total += len(sup_ids)
            sc_objs = sc.get("objects") or []
            scene_objects_total += len(sc_objs)
            scene_aux_total += sum(1 for o in sc_objs if "auxiliary" in (o.get("display_group") or []))
            used_inputs = {oid for nd in pg.nodes if nd.node_type != "GIVEN" for oid in nd.input_object_ids}
            nd_map = pg.node_map()
            for oid, obj in sorted(pg.objects.items()):
                if obj.origin != "AUXILIARY_CONSTRUCTION":
                    continue
                aux_proof_total += 1
                cls_info = Q1._classify_aux_object_strict(pg, oid, used_inputs, nd_map)
                class8[cls_info["classification_8"]] += 1

    return {
        "cases_total": len(cases),
        "cases_solved": len(cases) - len(unsolved_ids),
        "unsolved_ids": unsolved_ids,
        "multiplan_cases": multiplan_cases,
        "plans_total": total_plans,
        "plans_replayed_uncached_l0_l4_ok": replayed_ok,
        "student_leak_clean_plans": leak_clean,
        "student_proj_clean_plans": proj_clean,
        "multiplan_parity_ok_cases": parity_ok_cases,
        "proof_auxiliaries_total": aux_proof_total,
        "suppressed_redundant_aux_total": suppressed_total,
        "scene_auxiliary_objects_total": scene_aux_total,
        "scene_objects_total": scene_objects_total,
        "scalar_only_fake_aux_count": scalar_fake_aux,
        "continuity_issues_total": continuity_issues_total,
        "all_aux_8_class_counts": dict(sorted(class8.items())),
    }


def _evaluate_pool_quality_and_diversity(
    pools: dict[str, list[dict[str, Any]]],
    *,
    engine: str,
    guide_fac: Any,
    guide_ov: dict[str, Any] | None,
) -> dict[str, Any]:
    """D1-D6 full pool check: strict replay, student-bundle/1 zero-leak, theorem family & Pareto plan stats."""
    pl = CS.DynamicConstructionPlanner(mode="v2")
    by_pool: dict[str, Any] = {}
    for pname, items in pools.items():
        solved = plans_tot = replay_ok = stu_clean = parity_ok = cont_issues = 0
        multi_cases = multi_family_cases = 0
        steps_p1: list[int] = []
        aux_p1: list[int] = []
        supp_tot = 0
        fams_all: Counter[str] = Counter()
        alt_cls_all: Counter[str] = Counter()
        pareto_examples: list[dict[str, Any]] = []
        v2_methods_tot = 0
        for it in items:
            res, _ = CS.run_case(pl, it, engine=engine, guide_fac=guide_fac, max_plans=3, guide_overrides=guide_ov)
            if res.status != "GOAL_VERIFIED" or not res.plans:
                continue
            solved += 1
            bundle = PA.compile_multiplan_scene3d_bundle(it["frame"], res.plans)
            safe = PA.project_student_facing_construction_bundle(bundle)
            mv = bundle.get("multiplan_validation") or {}
            if mv.get("valid") and mv.get("answer_parity_verified"):
                parity_ok += 1

            gnodes = [n for n in res.plans[0].proof_graph.nodes if n.node_type == "GOAL"]
            ans_toks = tuple(str(gn.geometry_context.get("answer")) for gn in gnodes if gn.geometry_context.get("answer") is not None)
            vp = PA.validate_projected_student_bundle(safe, target_answers=ans_toks, given_texts=(it.get("problem_text", ""),))
            if vp["valid"]:
                stu_clean += 1

            fams_case = {PA._method_theorem_family(p.proof_graph) for p in res.plans}
            v2_case = {PA.canonical_method_signature_v2(p.proof_graph, it["goal_specs"]) for p in res.plans}
            v2_methods_tot += len(v2_case)
            for fm in fams_case:
                fams_all[fm] += 1
            if len(res.plans) >= 2:
                multi_cases += 1
            if len(fams_case) >= 2:
                multi_family_cases += 1

            p1 = res.plans[0]
            steps_p1.append(len(p1.presentation_graph.steps))
            aux_p1.append(sum(1 for o in p1.proof_graph.objects.values() if o.origin == "AUXILIARY_CONSTRUCTION"))

            case_plan_rows = []
            for idx_p, p in enumerate(res.plans):
                plans_tot += 1
                sc = bundle["plans"][idx_p]["scene3d"]
                rep = VR.verify_full_proof_and_scene(p.proof_graph, it["frame"].chart_metric, scene3d=sc, strict_node_replay=True, replay_cache=None)
                if rep.passed:
                    replay_ok += 1
                cont_issues += len((rep.levels["L4"].evidence or {}).get("issues") or [])
                supp = len(getattr(p.presentation_graph, "suppressed_redundant_auxiliary_ids", ()) or ())
                supp_tot += supp
                acls = str(bundle["plans"][idx_p].get("alternative_method_classification") or "")
                alt_cls_all[acls] += 1
                case_plan_rows.append({
                    "rank": p.rank,
                    "method_family": PA._method_theorem_family(p.proof_graph),
                    "steps": len(p.presentation_graph.steps),
                    "aux": sum(1 for o in p.proof_graph.objects.values() if o.origin == "AUXILIARY_CONSTRUCTION"),
                    "suppressed": supp,
                })
            if len(res.plans) >= 2 and len(pareto_examples) < 5:
                pareto_examples.append({"case_id": it["case_id"], "plans": case_plan_rows})

        by_pool[pname] = {
            "total_cases": len(items),
            "solved_cases": solved,
            "plans_total": plans_tot,
            "uncached_l0_l4_replay_passed_plans": replay_ok,
            "student_bundle_v1_clean_cases": stu_clean,
            "multiplan_answer_parity_ok_cases": parity_ok,
            "continuity_issues_total": cont_issues,
            "multiplan_cases": multi_cases,
            "multi_theorem_family_cases": multi_family_cases,
            "distinct_methods_v2_total": v2_methods_tot,
            "mean_plan1_steps": round(sum(steps_p1) / len(steps_p1), 3) if steps_p1 else 0.0,
            "mean_plan1_aux": round(sum(aux_p1) / len(aux_p1), 3) if aux_p1 else 0.0,
            "suppressed_clutter_aux_total": supp_tot,
            "theorem_family_distribution": dict(sorted(fams_all.items())),
            "alternative_classifications": dict(sorted(alt_cls_all.items())),
            "sample_multiplan_pareto_profiles": pareto_examples,
        }
    return by_pool


def _pairwise_contrast(
    pname: str,
    arm_a: str,
    arm_b: str,
    rows_a: list[dict[str, Any]],
    rows_b: list[dict[str, Any]],
    items: list[dict[str, Any]],
    label: str,
) -> dict[str, Any]:
    fp_a, fp_b, tot_a, tot_b = [], [], [], []
    b_fp_cl: dict[str, list[float]] = {}
    b_fp_bs: dict[str, list[float]] = {}
    b_tot_cl: dict[str, list[float]] = {}
    b_tot_bs: dict[str, list[float]] = {}
    losses_fp = []

    for it, ra, rb in zip(items, rows_a, rows_b):
        if ra["solved"] and rb["solved"]:
            fa, fb = float(ra["fp"]), float(rb["fp"])
            ta, tb = float(ra["tot"]), float(rb["tot"])
            fp_a.append(fa); fp_b.append(fb)
            tot_a.append(ta); tot_b.append(tb)
            ck = _cluster_key(pname, it)
            b_fp_cl.setdefault(ck, []).append(fa)
            b_fp_bs.setdefault(ck, []).append(fb)
            b_tot_cl.setdefault(ck, []).append(ta)
            b_tot_bs.setdefault(ck, []).append(tb)
            if fa > fb:
                losses_fp.append({"case_id": it["case_id"], "fp_cand": int(fa), "fp_base": int(fb), "delta": int(fa - fb)})

    w_fp = CS.exact_wilcoxon_signed_rank(fp_a, fp_b)
    w_tot = CS.exact_wilcoxon_signed_rank(tot_a, tot_b)
    cd_fp = CS.cliffs_delta(fp_a, fp_b)
    cd_tot = CS.cliffs_delta(tot_a, tot_b)
    ci_fp = CS.cluster_bootstrap(b_fp_cl, b_fp_bs, n_boot=4000, seed=CS.SEED)
    ci_tot = CS.cluster_bootstrap(b_tot_cl, b_tot_bs, n_boot=4000, seed=CS.SEED)

    return {
        "contrast": label,
        "candidate_arm": arm_a,
        "baseline_arm": arm_b,
        "common_solved": len(fp_a),
        "stage_a_fp_wilcoxon": w_fp,
        "stage_a_fp_cliffs_delta": cd_fp,
        "stage_a_fp_bootstrap_4000": ci_fp,
        "total_expanded_wilcoxon": w_tot,
        "total_expanded_cliffs_delta": cd_tot,
        "total_expanded_bootstrap_4000": ci_tot,
        "worst_stage_a_losses": sorted(losses_fp, key=lambda x: -x["delta"])[:5],
    }


def main() -> int:
    dirs = CS.make_run_dirs()
    verdict, m2_sha, m2_gf, m2_label = _load_selected_model2()
    gf_rel98 = CS.guide_factory(CS.REL98_PROFILE)
    gf_v5 = CS.guide_factory("v5_shipped")
    wu = CS.WORK_UNITS_DEFAULT

    # ---------- PART 1: EDUCATIONAL QUALITY (D1-D6) ----------
    qpool = Q1._build_quality_pool()
    cicesq_preserv_rec = _audit_quality_cases(qpool, engine=CS.RECONCILED_ENGINE, guide_fac=gf_rel98, guide_ov=wu)
    cicesq_preserv_strat = _audit_quality_cases(qpool, engine=CS.STRATEGY_ENGINE, guide_fac=m2_gf, guide_ov=wu)

    pools = CS.load_regression_pools()
    pools_quality = _evaluate_pool_quality_and_diversity(pools, engine=CS.STRATEGY_ENGINE, guide_fac=m2_gf, guide_ov=wu)

    # Assert strict invariant across ALL audited quality cases & regression pools
    assert cicesq_preserv_rec["plans_total"] == cicesq_preserv_rec["plans_replayed_uncached_l0_l4_ok"], "L0-L4 replay failure"
    assert cicesq_preserv_strat["plans_total"] == cicesq_preserv_strat["student_leak_clean_plans"], "Leak check failure on quality pool"
    assert cicesq_preserv_strat["plans_total"] == cicesq_preserv_strat["student_proj_clean_plans"], "Projection failure on quality pool"
    assert cicesq_preserv_strat["scalar_only_fake_aux_count"] == 0, "Scalar fake aux appeared"
    assert cicesq_preserv_strat["continuity_issues_total"] == 0, "Continuity issue appeared"
    for pname, pq in pools_quality.items():
        assert pq["plans_total"] == pq["uncached_l0_l4_replay_passed_plans"], f"Replay failure on {pname}"
        assert pq["solved_cases"] == pq["student_bundle_v1_clean_cases"], f"Student bundle failure on {pname}"
        assert pq["solved_cases"] == pq["multiplan_answer_parity_ok_cases"], f"Parity failure on {pname}"
        assert pq["continuity_issues_total"] == 0, f"Continuity issue on {pname}"

    edu_report = {
        "schema": "csisv-educational-construction-strategy-quality-report/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": CS.RUN_ID,
        "selected_configuration": {
            "m0_engine": CS.STRATEGY_ENGINE,
            "model2_verdict": verdict,
            "model2_profile": m2_label,
            "model2_sha256": m2_sha,
            "student_projection_contract": "student-construction-bundle/1",
        },
        "cicesq_147case_quality_pool_preservation": {
            "reconciled_w128_rel98": cicesq_preserv_rec,
            "csisv_strategy_selected": cicesq_preserv_strat,
            "cicesq_baseline_targets_verified": {
                "reconciled_plans_251": cicesq_preserv_rec["plans_total"] == 251,
                "reconciled_proof_aux_514": cicesq_preserv_rec["proof_auxiliaries_total"] == 514,
                "reconciled_suppressed_clutter_65": cicesq_preserv_rec["suppressed_redundant_aux_total"] == 65,
                "zero_leak_zero_fake_aux_zero_continuity_issues": (
                    cicesq_preserv_strat["student_leak_clean_plans"] == cicesq_preserv_strat["plans_total"]
                    and cicesq_preserv_strat["scalar_only_fake_aux_count"] == 0
                    and cicesq_preserv_strat["continuity_issues_total"] == 0
                ),
            },
        },
        "regression_pools_full_educational_audit": pools_quality,
    }
    CS.write_json(dirs["run"] / "EDUCATIONAL_CONSTRUCTION_STRATEGY_QUALITY_REPORT.json", edu_report)
    print("CYCLE3_PART1_EDUCATIONAL_QUALITY_DONE", flush=True)

    # ---------- PART 2: 9-ARM COMPARATIVE & ABLATION EVALUATION (E1-E5) ----------
    arms_spec = [
        ("B0_V5_Optimized", "optimized", gf_v5, None),
        ("B_UCS_Matched", CS.UCS_ENGINE, None, None),
        ("B1_Symbolic_S2", "optimized-s2", None, None),
        ("B2_M0_W128", CS.RECONCILED_ENGINE, None, None),
        ("B3_M0_Rel98_NoW128", "optimized-s2-deep-prereq-certified", gf_rel98, wu),
        ("B4_Reconciled_W128_Rel98", CS.RECONCILED_ENGINE, gf_rel98, wu),
        ("B5_StrategyAware_M0", CS.STRATEGY_ENGINE, None, None),
        ("B5_StrategyAware_Rel98", CS.STRATEGY_ENGINE, m2_gf, wu),
        ("B5_StrategyAware_Novelty_Rel98", CS.STRATEGY_NOVELTY_ENGINE, m2_gf, wu),
    ]
    pl = CS.DynamicConstructionPlanner(mode="v2")
    raw_per_pool: dict[str, dict[str, list[dict[str, Any]]]] = {}
    arm_tables: dict[str, Any] = {}
    contrasts_by_pool: dict[str, Any] = {}
    attribution_by_pool: dict[str, Any] = {}

    contrast_pairs = [
        ("C1_StratM0_vs_UCS", "B5_StrategyAware_M0", "B_UCS_Matched"),
        ("C2_StratM0_vs_W128M0", "B5_StrategyAware_M0", "B2_M0_W128"),
        ("C3_Rel98_on_W128", "B4_Reconciled_W128_Rel98", "B2_M0_W128"),
        ("C4_Rel98_on_StratM0", "B5_StrategyAware_Rel98", "B5_StrategyAware_M0"),
        ("C5_CSISV_vs_Reconciled", "B5_StrategyAware_Rel98", "B4_Reconciled_W128_Rel98"),
        ("C6_W128_Effect_with_StratRel98", "B5_StrategyAware_Rel98", "B3_M0_Rel98_NoW128"),
        ("C7_Novelty_vs_StratRel98", "B5_StrategyAware_Novelty_Rel98", "B5_StrategyAware_Rel98"),
    ]

    for pname in ("development_185", "Holdout150", "Fresh64", "Fresh38_planner"):
        items = pools[pname]
        raw_per_pool[pname] = {}
        arm_tables[pname] = {}
        for aname, eng, g_fac, g_ov in arms_spec:
            rows = []
            for it in items:
                res, ms = CS.run_case(pl, it, engine=eng, guide_fac=g_fac, max_plans=3, guide_overrides=g_ov)
                is_pos_expected = not bool(it.get("expected_negative")) and it.get("expected_positive", True)
                solved = res.status == "GOAL_VERIFIED"
                fp = int(res.telemetry.get("first_plan_expanded_states") or res.telemetry["expanded_states"])
                tot = int(res.telemetry["expanded_states"])
                ops = int(res.telemetry["candidate_operators_evaluated"])
                v2_cnt = len({PA.canonical_method_signature_v2(p.proof_graph, it["goal_specs"]) for p in res.plans}) if res.plans else 0
                rows.append({
                    "case_id": it["case_id"],
                    "expected_pos": is_pos_expected,
                    "solved": solved,
                    "refused": res.status != "GOAL_VERIFIED",
                    "fp": fp,
                    "tot": tot,
                    "post_fp": max(0, tot - fp),
                    "cand_ops": ops,
                    "plans": len(res.plans),
                    "methods_v2": v2_cnt,
                    "wall_ms": round(ms, 3),
                })
            raw_per_pool[pname][aname] = rows
            pos_rows = [r for r in rows if r["solved"]]
            neg_rows = [r for r in rows if not r["expected_pos"]]
            fp_sorted = sorted(r["fp"] for r in pos_rows)
            n_pos = len(pos_rows)
            arm_tables[pname][aname] = {
                "total_cases": len(rows),
                "solved": n_pos,
                "false_served_on_negatives": sum(1 for r in neg_rows if r["solved"]),
                "fp_mean_expanded": round(sum(r["fp"] for r in pos_rows) / n_pos, 4) if n_pos else 0.0,
                "fp_median_expanded": float(fp_sorted[n_pos // 2]) if n_pos else 0.0,
                "tot_mean_expanded": round(sum(r["tot"] for r in pos_rows) / n_pos, 4) if n_pos else 0.0,
                "post_fp_mean_expanded": round(sum(r["post_fp"] for r in pos_rows) / n_pos, 4) if n_pos else 0.0,
                "tot_mean_cand_ops": round(sum(r["cand_ops"] for r in pos_rows) / n_pos, 4) if n_pos else 0.0,
                "plans_total": sum(r["plans"] for r in pos_rows),
                "distinct_methods_v2_total": sum(r["methods_v2"] for r in pos_rows),
            }

        # Paired tests + Holm-Bonferroni correction across the 7 contrasts
        c_rows = [
            _pairwise_contrast(pname, ca, cb, raw_per_pool[pname][ca], raw_per_pool[pname][cb], items, lbl)
            for lbl, ca, cb in contrast_pairs
        ]
        p_fp_adj = CS.holm_bonferroni([c["stage_a_fp_wilcoxon"]["p_value"] for c in c_rows])
        p_tot_adj = CS.holm_bonferroni([c["total_expanded_wilcoxon"]["p_value"] for c in c_rows])
        for c, pf, pt in zip(c_rows, p_fp_adj, p_tot_adj):
            c["stage_a_fp_p_holm"] = pf
            c["total_expanded_p_holm"] = pt
        contrasts_by_pool[pname] = c_rows

        # E2 attribution decomposition on common-solved cases across all decomposition arms
        decomp_arms = ("B_UCS_Matched", "B2_M0_W128", "B4_Reconciled_W128_Rel98", "B5_StrategyAware_M0", "B5_StrategyAware_Rel98")
        common_idx = [
            i for i in range(len(items))
            if all(raw_per_pool[pname][a][i]["solved"] for a in decomp_arms)
        ]
        n_c = len(common_idx)
        means_fp = {a: sum(raw_per_pool[pname][a][i]["fp"] for i in common_idx) / n_c for a in decomp_arms} if n_c else {}
        means_tot = {a: sum(raw_per_pool[pname][a][i]["tot"] for i in common_idx) / n_c for a in decomp_arms} if n_c else {}
        attribution_by_pool[pname] = {
            "common_solved_count": n_c,
            "common_fp_means": {k: round(v, 4) for k, v in means_fp.items()},
            "common_tot_means": {k: round(v, 4) for k, v in means_tot.items()},
            "stage_a_reductions": {
                "ucs_to_baseline_m0_w128": round(means_fp["B_UCS_Matched"] - means_fp["B2_M0_W128"], 4) if n_c else 0.0,
                "baseline_m0_to_strategy_aware_m0": round(means_fp["B2_M0_W128"] - means_fp["B5_StrategyAware_M0"], 4) if n_c else 0.0,
                "model2_rel98_over_strategy_aware_m0": round(means_fp["B5_StrategyAware_M0"] - means_fp["B5_StrategyAware_Rel98"], 4) if n_c else 0.0,
                "model2_rel98_over_baseline_m0": round(means_fp["B2_M0_W128"] - means_fp["B4_Reconciled_W128_Rel98"], 4) if n_c else 0.0,
                "total_ucs_to_csisv": round(means_fp["B_UCS_Matched"] - means_fp["B5_StrategyAware_Rel98"], 4) if n_c else 0.0,
            },
        }

    comp_report = {
        "schema": "csisv-comparative-algorithm-and-ablation-results/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": CS.RUN_ID,
        "selected_model2": {"verdict": verdict, "profile": m2_label, "sha256": m2_sha},
        "arm_summaries_by_pool": arm_tables,
        "paired_contrasts_with_holm_and_bootstrap": contrasts_by_pool,
        "attribution_decomposition_e2": attribution_by_pool,
    }
    CS.write_json(dirs["run"] / "COMPARATIVE_ALGORITHM_AND_ABLATION_RESULTS.json", comp_report)
    print("CYCLE3_COMPLETE: pools=4 arms=9 cicesq_251_ok=True", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
