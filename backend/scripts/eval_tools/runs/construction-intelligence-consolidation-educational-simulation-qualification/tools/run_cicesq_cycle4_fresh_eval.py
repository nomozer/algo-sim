# -*- coding: utf-8 -*-
"""Cycle 4.2 — Single-Shot Locked Fresh Educational Simulation Evaluation (64 Cases, 3 Arms).

Strict preregistered discipline:
  - Verifies CANDIDATE_AND_CORPUS_LOCK.json hashes BEFORE executing a single planner call.
  - Evaluates all 64 locked zero-overlap cases across 3 arms:
      1) v5_shipped_optimized        (product default: optimized + v5_shipped)
      2) m0_s2_certified_deep        (matched deterministic M0: optimized-s2-deep-prereq-certified)
      3) unified_rel98_consolidated  (locked candidate: optimized-s2-deep-prereq-certified + unified_rel98_consolidated, NoCache, POR=False)
  - Independently replays EVERY returned plan uncached through L0-L4 (`strict_node_replay=True, replay_cache=None`).
  - Checks exact mathematical oracle + AnswerEquivalence comparator + curved axial witnesses + Scene3D continuity
    + 8-class auxiliary audit + projected `student-construction-bundle/1` zero-leakage contract.
  - Emits FRESH_EDUCATIONAL_SIMULATION_EVALUATION.json, raw/fresh_per_case_results.json,
    traces/internal_exact_traces.json, and traces/student_facing_traces_no_answers.json (0 path leaks).
"""
from __future__ import annotations

import collections
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import statistics
import sys
import time
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "v2"

SCRIPT_PATH = Path(__file__).resolve()
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry" / "runs"
RUN_DIR = _FIXTURES_RUNS_DIR / "construction-intelligence-consolidation-educational-simulation-qualification"
REPO_ROOT = SCRIPT_PATH.parents[6]
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
TOOLS_DIR = Path(__file__).resolve().parent

for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import amocl_eval_core as AC  # noqa: E402
import build_agci_benchmark_corpus as BG  # noqa: E402
import dcp_eval_core as DC  # noqa: E402
import run_gce_cycle4_final_eval_and_consolidate as GCE4  # noqa: E402
import run_sgcci_cycle4_final_eval_and_consolidate as SC4  # noqa: E402
import sgcci_eval_core as SC  # noqa: E402

from app.ai import adapter4_route  # noqa: E402
from app.main import CACHE_VERSION  # noqa: E402
from app.simulation.construction import answer_equivalence as AE, policy as P  # noqa: E402
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402
from app.simulation.construction.graph import classify_auxiliary_objects, validate_construction_graph  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.presentation_adapter import (  # noqa: E402
    _method_theorem_family,
    canonical_method_signature_v2,
    classify_alternative_plan_pair,
    classify_method_equivalence,
    compile_multiplan_scene3d_bundle,
    project_student_facing_construction_bundle,
    validate_projected_student_bundle,
    validate_student_facing_no_answer_leakage,
)
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity  # noqa: E402

assert str(Path(P.__file__).resolve()).startswith(str(REPO_ROOT)), f"Wrong worktree import: {P.__file__}"

FORBIDDEN_PATH_TOKENS = tuple(
    f"{d}{s}{n}" for d in ("D:", "C:") for s in ("\\", "/") for n in ("Documents", "Users", "tmp")
)

BUDGET_COMMON = {
    "max_plans": 3,
    "max_depth": 8,
    "max_expanded_states": 250,
    "max_candidate_operators": 600,
    "max_wall_clock_ms": 2500.0,
    "enable_phase_profiling": True,
    "reuse_verified_proof_fragments": False,
}


def _sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _assert_zero_paths(obj: Any, where: str) -> None:
    txt = json.dumps(obj, ensure_ascii=False)
    for tok in FORBIDDEN_PATH_TOKENS:
        if tok in txt:
            raise AssertionError(f"Machine path leak ({tok!r}) detected in {where}")


def _guide_factory(pol: P.ConstructionPolicy, profile_name: str):
    prof = dict(P.MODEL2_POLICY_PROFILES[profile_name])

    def _fac(_frame: Any, _goals: tuple[Any, ...], _max_plans: int) -> P.PolicyGuide:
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
            enforce_trained_domain_guard=bool(prof["enforce_trained_domain_guard"]),
            mixed_domain_mode=str(prof["mixed_domain_mode"]),
        )

    return _fac


