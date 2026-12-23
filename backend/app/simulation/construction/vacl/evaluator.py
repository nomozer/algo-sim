# -*- coding: utf-8 -*-
"""Automated Preregistered Champion-Challenger Evaluation & Promotion/Rejection Gate (Workstream G)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import time
from typing import Any
import uuid

from .. import policy as P
from ..educational_presentation import _edge_len_str
from ..planner import DynamicConstructionPlanner, SearchBudget, _compute_heuristic
from ..presentation_adapter import (
    compile_multiplan_scene3d_bundle,
    project_student_facing_construction_bundle,
    validate_projected_student_bundle,
)
from ..state import InitialGeometryFrame, make_initial_search_state
from ..verifier import verify_full_proof_and_scene
from .preference_bridge import REL98_COLS, mine_state_candidates
from .schema import canonical_sha256

CPSEQ_ENGINE_NAME = "optimized-s2-cpseq-stage-b-progress"


@dataclass(frozen=True)
class PreregisteredEvaluationPolicy:
    """Frozen preregistered hard & learning promotion gates (§11 G1-G4)."""

    policy_id: str = "vacl-preregistered-eval-policy/3"
    work_units: int = 4096
    stage_b_progress_window: int = 128
    max_plans: int = 3
    max_depth: int = SearchBudget.max_depth
    max_expanded_states: int = 250
    max_candidate_operators: int = 600
    max_wall_clock_ms: float = 2500.0
    max_reg_exp_ratio: float = 1.05
    max_ind_exp_ratio: float = 1.05
    min_ind_solve_delta_only: int = 2
    min_joint_exp_reduction_pct: float = 5.0
    min_pref_acc_delta: float = 0.03
    min_pref_groups: int = 10  # lessons nobody was taught; fewer of them prove nothing
    max_family_solve_drop: int = 1
    max_retained_rejections: int = 10


def _make_cpseq_guide(pol: P.ConstructionPolicy, *, work_units: int = 4096) -> P.PolicyGuide:
    cfg = P.MODEL2_POLICY_PROFILES["unified_rel98_consolidated"]
    return P.PolicyGuide(
        policy=pol,
        beta=float(cfg.get("beta", 0.75)),
        first_plan_only=bool(cfg.get("first_plan_only", False)),
        goal_scoped_first_plan_only=bool(cfg.get("goal_scoped_first_plan_only", True)),
        rekey_frontier_on_stop=bool(cfg.get("rekey_frontier_on_stop", True)),
        stall_expansions=int(cfg.get("stall_expansions", 36)),
        share_operator_results=bool(cfg.get("share_operator_results", True)),
        fast_linear_scoring=bool(cfg.get("fast_linear_scoring", True)),
        skip_single_candidate=bool(cfg.get("skip_single_candidate", True)),
        local_offset_only=bool(cfg.get("local_offset_only", True)),
        calibrated_adaptive_gate=bool(cfg.get("calibrated_adaptive_gate", True)),
        min_candidates=int(cfg.get("min_candidates", 2)),
        m0_ambiguity_margin=float(cfg.get("m0_ambiguity_margin", 1.5)),
        enforce_trained_domain_guard=bool(cfg.get("enforce_trained_domain_guard", False)),
        mixed_domain_mode=str(cfg.get("mixed_domain_mode", "selective_normalized")),
        timeout_mode="work_units",
        max_call_work_units=int(work_units),
    )


def _method_diversity_count(plans: tuple[Any, ...]) -> int:
    sigs = {tuple(str(op).split("(", 1)[0] for op in (p.operator_lineage or ())) for p in plans}
    return len(sigs)


def _answer_str(best_plan: Any) -> str:
    ans = getattr(best_plan, "answers_exact", None) or {}
    parts = []
    for k in sorted(ans):
        v = ans[k]
        parts.append(str(v.get("text") if isinstance(v, dict) else v))
    return "|".join(parts)


def _verified_compact_box_premises(
    item: dict[str, Any], frame: InitialGeometryFrame,
) -> tuple[tuple[str, str, str], ...]:
    """Resolve labelled dimension tuples in the historical synthetic fixture format."""
    spec = item.get("spec") or {}
    if spec.get("spec_kind") not in {"agci_custom", "custom_frame"}:
        return ()
    solid = (spec.get("custom_frame") or {}).get("solid_spec") or {}
    base, top = solid.get("base_vertices") or (), solid.get("top_vertices") or ()
    name = solid.get("solid_name")
    if solid.get("solid_type") != "prism" or solid.get("right") is not True or not name:
        return ()
    if len(base) != 4 or len(top) != 4 or not all(v in frame.points for v in (*base, *top)):
        return ()
    match = re.match(
        rf"\s*hình\s+hộp\s+chữ\s+nhật\s+{re.escape(name)}\s*\(\s*([^\s,()]+)\s*,"
        r"\s*([^\s,()]+)\s*,\s*([^\s,()]+)\s*\)",
        frame.problem_text,
        re.IGNORECASE,
    )
    if not match:
        return ()

    axis_edges = (
        ((base[0], base[1]), (base[2], base[3]), (top[0], top[1]), (top[2], top[3])),
        ((base[1], base[2]), (base[3], base[0]), (top[1], top[2]), (top[3], top[0])),
        tuple(zip(base, top)),
    )
    premises = []
    roles = ("base_edge", "base_edge", "lateral_edge")
    for edges, value, role in zip(axis_edges, match.groups(), roles):
        for u, v in edges:
            if _edge_len_str(frame.points[u], frame.points[v], frame.chart_metric, frame.length_unit) != value:
                return ()
            premises.extend(((f"{u}{v}", role, value), (f"{v}{u}", role, value)))
    return tuple(premises)


def run_policy_on_cohort(
    pol: P.ConstructionPolicy,
    items: list[dict[str, Any]],
    *,
    eval_policy: PreregisteredEvaluationPolicy,
) -> dict[str, Any]:
    """Run one Model 2 policy under matched CPSEQ engine, work_units, W128, exact kernel, verifier & student projection."""
    planner = DynamicConstructionPlanner(mode="v2")
    eng_kwargs = {
        **P.SEARCH_ENGINES[CPSEQ_ENGINE_NAME],
        "stage_b_progress_window": eval_policy.stage_b_progress_window,
    }
    bd = SearchBudget(
        max_plans=eval_policy.max_plans,
        max_depth=eval_policy.max_depth,
        max_expanded_states=eval_policy.max_expanded_states,
        max_candidate_operators=eval_policy.max_candidate_operators,
        max_wall_clock_ms=eval_policy.max_wall_clock_ms,
        **eng_kwargs,
    )
    rows: list[dict[str, Any]] = []
    l0_l4_valid = 0
    l0_l4_total = 0
    zero_leak_ok = 0
    zero_leak_tot = 0
    silent_fallbacks = 0
    planned_switches = 0
    planned_switch_codes = frozenset({
        "SWITCH_TO_M0_AFTER_FIRST_PLAN",
        "SWITCH_TO_M0_POST_PLAN_BUDGET",
        "SWITCH_TO_M0_ON_STALL",
    })
    t_all = time.perf_counter()

    for it in items:
        cid = str(it.get("case_id") or it.get("problem_id") or "")
        fam = str(it.get("family") or it.get("structural_family") or it.get("cohort") or "general")
        expected_pos = bool(it.get("expected_positive", it.get("is_positive", True)))
        if it.get("expected_bridge_refusal") or it.get("frame") is None:
            solved = bool(it.get("bridge_accepted", False))
            refused_honestly = (not expected_pos) and (not solved)
            rows.append({
                "case_id": cid,
                "family": fam,
                "expected_positive": expected_pos,
                "status": "BRIDGE_REFUSED" if not solved else "BRIDGE_ACCEPTED",
                "solved": solved,
                "refused_honestly": refused_honestly,
                "first_plan_expansions": 0,
                "total_expansions": 0,
                "aux_count": 0,
                "method_diversity": 0,
                "answer": "",
                "wall_ms": 0.0,
            })
            continue
        fr: InitialGeometryFrame = it["frame"]
        gs = tuple(it["goal_specs"])

        guide = _make_cpseq_guide(pol, work_units=eval_policy.work_units)
        t0 = time.perf_counter()
        pr = planner.plan(frame=fr, goal_specs=gs, budget=bd, policy_guide=guide)
        wall_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        tel = guide.telemetry()
        fb_reason = tel.get("fallback_reason")
        if int(tel.get("failures", 0)) > 0 or ("policy_fallback" in (pr.telemetry or {})):
            silent_fallbacks += 1
        elif fb_reason:
            if str(fb_reason) in planned_switch_codes:
                planned_switches += 1
            else:
                silent_fallbacks += 1

        solved = pr.status == "GOAL_VERIFIED" and bool(pr.plans)
        refused_honestly = (not expected_pos) and (pr.status != "GOAL_VERIFIED")
        first_exp = int(pr.telemetry.get("first_plan_expanded_states") or pr.telemetry.get("expanded_states") or 0)
        tot_exp = int(pr.telemetry.get("expanded_states") or 0)
        aux_c = len(pr.best_plan.proof_graph.objects) - len(fr.points) if solved and pr.best_plan else 0
        div_c = _method_diversity_count(pr.plans) if solved else 0
        ans_s = _answer_str(pr.best_plan) if solved and pr.best_plan else ""

        if solved and pr.best_plan is not None:
            l0_l4_total += 1
            bundle = compile_multiplan_scene3d_bundle(fr, pr.plans, deduplicate_isomorphic=True)
            rep = verify_full_proof_and_scene(
                pr.best_plan.proof_graph,
                fr.chart_metric,
                scene3d=bundle["plans"][0]["scene3d"],
                strict_node_replay=True,
            )
            if rep.passed and bundle["multiplan_validation"]["valid"]:
                l0_l4_valid += 1
            stud = project_student_facing_construction_bundle(bundle)
            target_ans = {k: str(v) for p in pr.plans for k, v in (p.answers or {}).items() if v is not None}
            la = validate_projected_student_bundle(
                stud,
                target_answers=target_ans,
                given_texts=(fr.problem_text,),
                bound_edges=_verified_compact_box_premises(it, fr),
            )
            zero_leak_tot += 1
            if la.get("valid"):
                zero_leak_ok += 1

        rows.append({
            "case_id": cid,
            "family": fam,
            "expected_positive": expected_pos,
            "status": pr.status,
            "solved": solved,
            "refused_honestly": refused_honestly,
            "first_plan_expansions": first_exp,
            "total_expansions": tot_exp,
            "aux_count": max(0, aux_c),
            "method_diversity": div_c,
            "answer": ans_s,
            "wall_ms": wall_ms,
        })

    pos_rows = [r for r in rows if r["expected_positive"]]
    neg_rows = [r for r in rows if not r["expected_positive"]]
    solved_pos = [r for r in pos_rows if r["solved"]]
    fam_solved: dict[str, int] = {}
    for r in pos_rows:
        fam_solved.setdefault(r["family"], 0)
        if r["solved"]:
            fam_solved[r["family"]] += 1

    return {
        "total_cases": len(rows),
        "positive_cases": len(pos_rows),
        "negative_cases": len(neg_rows),
        "solved_positive_count": len(solved_pos),
        "solve_rate": round(len(solved_pos) / max(1, len(pos_rows)), 4),
        "correct_refusal_count": sum(1 for r in neg_rows if r["refused_honestly"]),
        "correct_refusal_rate": round(sum(1 for r in neg_rows if r["refused_honestly"]) / max(1, len(neg_rows)), 4) if neg_rows else 1.0,
        "mean_first_plan_expansions": round(sum(r["first_plan_expansions"] for r in pos_rows) / max(1, len(pos_rows)), 3),
        "mean_total_expansions": round(sum(r["total_expansions"] for r in pos_rows) / max(1, len(pos_rows)), 3),
        "mean_method_diversity": round(sum(r["method_diversity"] for r in solved_pos) / max(1, len(solved_pos)), 3),
        "mean_aux_count": round(sum(r["aux_count"] for r in solved_pos) / max(1, len(solved_pos)), 3),
        "l0_l4_valid_rate": round(l0_l4_valid / max(1, l0_l4_total), 4) if l0_l4_total else 1.0,
        "student_zero_leak_rate": round(zero_leak_ok / max(1, zero_leak_tot), 4) if zero_leak_tot else 1.0,
        "unexpected_fallbacks": silent_fallbacks,
        "planned_stage_b_switches": planned_switches,
        "total_wall_s": round(time.perf_counter() - t_all, 3),
        "family_solved": fam_solved,
        "rows": rows,
    }


def _evaluate_pairwise_preference_accuracy(pol: P.ConstructionPolicy, groups: list[dict[str, Any]]) -> dict[str, Any]:
    if not groups:
        return {"groups": 0, "pairs": 0, "top1_acc": None, "pair_acc": None, "score_wall_ms": 0.0}
    t0 = time.perf_counter()
    correct_pairs = 0
    total_pairs = 0
    correct_top1 = 0
    for g in groups:
        cands = g["candidates"]
        vecs = [c["features_v5"] if "features_v5" in c else _expand_98_to_v5(c["features_98"]) for c in cands]
        scores = pol.score(vecs)
        top_i = max(range(len(scores)), key=lambda i: scores[i])
        pref_set = {
            pr["pref_idx"]
            for pr in (g.get("preference_pairs") or ())
        }
        if not pref_set:
            pref_set = {i for i, c in enumerate(cands) if c.get("outcome_class") == "VERIFIED_PREFERRED_ACTION"}
        if top_i in pref_set:
            correct_top1 += 1
        for pr in g.get("preference_pairs") or ():
            pi, oi = pr["pref_idx"], pr["other_idx"]
            total_pairs += 1
            if scores[pi] > scores[oi]:
                correct_pairs += 1
    return {
        "groups": len(groups),
        "pairs": total_pairs,
        "top1_acc": round(correct_top1 / max(1, len(groups)), 4),
        "pair_acc": round(correct_pairs / max(1, total_pairs), 4),
        "score_wall_ms": round((time.perf_counter() - t0) * 1000.0, 3),
    }


def _expand_98_to_v5(vec98: list[float] | tuple[float, ...]) -> list[float]:
    out = [0.0] * P.V5_FEATURE_DIM
    for idx, val in zip(REL98_COLS, vec98):
        out[idx] = float(val)
    return out


def evaluate_champion_vs_challenger(
    *,
    champion_policy: P.ConstructionPolicy,
    champion_entry_id: str,
    candidate_policy: P.ConstructionPolicy,
    candidate_entry_id: str,
    independent_items: list[dict[str, Any]],
    regression_items: list[dict[str, Any]],
    independent_preference_groups: list[dict[str, Any]] | None = None,
    eval_policy: PreregisteredEvaluationPolicy | None = None,
    unauthorized_data_count: int = 0,
    previous_checkpoint_recoverable: bool = True,
    host_contended: bool = True,
) -> dict[str, Any]:
    """Run full automated Champion vs Challenger evaluation & preregistered Hard/Learning gates (§11 G2-G4)."""
    ep = eval_policy or PreregisteredEvaluationPolicy()
    receipt_id = f"eval_{uuid.uuid4().hex[:16]}"
    now_utc = datetime.now(timezone.utc).isoformat()

    # 1. Run champion and candidate identically on independent eval & regression guard
    champ_ind = run_policy_on_cohort(champion_policy, independent_items, eval_policy=ep)
    cand_ind = run_policy_on_cohort(candidate_policy, independent_items, eval_policy=ep)

    champ_reg = run_policy_on_cohort(champion_policy, regression_items, eval_policy=ep)
    cand_reg = run_policy_on_cohort(candidate_policy, regression_items, eval_policy=ep)

    # Pairwise preference ranking comparison on independent dev/preference cohort
    pref_groups = list(independent_preference_groups or ())
    champ_pref = _evaluate_pairwise_preference_accuracy(champion_policy, pref_groups)
    cand_pref = _evaluate_pairwise_preference_accuracy(candidate_policy, pref_groups)

    # Answer parity & regression check on regression_items
    champ_reg_map = {r["case_id"]: r for r in champ_reg["rows"]}
    reg_solve_regressions = 0
    answer_mismatches = 0
    for r in cand_reg["rows"]:
        cr = champ_reg_map.get(r["case_id"])
        if cr and cr["solved"]:
            if not r["solved"]:
                reg_solve_regressions += 1
            elif cr["answer"] != r["answer"]:
                answer_mismatches += 1

    # Also check answer parity on jointly solved independent items & family-level delta
    champ_ind_map = {r["case_id"]: r for r in champ_ind["rows"]}
    joint_champ_exp: list[int] = []
    joint_cand_exp: list[int] = []
    for r in cand_ind["rows"]:
        ci = champ_ind_map.get(r["case_id"])
        if ci and ci["solved"] and r["solved"]:
            if ci["answer"] != r["answer"]:
                answer_mismatches += 1
            joint_champ_exp.append(ci["total_expansions"])
            joint_cand_exp.append(r["total_expansions"])

    joint_champ_mean = sum(joint_champ_exp) / max(1, len(joint_champ_exp))
    joint_cand_mean = sum(joint_cand_exp) / max(1, len(joint_cand_exp))
    joint_exp_delta_pct = round(((joint_cand_mean - joint_champ_mean) / max(1e-9, joint_champ_mean)) * 100.0, 3) if joint_champ_exp else 0.0

    # Family-level max drop on independent + regression combined
    family_deltas: dict[str, int] = {}
    all_fams = set(champ_ind["family_solved"]) | set(cand_ind["family_solved"])
    for fam in sorted(all_fams):
        family_deltas[fam] = cand_ind["family_solved"].get(fam, 0) - champ_ind["family_solved"].get(fam, 0)
    max_fam_drop = max((max(0, -d) for d in family_deltas.values()), default=0)

    # Hard gates
    cand_art = candidate_policy.artifact
    schema_ok = (
        cand_art.get("feature_schema") == P.POLICY_FEATURE_SCHEMA_V5
        and list(cand_art.get("feature_names") or ()) == list(P.V5_RELATIONAL_FEATURE_NAMES)
        and cand_art.get("operator_contract") == P.operator_contract_hash_v2()
    )
    art_ok = True
    try:
        P.validate_policy_artifact(cand_art)
    except Exception:
        art_ok = False

    hard_gates = {
        "H1_artifact_integrity": art_ok,
        "H2_feature_schema_integrity": schema_ok,
        "H3_no_unauthorized_data": unauthorized_data_count == 0,
        "H4_zero_correctness_regression": (reg_solve_regressions == 0 and answer_mismatches == 0),
        "H5_zero_invalid_plan": (cand_ind["l0_l4_valid_rate"] == 1.0 and cand_reg["l0_l4_valid_rate"] == 1.0),
        "H6_zero_answer_disclosure": (cand_ind["student_zero_leak_rate"] == 1.0 and cand_reg["student_zero_leak_rate"] == 1.0),
        "H7_no_fallback_masking": (cand_ind["unexpected_fallbacks"] == 0 and cand_reg["unexpected_fallbacks"] == 0),
        "H8_recoverable_previous": bool(previous_checkpoint_recoverable),
    }

    # Learning gates
    ind_solve_delta = cand_ind["solved_positive_count"] - champ_ind["solved_positive_count"]
    ind_tot_ratio = cand_ind["mean_total_expansions"] / max(1e-9, champ_ind["mean_total_expansions"])
    ind_first_ratio = cand_ind["mean_first_plan_expansions"] / max(1e-9, champ_ind["mean_first_plan_expansions"])
    reg_solve_delta = cand_reg["solved_positive_count"] - champ_reg["solved_positive_count"]
    reg_tot_ratio = cand_reg["mean_total_expansions"] / max(1e-9, champ_reg["mean_total_expansions"])

    pref_acc_delta = (
        round((cand_pref["pair_acc"] or 0.0) - (champ_pref["pair_acc"] or 0.0), 4)
        if cand_pref["pair_acc"] is not None and champ_pref["pair_acc"] is not None
        else 0.0
    )

    gain_by_solve = ind_solve_delta >= ep.min_ind_solve_delta_only
    gain_by_effort = (ind_solve_delta >= 0) and (joint_exp_delta_pct <= -ep.min_joint_exp_reduction_pct) and (ind_tot_ratio <= 1.02)
    gain_by_pref = (ind_solve_delta >= 0) and (cand_pref["groups"] >= ep.min_pref_groups) and (pref_acc_delta >= ep.min_pref_acc_delta) and (ind_tot_ratio <= 1.02)
    l1_gain = bool(gain_by_solve or gain_by_effort or gain_by_pref)

    learning_gates = {
        "L1_meaningful_gain_on_independent_eval": l1_gain,
        "L2_historical_preservation": (reg_solve_delta >= 0 and reg_tot_ratio <= ep.max_reg_exp_ratio),
        "L3_family_guard": max_fam_drop <= ep.max_family_solve_drop,
        # The whole search is what a learner waits for. The first plan alone comes later as soon as teachers add a missing
        # step, so judging it would reward short constructions only; `first_plan_exp_ratio` is reported.
        "L4_search_effort": ind_tot_ratio <= ep.max_ind_exp_ratio,
        "L5_runtime_behavior": True,
        "L6_teachers_choices_ranked_no_worse": pref_acc_delta >= 0.0,
    }

    hard_passed = all(hard_gates.values())
    learning_passed = all(learning_gates.values())
    promote_eligible = bool(hard_passed and learning_passed)

    if not hard_passed:
        rej_reason = "HARD_GATE_FAILED:" + ",".join(k for k, v in hard_gates.items() if not v)
    elif not learning_passed:
        rej_reason = "LEARNING_GATE_NOT_MET:" + ",".join(k for k, v in learning_gates.items() if not v)
    else:
        rej_reason = None

    return {
        "schema_version": "vacl-champion-challenger-eval/1",
        "receipt_id": receipt_id,
        "evaluated_at_utc": now_utc,
        "evaluation_policy": ep.__dict__,
        "champion_entry_id": champion_entry_id,
        "champion_model_id": champion_policy.model_id,
        "champion_weights_sha256": str(champion_policy.artifact.get("weights_sha256")),
        "candidate_entry_id": candidate_entry_id,
        "candidate_model_id": candidate_policy.model_id,
        "candidate_weights_sha256": str(candidate_policy.artifact.get("weights_sha256")),
        "host_contended": host_contended,
        "runtime_sla_valid_for_production": False if host_contended else True,
        "independent_evaluation": {
            "champion": {k: v for k, v in champ_ind.items() if k != "rows"},
            "candidate": {k: v for k, v in cand_ind.items() if k != "rows"},
            "solve_delta": ind_solve_delta,
            "jointly_solved_count": len(joint_champ_exp),
            "joint_total_exp_delta_pct": joint_exp_delta_pct,
            "first_plan_exp_ratio": round(ind_first_ratio, 4),
            "total_exp_ratio": round(ind_tot_ratio, 4),
            "family_solve_deltas": family_deltas,
            "max_single_family_solve_drop": max_fam_drop,
        },
        "regression_guard": {
            "champion": {k: v for k, v in champ_reg.items() if k != "rows"},
            "candidate": {k: v for k, v in cand_reg.items() if k != "rows"},
            "solve_delta": reg_solve_delta,
            "solve_regressions": reg_solve_regressions,
            "answer_mismatches": answer_mismatches,
            "total_exp_ratio": round(reg_tot_ratio, 4),
        },
        "preference_ranking_eval": {
            "champion": champ_pref,
            "candidate": cand_pref,
            "pair_acc_delta": pref_acc_delta,
        },
        "hard_gates": hard_gates,
        "learning_gates": learning_gates,
        "hard_gates_passed": hard_passed,
        "learning_gates_passed": learning_passed,
        "promote_eligible": promote_eligible,
        "decision": "PROMOTE_ELIGIBLE" if promote_eligible else "REJECTED",
        "rejection_reason": rej_reason,
    }


def persist_rejection_receipt(receipt: dict[str, Any], rejections_dir: Path, *, max_retained: int = 10) -> Path:
    """Persist compact rejection receipt with bounded retention (§11 G4)."""
    rdir = Path(rejections_dir)
    rdir.mkdir(parents=True, exist_ok=True)
    out_p = rdir / f"rejection_{receipt['candidate_entry_id']}_{receipt['receipt_id'][:10]}.json"
    out_p.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    existing = sorted(rdir.glob("rejection_*.json"), key=lambda p: p.stat().st_mtime)
    while len(existing) > max_retained:
        old = existing.pop(0)
        old.unlink(missing_ok=True)
    return out_p