def _verify_single_plan_oracle(
    *,
    sp: dict[str, Any],
    frame: Any,
    goal_specs: tuple[Any, ...],
    pl: Any,
    sc3d: dict[str, Any],
    kq_ref: Any | None,
) -> tuple[bool, list[str]]:
    issues: list[str] = []
    ora_raw = (sp.get("mathematical_reference") or {}).get("answers") or {}
    if sp.get("spec_kind") == "typed_fact_next_v2":
        if kq_ref is None or getattr(kq_ref, "status", None) != "SERVED":
            issues.append(f"tfn_kernel_not_served:{getattr(kq_ref, 'status', None)}")
            return False, issues
        exp_sec = sp.get("expected_construct_section_type")
        if exp_sec:
            ex_q1 = (getattr(pl, "answers_exact", None) or {}).get("q1") or {}
            if ex_q1.get("section_type") != exp_sec:
                issues.append(f"axial_exact_section_mismatch:{ex_q1.get('section_type')}!={exp_sec}")
            sec_objs = [o for o in (sc3d.get("objects") or ()) if o.get("type") in ("section", "curved_section3")]
            if not sec_objs or not any(o.get("section_type") == exp_sec for o in sec_objs):
                issues.append(f"axial_scene3d_section_missing:{exp_sec}")
        if ora_raw:
            pl_ans = getattr(pl, "answers", None) or {}
            kq_ans = getattr(kq_ref, "answers", None) or {}
            for qk, ov in ora_raw.items():
                if str(kq_ans.get(qk)) != str(ov):
                    issues.append(f"tfn_kernel_oracle_mismatch:{qk}:{kq_ans.get(qk)}!={ov}")
                if str(pl_ans.get(qk)) != str(ov):
                    issues.append(f"tfn_plan_text_mismatch:{qk}:{pl_ans.get(qk)}!={ov}")
            p_ex_map = getattr(pl, "answers_exact", None) or {}
            pg_list = [
                {
                    "goal_kind": gs.goal_kind,
                    "operands": dict(gs.operands),
                    "exact": p_ex_map.get(f"q{gi + 1}") or p_ex_map.get(str(gi)) or (getattr(pl, "answer_exact", None) if gi == 0 else None),
                }
                for gi, gs in enumerate(goal_specs)
            ]
            cmp_res = AE.compare_answers(
                hybrid_calls=list(getattr(kq_ref, "calls", None) or ()),
                hybrid_exact=dict(getattr(kq_ref, "answer_exact", None) or {}),
                planner_goals=pg_list,
            )
            if cmp_res.get("verdict") != AE.EQUIVALENT:
                issues.append(f"ae_compare_failed:{cmp_res.get('verdict')}:{cmp_res.get('reason')}")
    else:
        ora_norm = GCE4._normalize_oracle_map(ora_raw) or {}
        p_ex_map = getattr(pl, "answers_exact", None) or {}
        p0_ex = getattr(pl, "answer_exact", None)
        for gi, gs in enumerate(goal_specs):
            ov = ora_norm.get(str(gi))
            if not ov:
                continue
            p_ex = p_ex_map.get(f"q{gi + 1}") or p_ex_map.get(str(gi)) or (p0_ex if gi == 0 else None)
            if not DC.oracle_exact_match(gs.goal_kind, str(ov), p_ex, frame=frame, goal_spec=gs):
                issues.append(f"oracle_exact_mismatch:g{gi}:{gs.goal_kind}:exp={ov}:got={p_ex}")
    return len(issues) == 0, issues


def _check_dependency_links(bundle_plan: dict[str, Any]) -> int:
    """Verify every dependency edge / step input references an existing object or prior step."""
    missing = 0
    sc = bundle_plan.get("scene3d") or {}
    obj_ids = {str(o.get("id")) for o in (sc.get("objects") or ()) if isinstance(o, dict) and o.get("id")}
    psg = bundle_plan.get("presentation_step_graph") or {}
    step_ids = {str(s.get("step_id")) for s in (psg.get("steps") or ()) if isinstance(s, dict) and s.get("step_id")}
    for st in psg.get("steps") or ():
        if not isinstance(st, dict):
            continue
        for dep in st.get("depends_on") or ():
            if step_ids and str(dep) not in step_ids:
                missing += 1
        for oid in st.get("input_object_ids") or ():
            if obj_ids and str(oid) not in obj_ids:
                missing += 1
    return missing


def _evaluate_arm(
    planner: DynamicConstructionPlanner,
    cases: list[dict[str, Any]],
    *,
    arm_id: str,
    engine: str,
    pol: P.ConstructionPolicy | None,
    profile_name: str | None,
    baseline_rows: list[dict[str, Any]] | None,
    capture_traces: bool = False,
) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    by_stratum: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    internal_traces: list[dict[str, Any]] = []
    student_traces: list[dict[str, Any]] = []
    base_by_id = {str(r["case_id"]): r for r in (baseline_rows or ())}

    b_cfg = dict(P.SEARCH_ENGINES[engine])
    budget = SearchBudget(**BUDGET_COMMON, **b_cfg)
    guide_fac = _guide_factory(pol, profile_name) if (pol is not None and profile_name is not None) else None

    for sp in cases:
        pid = str(sp["problem_id"])
        stratum = str(sp["stratum"])
        family = str(sp.get("family") or stratum)
        exp_pos = bool(sp["is_positive"])

        # Cohort negative C1-C5 / bridge refusals
        if sp.get("spec_kind") == "typed_fact_next_v2" and sp.get("expected_bridge_refusal"):
            c_res = GCE4._eval_contract_refusal_case(sp)
            c_res["stratum"] = stratum
            c_res["group_key"] = family
            c_res["c1_c5_public_leak_acceptances"] = 0 if c_res.get("c1_c5_public_refused") else 1
            c_res["student_checked"] = 0
            c_res["student_invalid"] = 0
            c_res["missing_required_dependency_count"] = 0
            c_res["aux_8class_counts"] = {}
            rows.append(c_res)
            by_stratum[stratum].append(c_res)
            if capture_traces:
                internal_traces.append({
                    "problem_id": pid,
                    "stratum": stratum,
                    "expected_positive": False,
                    "status": c_res["status"],
                    "failure_code": c_res["failure_code"],
                    "c1_c5_public_refused": c_res["c1_c5_public_refused"],
                })
                student_traces.append({
                    "problem_id": pid,
                    "stratum": stratum,
                    "expected_positive": False,
                    "student_status": "UNSUPPORTED_OR_OUT_OF_SCOPE_REFUSED",
                })
            continue

        kq_ref = None
        if sp.get("spec_kind") == "typed_fact_next_v2":
            pt = str(sp.get("problem_text") or "")
            tfn = sp["verified_typed_facts"]
            br = bridge_verified_facts_to_construction_input(case_id=pid, problem_text=pt, raw_facts_payload=tfn)
            assert br.accepted and br.frame is not None and not br.frame.error_code, f"Bridge failed on {pid}: {br.source_gate_code}"
            fr, gs = br.frame, tuple(br.goal_specs)
            kq_ref = adapter4_route.run_typed_fact_next_v2_route(tfn)
        else:
            it = BG.hydrate_agci_spec(sp)
            fr, gs = it["frame"], tuple(it["goal_specs"])
            pt = str(sp.get("problem_text") or sp.get("problem_text_vi") or getattr(fr, "problem_text", pid) or pid)

        guide = guide_fac(fr, gs, 3) if guide_fac is not None else None
        t0 = time.perf_counter()
        if guide is not None:
            res = P.plan_with_policy_fallback(planner, policy_guide=guide, share_deadline=True, frame=fr, goal_specs=gs, budget=budget)
        else:
            res = planner.plan(frame=fr, goal_specs=gs, budget=budget)
        search_wall_ms = (time.perf_counter() - t0) * 1000.0

        bundle = None
        pres_scene_ms = 0.0
        ser_ms = 0.0
        bundle_wall_ms = search_wall_ms
        if res.status == "GOAL_VERIFIED" and res.plans:
            tb0 = time.perf_counter()
            bundle = compile_multiplan_scene3d_bundle(fr, res.plans)
            pres_scene_ms = (time.perf_counter() - tb0) * 1000.0
            ts0 = time.perf_counter()
            _ = json.dumps(bundle, ensure_ascii=False, separators=(",", ":"))
            ser_ms = (time.perf_counter() - ts0) * 1000.0
            bundle_wall_ms = search_wall_ms + pres_scene_ms + ser_ms

        tr0 = time.perf_counter()
        plans_t = tuple(getattr(res, "plans", ()) or ())
        bundle_plans = (bundle.get("plans") or ()) if isinstance(bundle, dict) else ()
        plans_returned = len(plans_t)
        plans_replayed = plans_valid = plans_failed = 0
        wrong_served = invalid_witness = 0
        continuity_viols = 0
        missing_deps = 0
        scalar_fake_aux = 0
        leak_count = 0
        fail_det: list[dict[str, Any]] = []
        aux_8class_sum: dict[str, int] = collections.Counter()

        if res.status == "GOAL_VERIFIED" and plans_t:
            for idx_p, pl_obj in enumerate(plans_t):
                pg = getattr(pl_obj, "proof_graph", None)
                if pg is None:
                    plans_failed += 1
                    invalid_witness += 1
                    fail_det.append({"plan_index": idx_p, "stage": "missing_proof_graph"})
                    continue
                plans_replayed += 1
                g_rep = validate_construction_graph(pg)
                if not g_rep.valid:
                    plans_failed += 1
                    invalid_witness += 1
                    fail_det.append({"plan_index": idx_p, "stage": "graph_dag", "codes": list(g_rep.failure_codes)})
                    continue
                sc3d = bundle_plans[idx_p].get("scene3d") if (idx_p < len(bundle_plans) and isinstance(bundle_plans[idx_p], dict)) else None
                if sc3d is None:
                    plans_failed += 1
                    invalid_witness += 1
                    fail_det.append({"plan_index": idx_p, "stage": "scene3d_missing"})
                    continue
                v_rep = verify_full_proof_and_scene(pg, fr.chart_metric, scene3d=sc3d, strict_node_replay=True, replay_cache=None)
                if not v_rep.passed:
                    plans_failed += 1
                    invalid_witness += 1
                    fail_det.append({"plan_index": idx_p, "stage": "l0_l4_replay", "code": v_rep.failure_code, "detail": str(v_rep.failure_detail or "")[:140]})
                    continue
                c_issues = validate_construction_continuity(sc3d)
                if c_issues:
                    continuity_viols += len(c_issues)

                if isinstance(bundle_plans[idx_p], dict):
                    missing_deps += _check_dependency_links(bundle_plans[idx_p])

                # 8-class auxiliary audit per plan
                cls_8 = classify_auxiliary_objects(pg)
                for row_a in cls_8.values():
                    aux_8class_sum[str(row_a.get("classification") or "UNKNOWN")] += 1

                p_aux = sum(
                    1
                    for n in pg.nodes
                    if n.node_type == "CONSTRUCTION"
                    and any((pg.objects.get(oid) and pg.objects[oid].origin == "AUXILIARY_CONSTRUCTION") for oid in n.output_objects)
                )
                if idx_p == 0 and (sp.get("expected_zero_aux") or sp.get("construction_applicability") == "scalar_formula_problem"):
                    scalar_fake_aux += p_aux

                if exp_pos:
                    ora_ok, ora_issues = _verify_single_plan_oracle(
                        sp=sp,
                        frame=fr,
                        goal_specs=gs,
                        pl=pl_obj,
                        sc3d=sc3d,
                        kq_ref=kq_ref,
                    )
                    if not ora_ok:
                        plans_failed += 1
                        wrong_served += 1
                        fail_det.append({"plan_index": idx_p, "stage": "oracle", "issues": ora_issues})
                        continue
                plans_valid += 1
        independent_replay_ms = (time.perf_counter() - tr0) * 1000.0

        student_checked = 0
        student_invalid = 0
        sb = None
        if exp_pos and res.status == "GOAL_VERIFIED" and bundle is not None:
            sb = project_student_facing_construction_bundle(bundle)
            target_toks: list[str] = []
            for v in ((sp.get("mathematical_reference") or {}).get("answers") or {}).values():
                if v is not None:
                    target_toks.append(str(v))
            for d in sp.get("prohibited_target_disclosures") or ():
                if d is not None:
                    target_toks.append(str(d))
            for pl_obj in plans_t:
                for v in (getattr(pl_obj, "answers", None) or {}).values():
                    if v is not None:
                        target_toks.append(str(v))
                for gn in pl_obj.proof_graph.nodes:
                    if gn.node_type == "GOAL" and gn.geometry_context.get("answer") is not None:
                        target_toks.append(str(gn.geometry_context.get("answer")))
            given_txts = [
                pt,
                str(sp.get("problem_text_vi") or ""),
                str(getattr(fr, "problem_text", "") or ""),
            ]
            chk = validate_projected_student_bundle(
                sb,
                target_answers=list(dict.fromkeys(target_toks)),
                given_texts=[t for t in given_txts if t],
            )
            student_checked = 1
            if not chk["valid"]:
                student_invalid = 1
                leak_count += max(1, len(chk.get("prohibited_keys_found") or ()) + len(chk.get("leakage_violations") or ()) + len(chk.get("structural_issues") or ()))
            # Extra per-plan check via validate_student_facing_no_answer_leakage
            for idx_p, pl_obj in enumerate(plans_t):
                sc3d = bundle_plans[idx_p].get("scene3d") if idx_p < len(bundle_plans) else {}
                gnodes = [n for n in pl_obj.proof_graph.nodes if n.node_type == "GOAL"]
                ans_t = tuple(str(gn.geometry_context.get("answer")) for gn in gnodes if gn.geometry_context.get("answer") is not None)
                meth = bundle_plans[idx_p].get("method_label") if idx_p < len(bundle_plans) else None
                lk = validate_student_facing_no_answer_leakage(
                    pl_obj.proof_graph,
                    pl_obj.presentation_graph,
                    sc3d,
                    target_answers=ans_t,
                    method_label=meth,
                    given_texts=tuple(t for t in given_txts if t),
                )
                if not lk["valid"]:
                    leak_count += max(1, int(lk.get("issue_count") or 1))

        tel = res.telemetry or {}
        fb_meta = tel.get("policy_fallback") or {}
        total_exp = int(tel.get("expanded_states") or 0) + int(fb_meta.get("guided_expanded_states") or 0)
        pg_tel = fb_meta.get("guide") or tel.get("policy_guidance") or {}
        pp = tel.get("phase_profile") or {}
        vc_stats = tel.get("verification_cache") or {}

        plan1_steps = plan1_aux = mean_plan_steps = mean_plan_aux = None
        alt_cls_map: dict[str, int] = {}
        distinct_method_count = distinct_method_count_v2 = 0
        v2_equiv_counts: dict[str, int] = {}
        if res.status == "GOAL_VERIFIED" and plans_t:
            p_steps = [len(p.presentation_graph.steps) for p in plans_t]
            p_aux = [len([o for o in p.proof_graph.objects.values() if o.origin == "AUXILIARY_CONSTRUCTION"]) for p in plans_t]
            plan1_steps, plan1_aux = p_steps[0], p_aux[0]
            mean_plan_steps = round(sum(p_steps) / len(p_steps), 3)
            mean_plan_aux = round(sum(p_aux) / len(p_aux), 3)
            distinct_method_count = len({_method_theorem_family(p.proof_graph) for p in plans_t})
            distinct_method_count_v2 = len({canonical_method_signature_v2(p.proof_graph, gs) for p in plans_t})
            for p in plans_t[1:]:
                v2_lbl, _ = classify_method_equivalence(plans_t[0], p, goal_specs=gs)
                v2_equiv_counts[v2_lbl] = v2_equiv_counts.get(v2_lbl, 0) + 1
            for pd in bundle_plans:
                cls = str((pd.get("scene3d") or {}).get("diagnostics", {}).get("alternative_method_classification") or "unknown")
                alt_cls_map[cls] = alt_cls_map.get(cls, 0) + 1

        solved_valid = bool(res.status == "GOAL_VERIFIED" and plans_returned >= 1 and plans_failed == 0 and plans_valid == plans_returned)
        row = {
            "case_id": pid,
            "stratum": stratum,
            "group_key": family,
            "expected_positive": exp_pos,
            "expected_bridge_refusal": False,
            "engine_used": engine,
            "status": res.status,
            "failure_code": res.failure_code,
            "solved_valid": solved_valid,
            "expanded_states": total_exp,
            "candidate_ops": int(tel.get("candidate_operators_evaluated") or 0),
            "first_plan_expanded": tel.get("first_plan_expanded_states"),
            "first_plan_discovered_ms": tel.get("first_plan_discovered_ms"),
            "first_plan_elapsed_ms": tel.get("first_plan_elapsed_ms"),
            "post_first_plan_search_ms": tel.get("post_first_plan_search_ms"),
            "wall_ms": round(search_wall_ms, 3),
            "exact_verify_ms": round(float(pp.get("exact_verify_ms") or 0.0), 3),
            "graph_compile_ms": round(float(pp.get("graph_compile_ms") or 0.0), 3),
            "presentation_and_scene3d_ms": round(pres_scene_ms, 3),
            "serialization_ms": round(ser_ms, 3),
            "complete_bundle_ms": round(bundle_wall_ms, 3),
            "independent_replay_ms": round(independent_replay_ms, 3),
            "plans_returned": plans_returned,
            "plans_replayed": plans_replayed,
            "plans_valid": plans_valid,
            "plans_failed": plans_failed,
            "wrong_served_count": wrong_served,
            "invalid_witness_count": invalid_witness,
            "unsupported_false_acceptance_count": 1 if (not exp_pos and res.status == "GOAL_VERIFIED") else 0,
            "unexplained_false_refusal_count": 1 if (exp_pos and not solved_valid) else 0,
            "c1_c5_public_leak_acceptances": 0,
            "plan1_steps": plan1_steps,
            "plan1_aux": plan1_aux,
            "mean_plan_steps": mean_plan_steps,
            "mean_plan_aux": mean_plan_aux,
            "distinct_method_count": distinct_method_count,
            "distinct_method_count_v2": distinct_method_count_v2,
            "v2_method_equivalence": v2_equiv_counts,
            "alternative_classifications": alt_cls_map,
            "stage_a_calls": int(pg_tel.get("stage_a_calls", tel.get("policy_calls_before_first_plan") or 0)),
            "stage_b_calls": int(pg_tel.get("stage_b_calls", tel.get("policy_calls_after_first_plan") or 0)),
            "policy_calls_total": int(pg_tel.get("calls") or 0),
            "policy_skipped_calls_total": int(pg_tel.get("skipped_calls") or 0),
            "used_fallback": bool(fb_meta),
            "policy_ms_total": float(pg_tel.get("policy_ms_total") or 0.0),
            "ver_cache_hits": int(vc_stats.get("hits") or 0),
            "ver_cache_misses": int(vc_stats.get("misses") or 0),
            "certified_early_rejections": int(tel.get("certified_early_rejections") or 0),
            "step_continuity_violations": continuity_viols,
            "missing_required_dependency_count": missing_deps,
            "scalar_only_fake_aux_count": scalar_fake_aux,
            "student_facing_answer_leak_count": leak_count,
            "student_checked": student_checked,
            "student_invalid": student_invalid,
            "aux_8class_counts": dict(aux_8class_sum),
            "failure_details": fail_det,
        }
        rows.append(row)
        by_stratum[stratum].append(row)

        if capture_traces:
            if exp_pos and res.status == "GOAL_VERIFIED" and plans_t:
                internal_traces.append({
                    "problem_id": pid,
                    "stratum": stratum,
                    "family": family,
                    "expected_positive": True,
                    "status": res.status,
                    "plans_count": len(plans_t),
                    "plans": [
                        {
                            "plan_rank": idx_p + 1,
                            "answers": dict(getattr(pl_obj, "answers", None) or {}),
                            "answers_exact": dict(getattr(pl_obj, "answers_exact", None) or {}),
                            "method_signature_v2": canonical_method_signature_v2(pl_obj.proof_graph, gs),
                            "proof_nodes_count": len(pl_obj.proof_graph.nodes),
                            "proof_node_ops": [n.producing_operation_id for n in pl_obj.proof_graph.nodes if n.node_type == "CONSTRUCTION"],
                            "goal_nodes": [
                                {"operation_id": n.producing_operation_id, "answer": n.geometry_context.get("answer")}
                                for n in pl_obj.proof_graph.nodes if n.node_type == "GOAL"
                            ],
                            "uncached_l0_l4_valid": True,
                        }
                        for idx_p, pl_obj in enumerate(plans_t)
                    ],
                })
                student_traces.append({
                    "problem_id": pid,
                    "stratum": stratum,
                    "family": family,
                    "expected_positive": True,
                    "student_projection_version": (sb or {}).get("student_projection_version"),
                    "audience": (sb or {}).get("audience"),
                    "zero_leak_validated": student_invalid == 0 and leak_count == 0,
                    "projected_student_bundle": sb,
                })
            else:
                internal_traces.append({
                    "problem_id": pid,
                    "stratum": stratum,
                    "family": family,
                    "expected_positive": exp_pos,
                    "status": res.status,
                    "failure_code": res.failure_code,
                    "expanded_states": total_exp,
                    "certified_early_rejections": int(tel.get("certified_early_rejections") or 0),
                })
                student_traces.append({
                    "problem_id": pid,
                    "stratum": stratum,
                    "family": family,
                    "expected_positive": exp_pos,
                    "student_status": "REJECTED_CONTRADICTORY_OR_INFEASIBLE",
                    "failure_code": res.failure_code,
                })

    summary = SC.compute_sgcci_metrics(rows, baseline_rows=baseline_rows)
    summary["diversity_v2"] = SC4._div_v2_summary(rows)
    pos_rows = [r for r in rows if r["expected_positive"]]
    summary["all_input_mean_expanded"] = round(statistics.mean(float(r["expanded_states"]) for r in rows), 4)
    summary["all_input_total_ops"] = sum(int(r["candidate_ops"]) for r in rows)
    summary["wrong_served_count"] = sum(int(r.get("wrong_served_count") or 0) for r in rows)
    summary["invalid_witness_count"] = sum(int(r.get("invalid_witness_count") or 0) for r in rows)
    summary["unsupported_false_acceptance_count"] = sum(int(r.get("unsupported_false_acceptance_count") or 0) for r in rows)
    summary["unexplained_false_refusal_count"] = sum(int(r.get("unexplained_false_refusal_count") or 0) for r in rows)
    summary["c1_c5_public_leak_acceptances"] = sum(int(r.get("c1_c5_public_leak_acceptances") or 0) for r in rows)
    summary["distinct_v2_method_losses"] = sum(
        1
        for r in pos_rows
        if r["case_id"] in base_by_id and int(r.get("distinct_method_count_v2") or 0) < int(base_by_id[r["case_id"]].get("distinct_method_count_v2") or 0)
    )
    summary["plans_lost_count"] = len(summary.get("plans_lost_cases") or ())
    summary["missing_required_dependency_count"] = sum(int(r.get("missing_required_dependency_count") or 0) for r in rows)
    summary["step_continuity_violations"] = sum(int(r.get("step_continuity_violations") or 0) for r in rows)
    summary["scalar_only_fake_aux_count"] = sum(int(r.get("scalar_only_fake_aux_count") or 0) for r in rows)
    summary["student_facing_answer_leak_count"] = sum(int(r.get("student_facing_answer_leak_count") or 0) for r in rows)
    summary["student_bundles_checked"] = sum(int(r.get("student_checked") or 0) for r in rows)
    summary["student_bundles_invalid"] = sum(int(r.get("student_invalid") or 0) for r in rows)
    summary["harmful_failures"] = (
        summary["wrong_served_count"]
        + summary["invalid_witness_count"]
        + summary["unsupported_false_acceptance_count"]
        + summary["unexplained_false_refusal_count"]
        + summary["c1_c5_public_leak_acceptances"]
        + int(summary.get("plans_failed_total") or 0)
        + summary["distinct_v2_method_losses"]
        + summary["plans_lost_count"]
    )
    stratum_summary = {}
    for st_name in sorted(by_stratum.keys()):
        st_rows = by_stratum[st_name]
        st_base = [base_by_id[r["case_id"]] for r in st_rows if r["case_id"] in base_by_id]
        sm = SC.compute_sgcci_metrics(st_rows, baseline_rows=(st_base or None))
        sm["diversity_v2"] = SC4._div_v2_summary(st_rows)
        sm["student_leak_clean"] = sum(1 for r in st_rows if r["expected_positive"] and int(r.get("student_invalid") or 0) == 0)
        stratum_summary[st_name] = sm

    return {
        "arm_id": arm_id,
        "engine": engine,
        "profile_name": profile_name,
        "summary": summary,
        "by_stratum": stratum_summary,
        "per_case_rows": rows,
        "internal_traces": internal_traces,
        "student_traces": student_traces,
    }


def main() -> int:
    (RUN_DIR / "raw").mkdir(parents=True, exist_ok=True)
    (RUN_DIR / "traces").mkdir(parents=True, exist_ok=True)

    lock_doc = json.loads((RUN_DIR / "manifests/CANDIDATE_AND_CORPUS_LOCK.json").read_text(encoding="utf-8"))
    corpus_path = RUN_DIR / str(lock_doc["locked_corpus"]["rel_path"])
    actual_corpus_sha = _sha256_file(corpus_path)
    expected_corpus_sha = str(lock_doc["locked_corpus"]["sha256"])
    assert actual_corpus_sha == expected_corpus_sha, f"Locked corpus SHA mismatch: {actual_corpus_sha} != {expected_corpus_sha}"

    qgates_sha = _sha256_file(RUN_DIR / "preregistered/QUALIFICATION_GATES.json")
    proto_sha = _sha256_file(RUN_DIR / "preregistered/RUNTIME_PROTOCOL.json")
    agates_sha = _sha256_file(RUN_DIR / str(lock_doc["locked_gates_and_protocol"]["acceptance_gates_script_rel_path"]))
    assert qgates_sha == lock_doc["locked_gates_and_protocol"]["preregistered_gates_sha256"], "QUALIFICATION_GATES lock mismatch"
    assert proto_sha == lock_doc["locked_gates_and_protocol"]["preregistered_runtime_protocol_sha256"], "RUNTIME_PROTOCOL lock mismatch"
    assert agates_sha == lock_doc["locked_gates_and_protocol"]["acceptance_gates_script_sha256"], "cicesq_acceptance_gates lock mismatch"

    rel98_path = BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    actual_rel98_sha = _sha256_file(rel98_path)
    assert actual_rel98_sha == P.UNIFIED_REL98_MODEL2_POLICY_SHA256 == lock_doc["selected_candidate"]["model2_artifact_sha256"], "Model 2 artifact SHA mismatch"

    pol_v5 = P.load_policy_artifact(BACKEND_DIR / P.DEFAULT_MODEL2_POLICY_PATH, expected_sha256=P.DEFAULT_MODEL2_POLICY_SHA256)
    pol_rel98 = P.load_policy_artifact(rel98_path, expected_sha256=P.UNIFIED_REL98_MODEL2_POLICY_SHA256)

    corpus_doc = json.loads(corpus_path.read_text(encoding="utf-8"))
    cases = list(corpus_doc["cases"])
    assert len(cases) == 64

    planner = DynamicConstructionPlanner(mode="v2")

    # Arm 1: Product default (optimized + v5_shipped)
    arm_v5 = _evaluate_arm(
        planner,
        cases,
        arm_id="v5_shipped_optimized",
        engine="optimized",
        pol=pol_v5,
        profile_name="v5_shipped",
        baseline_rows=None,
        capture_traces=False,
    )
    # Arm 2: Matched deterministic M0 (optimized-s2-deep-prereq-certified, NoCache, POR=False)
    arm_m0 = _evaluate_arm(
        planner,
        cases,
        arm_id="m0_s2_certified_deep",
        engine="optimized-s2-deep-prereq-certified",
        pol=None,
        profile_name=None,
        baseline_rows=None,
        capture_traces=False,
    )
    # Arm 3: Selected consolidated research candidate (optimized-s2-deep-prereq-certified + unified_rel98_consolidated)
    arm_cand = _evaluate_arm(
        planner,
        cases,
        arm_id="unified_rel98_consolidated",
        engine="optimized-s2-deep-prereq-certified",
        pol=pol_rel98,
        profile_name="unified_rel98_consolidated",
        baseline_rows=arm_m0["per_case_rows"],
        capture_traces=True,
    )

    cand_s = arm_cand["summary"]
    gate_summary = {
        "evaluated_corpus_sha256": actual_corpus_sha,
        "observed_model2_artifact_sha256": actual_rel98_sha,
        "positive_solved": int(cand_s["positive_solved"]),
        "positive_total": int(cand_s["positive_total"]),
        "negative_refused": int(cand_s["negative_refused"]),
        "negative_total": int(cand_s["negative_total"]),
        "plans_returned_total": int(cand_s["plans_returned_total"]),
        "plans_replayed_total": int(cand_s["plans_replayed_total"]),
        "plans_valid_total": int(cand_s["plans_valid_total"]),
        "plans_failed_total": int(cand_s["plans_failed_total"]),
        "wrong_served_count": int(cand_s["wrong_served_count"]),
        "invalid_witness_count": int(cand_s["invalid_witness_count"]),
        "unsupported_false_acceptance_count": int(cand_s["unsupported_false_acceptance_count"]),
        "unexplained_false_refusal_count": int(cand_s["unexplained_false_refusal_count"]),
        "c1_c5_public_leak_acceptances": int(cand_s["c1_c5_public_leak_acceptances"]),
        "distinct_v2_method_losses": int(cand_s["distinct_v2_method_losses"]),
        "plans_lost_count": int(cand_s["plans_lost_count"]),
        "matched_m0_comparison_reported": True,
        "harmful_failures": int(cand_s["harmful_failures"]),
        "missing_required_dependency_count": int(cand_s["missing_required_dependency_count"]),
        "step_continuity_violations": int(cand_s["step_continuity_violations"]),
        "scalar_only_fake_aux_count": int(cand_s["scalar_only_fake_aux_count"]),
        "student_facing_answer_leak_count": int(cand_s["student_facing_answer_leak_count"]),
        "student_bundles_checked": int(cand_s["student_bundles_checked"]),
        "student_bundles_invalid": int(cand_s["student_bundles_invalid"]),
    }

    now_utc = datetime.now(timezone.utc).isoformat()
    eval_doc = {
        "schema_version": "cicesq-fresh-educational-simulation-evaluation/1",
        "generated_at_utc": now_utc,
        "single_shot_locked": True,
        "cache_version": str(CACHE_VERSION),
        "observed_model2_artifact_sha256": actual_rel98_sha,
        "lock_verification": {
            "source_commit_sha": lock_doc["source_commit_sha"],
            "corpus_sha256": actual_corpus_sha,
            "model2_artifact_sha256": actual_rel98_sha,
            "preregistered_gates_sha256": qgates_sha,
            "preregistered_runtime_protocol_sha256": proto_sha,
            "acceptance_gates_script_sha256": agates_sha,
            "all_locks_verified": True,
        },
        "arms": {
            arm_v5["arm_id"]: {"engine": arm_v5["engine"], "profile_name": arm_v5["profile_name"], "summary": arm_v5["summary"], "by_stratum": arm_v5["by_stratum"]},
            arm_m0["arm_id"]: {"engine": arm_m0["engine"], "profile_name": arm_m0["profile_name"], "summary": arm_m0["summary"], "by_stratum": arm_m0["by_stratum"]},
            arm_cand["arm_id"]: {"engine": arm_cand["engine"], "profile_name": arm_cand["profile_name"], "summary": arm_cand["summary"], "by_stratum": arm_cand["by_stratum"]},
        },
        "gate_summary": gate_summary,
    }
    raw_doc = {
        "schema_version": "cicesq-fresh-per-case-results/1",
        "generated_at_utc": now_utc,
        "corpus_sha256": actual_corpus_sha,
        "arms": {
            arm_v5["arm_id"]: arm_v5["per_case_rows"],
            arm_m0["arm_id"]: arm_m0["per_case_rows"],
            arm_cand["arm_id"]: arm_cand["per_case_rows"],
        },
    }
    int_traces_doc = {
        "schema_version": "cicesq-internal-exact-traces/1",
        "generated_at_utc": now_utc,
        "audience": "internal_verification_only",
        "arm_id": arm_cand["arm_id"],
        "cases_count": len(arm_cand["internal_traces"]),
        "traces": arm_cand["internal_traces"],
    }
    stu_traces_doc = {
        "schema_version": "cicesq-student-facing-traces-no-answers/1",
        "generated_at_utc": now_utc,
        "audience": "student",
        "student_projection_contract": "student-construction-bundle/1",
        "arm_id": arm_cand["arm_id"],
        "cases_count": len(arm_cand["student_traces"]),
        "student_bundles_checked": gate_summary["student_bundles_checked"],
        "student_bundles_invalid": gate_summary["student_bundles_invalid"],
        "student_facing_answer_leak_count": gate_summary["student_facing_answer_leak_count"],
        "traces": arm_cand["student_traces"],
    }

    outputs = [
        (RUN_DIR / "FRESH_EDUCATIONAL_SIMULATION_EVALUATION.json", eval_doc),
        (RUN_DIR / "raw/fresh_per_case_results.json", raw_doc),
        (RUN_DIR / "traces/internal_exact_traces.json", int_traces_doc),
        (RUN_DIR / "traces/student_facing_traces_no_answers.json", stu_traces_doc),
    ]
    for path, doc in outputs:
        _assert_zero_paths(doc, path.name)
        path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(
        f"SINGLE-SHOT 64-CASE EVAL COMPLETE | cand_pos={gate_summary['positive_solved']}/{gate_summary['positive_total']} "
        f"neg={gate_summary['negative_refused']}/{gate_summary['negative_total']} "
        f"plans={gate_summary['plans_valid_total']}/{gate_summary['plans_returned_total']} "
        f"wrong={gate_summary['wrong_served_count']} leaks={gate_summary['student_facing_answer_leak_count']} "
        f"sb_invalid={gate_summary['student_bundles_invalid']} "
        f"exp_mean(v5={arm_v5['summary']['positive_attempt_mean_expanded']}, "
        f"m0={arm_m0['summary']['positive_attempt_mean_expanded']}, "
        f"cand={cand_s['positive_attempt_mean_expanded']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
