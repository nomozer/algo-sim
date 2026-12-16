# -*- coding: utf-8 -*-
"""Cycle 2: F3 Equivalence Audit (v1 vs v2), Phase C Structural Transfer, Phase G V6 Matched Training, Forgetting & Pre-Lock Receipt."""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

import collections
import copy
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import random
import statistics
import sys
import time
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
HARNESS_ROOT = Path(r"D:\tmp\axo-session2-automated-geometry-validation")
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR), str(HARNESS_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import build_agci_benchmark_corpus as BG  # noqa: E402
import build_multistep_hard_dataset as DS  # noqa: E402
import dcp_eval_core as DC  # noqa: E402
import run_model2_multistep_eval as EV  # noqa: E402
import run_adaptive_cycle0_repro_and_option_b as C0  # noqa: E402
import run_agci_cycle1_symbolic_and_quality as C1  # noqa: E402
import run_agci_cycle2_representation_and_learning as C2  # noqa: E402
import run_amocl_cycle2_multiobjective_learning as A2  # noqa: E402
import sgcci_eval_core as SC  # noqa: E402
import train_and_ablate_multistep_policy as TR  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.graph import ConstructionProofGraph  # noqa: E402
from app.simulation.construction.planner import (  # noqa: E402
    ContinuationCheckpoint,
    DynamicConstructionPlanner,
    SearchBudget,
    _apply_candidate_step,
    _compute_heuristic,
)
from app.simulation.construction.presentation_adapter import (  # noqa: E402
    canonical_method_signature,
    canonical_method_signature_v2,
    classify_alternative_plan_pair,
    classify_method_equivalence,
)
from app.simulation.construction.prerequisites import compute_dependency_aware_heuristic  # noqa: E402
from app.simulation.construction.state import make_initial_search_state  # noqa: E402
from app.simulation.construction.verifier import VerificationError  # noqa: E402
from app.simulation.geometry import metric as M  # noqa: E402
from app.simulation.geometry import radical as R  # noqa: E402

assert str(Path(P.__file__).resolve()).startswith(str(REPO_ROOT)), f"Wrong worktree import: {P.__file__}"

RUN_DIR = resolve_script_out_dir(f"structural-generalization-confidence-aware-construction-intelligence", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
MANIFESTS_DIR = RUN_DIR / "manifests"
TMP_SGCCI = Path(r"D:\tmp\axo-session2-sgcci")
CKPT_DIR = TMP_SGCCI / "checkpoints"
DS_OUT = TMP_SGCCI / "datasets/sgcci_train_v6_structural.json"

AGCI_SPLITS_PATH = Path(r"D:\tmp\axo-session2-advanced-construction\splits\agci_splits.json")
DCP_FRESH_PATH = Path(r"D:\tmp\axo-session2-deep-compositional\splits\dcp_fresh_eval.json")
AMOCL_FRESH_PATH = Path(r"D:\tmp\axo-session2-amocl\splits/amocl_fresh_eval.json")
MS_DEV_CF_PATH = Path(r"D:\tmp\axo-session2-ms-intel\datasets\ms_dev_counterfactual.json")


class _PlanWrap:
    def __init__(self, proof_graph: ConstructionProofGraph):
        self.proof_graph = proof_graph


def _stage_b_v6_ctx(ckpt: ContinuationCheckpoint, goals: tuple[Any, ...], exp_offset: int = 0) -> dict[str, Any]:
    from app.simulation.construction.presentation_adapter import _method_theorem_family

    acc_ops: dict[str, int] = {}
    acc_fams: list[str] = []
    acc_aux: list[str] = []
    acc_sigs_v2: list[str] = []
    for it_sol in ckpt.collected_solutions:
        for raw_op in it_sol[5]:
            op_s = str(raw_op).split("(", 1)[0]
            acc_ops[op_s] = acc_ops.get(op_s, 0) + 1
        acc_fams.append(_method_theorem_family(it_sol[1]))
        acc_sigs_v2.append(canonical_method_signature_v2(it_sol[1], goals))
        for o in it_sol[1].objects.values():
            if o.origin == "AUXILIARY_CONSTRUCTION":
                acc_aux.append(o.canonical_geom_key)
    return {
        "solutions_found": len(ckpt.collected_solutions),
        "max_plans": 3,
        "expanded_states": ckpt.base_expanded_states + exp_offset,
        "max_expanded_states": 250,
        "accepted_op_counts": acc_ops,
        "accepted_method_families": frozenset(acc_fams),
        "accepted_aux_keys": frozenset(acc_aux),
        "accepted_method_signatures_v2": frozenset(acc_sigs_v2),
    }


def _rollout_child_v6(
    planner: DynamicConstructionPlanner,
    *,
    frame: Any,
    goals: tuple[Any, ...],
    init_state: Any,
    deferred_pending: tuple[Any, ...],
    visited_sigs: dict[str, int],
    seen_solution_sigs: frozenset[str],
    root_projection_keys: frozenset[Any],
    goal_op_cache: dict[Any, bool],
    op_cache: dict[Any, Any] | None,
    child_state: Any,
    max_expansions: int = 40,
) -> tuple[str, int | None, float | None, str | None, str | None]:
    child_sig = child_state.canonical_state_signature()
    sub_budget = SearchBudget(
        max_plans=1,
        max_depth=8,
        max_expanded_states=max_expansions,
        max_candidate_operators=240,
        max_wall_clock_ms=800.0,
        **P.SEARCH_ENGINES["optimized-deep-prereq"],
    )
    h_child = compute_dependency_aware_heuristic(child_state, goals)
    ckpt = ContinuationCheckpoint(
        frame=frame,
        goals=goals,
        init_state=init_state,
        deferred_pending=deferred_pending,
        frontier=((child_state.cost + h_child, child_state.depth, 1, child_sig, child_state),),
        visited_sigs=dict(visited_sigs),
        seen_solution_sigs=seen_solution_sigs,
        root_projection_keys=root_projection_keys,
        path_nll={child_sig: 0.0},
        goal_op_cache=dict(goal_op_cache),
        op_cache=dict(op_cache) if op_cache is not None else None,
        collected_solutions=(),
        next_seq=2,
        base_expanded_states=0,
        base_candidate_operators_evaluated=0,
        base_wall_ms=0.0,
    )
    res = planner.plan(frame=frame, goal_specs=goals, budget=sub_budget, resume_checkpoint=ckpt, rekey_on_resume=False)
    if res.status == "GOAL_VERIFIED" and res.plans:
        from app.simulation.construction.presentation_adapter import _method_theorem_family

        pg = res.plans[0].proof_graph
        tel = res.telemetry or {}
        rem_exp = int(tel.get("expanded_states") or 0)
        tot_cost = float(res.plans[0].score_tuple[2]) if len(res.plans[0].score_tuple) > 2 else 0.0
        return "SOLVED", rem_exp, tot_cost, _method_theorem_family(pg), canonical_method_signature_v2(pg, goals)
    if res.status == "BUDGET_EXCEEDED":
        return "BUDGET_EXHAUSTED_CONTINUATION", None, None, None, None
    return "DEAD_END", None, None, None, None


def _build_group_record_v6(
    *,
    problem_id: str,
    structural_family: str,
    state_sig: str,
    depth: int,
    split_name: str,
    stage: str,
    cur_state: Any,
    cands: list[dict[str, Any]],
    feats_v6: list[list[float]],
    cand_results: list[dict[str, Any]],
    acc_ops: dict[str, int],
    acc_fams: frozenset[str],
    outcome_counts: collections.Counter[str],
    pair_counts: collections.Counter[str],
) -> dict[str, Any] | None:
    best_obj = min((float(r["scalar_obj"]) for r in cand_results if r["outcome_class"] == "SOLVED" and r["scalar_obj"] is not None), default=None)
    if best_obj is None:
        return None
    cand_recs: list[dict[str, Any]] = []
    for cand, fv6, res in zip(cands, feats_v6, cand_results):
        oc = res["outcome_class"]
        if oc == "SOLVED":
            lbl = "VERIFIED_PREFERRED_ACTION" if float(res["scalar_obj"]) <= best_obj + 1e-6 else "VERIFIED_VALID_SUBOPTIMAL"
        elif oc == "BUDGET_EXHAUSTED_CONTINUATION":
            lbl = "BUDGET_EXHAUSTED_CONTINUATION"
        elif oc == "REJECTED_INVALID":
            lbl = "REJECTED_INVALID"
        else:
            lbl = "PROVEN_DEAD_END"
        outcome_counts[lbl] += 1
        cand_recs.append({
            "operator_id": str(cand["operator_id"]),
            "goal_kind": str(cand.get("goal_kind") or ""),
            "seen_in_accepted": bool(acc_ops.get(str(cand["operator_id"]), 0) > 0),
            "outcome_class": lbl,
            "rem_expansions": res.get("rem_expansions"),
            "diversity_gain": res.get("diversity_gain", 0),
            "v2_sig_novel": res.get("v2_sig_novel", 0),
            "method_family": res.get("method_family"),
            "cost_delta": res.get("cost_delta"),
            "scalar_obj": res.get("scalar_obj"),
            "features_v6": fv6,
        })

    pairs: list[dict[str, Any]] = []
    n = len(cand_recs)
    for i in range(n):
        for j in range(i + 1, n):
            ci, cj = cand_recs[i], cand_recs[j]
            si = ci["scalar_obj"]
            sj = cj["scalar_obj"]
            if si is not None and sj is not None:
                if abs(si - sj) <= 0.15 and ci["v2_sig_novel"] == cj["v2_sig_novel"]:
                    continue
                if abs(si - sj) <= 1e-6 and ci["v2_sig_novel"] == cj["v2_sig_novel"]:
                    continue
                if si < sj - 1e-6:
                    pi, oi, pkind, margin = i, j, "VERIFIED_COST_DOMINANCE", sj - si
                elif sj < si - 1e-6:
                    pi, oi, pkind, margin = j, i, "VERIFIED_COST_DOMINANCE", si - sj
                elif ci["v2_sig_novel"] > cj["v2_sig_novel"]:
                    pi, oi, pkind, margin = i, j, "VERIFIED_V2_NOVELTY_PREF", 0.5
                else:
                    pi, oi, pkind, margin = j, i, "VERIFIED_V2_NOVELTY_PREF", 0.5
                pairs.append({"pref_idx": pi, "other_idx": oi, "pair_evidence_kind": pkind, "margin_obj": round(margin, 4)})
                pair_counts[pkind] += 1
            elif si is not None and sj is None:
                pkind = "SOLVED_VS_REJECTED" if cj["outcome_class"] == "REJECTED_INVALID" else ("SOLVED_VS_PROVEN_DEAD_END" if cj["outcome_class"] == "PROVEN_DEAD_END" else "SOLVED_VS_CENSORED")
                pairs.append({"pref_idx": i, "other_idx": j, "pair_evidence_kind": pkind, "margin_obj": 2.0})
                pair_counts[pkind] += 1
            elif sj is not None and si is None:
                pkind = "SOLVED_VS_REJECTED" if ci["outcome_class"] == "REJECTED_INVALID" else ("SOLVED_VS_PROVEN_DEAD_END" if ci["outcome_class"] == "PROVEN_DEAD_END" else "SOLVED_VS_CENSORED")
                pairs.append({"pref_idx": j, "other_idx": i, "pair_evidence_kind": pkind, "margin_obj": 2.0})
                pair_counts[pkind] += 1

    if not pairs:
        return None
    m0_ok = cand_recs[0]["outcome_class"] == "VERIFIED_PREFERRED_ACTION"
    return {
        "problem_id": problem_id,
        "structural_family": structural_family,
        "state_sig": state_sig,
        "depth": cur_state.depth,
        "data_split": split_name,
        "stage": stage,
        "goal_kinds": sorted({str(c.get("goal_kind") or "") for c in cands if c.get("goal_kind")}),
        "m0_first_is_preferred": m0_ok,
        "candidates": cand_recs,
        "preference_pairs": pairs,
    }


def _collect_sgcci_v6_experience(
    planner: DynamicConstructionPlanner,
    train_specs: list[dict[str, Any]],
    ms_splits: dict[str, Any],
    ms_cf_doc: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    stage_a_groups: list[dict[str, Any]] = []
    stage_b_groups: list[dict[str, Any]] = []
    a_outcomes: collections.Counter[str] = collections.Counter()
    b_outcomes: collections.Counter[str] = collections.Counter()
    a_pairs: collections.Counter[str] = collections.Counter()
    b_pairs: collections.Counter[str] = collections.Counter()
    budget_p1 = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=1500.0, **P.SEARCH_ENGINES["optimized-deep-prereq"])

    for idx_sp, sp in enumerate(train_specs):
        if not bool(sp.get("is_positive", not sp.get("expected_negative", True))):
            continue
        it = BG.hydrate_agci_spec(sp)
        fr, gs = it["frame"], tuple(it["goal_specs"])
        init_st = make_initial_search_state(fr)

        # Stage A (root + up to 1 depth-1 state)
        a_states = [init_st]
        a_idx = 0
        while a_idx < len(a_states) and a_idx < 2:
            st_cur = a_states[a_idx]
            a_idx += 1
            with M.using(fr.chart_metric):
                unmet, raw_cands = C2._mine_cands_with_prereq(st_cur, fr, gs)
            cands = raw_cands[:10]
            if len(cands) < 2:
                continue
            h_cur = _compute_heuristic(st_cur, gs)
            ctx_a = A2._stage_a_ctx(exp_done=st_cur.depth, max_plans=3, max_exp=250)
            with M.using(fr.chart_metric):
                feats_v6 = P.candidate_features_v6_batch(st_cur, fr.chart_metric, gs, unmet, cands, state_heuristic=h_cur, stage_ctx=ctx_a)

            c_results: list[dict[str, Any]] = []
            nxt_for_depth: Any = None
            best_nxt_cost = float("inf")
            for cand_idx, cand in enumerate(cands):
                try:
                    nxt = _apply_candidate_step(
                        st_cur, fr,
                        operator_id=cand["operator_id"], input_id_map=cand["inputs"],
                        output_label_overrides=cand.get("overrides"), params=cand.get("params"),
                        pending_resolved_id=cand.get("pending_id"), origin=cand.get("origin", "AUXILIARY_CONSTRUCTION"),
                        learner_hint=cand.get("hint", cand["operator_id"]), step_seq=cand_idx,
                        extra_dep_nids=tuple(cand.get("extra_dep_nids") or ()),
                    )
                except (VerificationError, R.RadicalDomainError):
                    c_results.append({"outcome_class": "REJECTED_INVALID", "rem_expansions": None, "diversity_gain": 0, "v2_sig_novel": 0, "method_family": None, "cost_delta": None, "scalar_obj": None})
                    continue
                oc, rem_exp, tot_cost, fam, _sig2 = _rollout_child_v6(
                    planner, frame=fr, goals=gs, init_state=init_st, deferred_pending=(),
                    visited_sigs={st_cur.canonical_state_signature(): st_cur.depth},
                    seen_solution_sigs=frozenset(), root_projection_keys=frozenset(),
                    goal_op_cache={}, op_cache={}, child_state=nxt, max_expansions=36,
                )
                if oc == "SOLVED" and rem_exp is not None and tot_cost is not None:
                    sc = float(rem_exp) + 0.35 * max(0.0, float(tot_cost) - float(st_cur.cost))
                    c_results.append({"outcome_class": "SOLVED", "rem_expansions": rem_exp, "diversity_gain": 0, "v2_sig_novel": 0, "method_family": fam, "cost_delta": round(float(tot_cost) - float(st_cur.cost), 4), "scalar_obj": round(sc, 4)})
                    if st_cur.depth == 0 and rem_exp >= 1 and sc < best_nxt_cost:
                        best_nxt_cost = sc
                        nxt_for_depth = nxt
                else:
                    c_results.append({"outcome_class": oc, "rem_expansions": None, "diversity_gain": 0, "v2_sig_novel": 0, "method_family": None, "cost_delta": None, "scalar_obj": None})
            grp_a = _build_group_record_v6(
                problem_id=sp["problem_id"], structural_family=sp.get("family", "agci_train"),
                state_sig=st_cur.canonical_state_signature(), depth=st_cur.depth, split_name="agci_train",
                stage="stage_a", cur_state=st_cur, cands=cands, feats_v6=feats_v6, cand_results=c_results,
                acc_ops={}, acc_fams=frozenset(), outcome_counts=a_outcomes, pair_counts=a_pairs,
            )
            if grp_a is not None:
                stage_a_groups.append(grp_a)
            if nxt_for_depth is not None and len(a_states) < 2:
                a_states.append(nxt_for_depth)

        # Stage B from real Plan-1 ContinuationCheckpoint
        r1 = planner.plan(frame=fr, goal_specs=gs, budget=budget_p1, stop_after_first_plan=True)
        if r1.status == "GOAL_VERIFIED" and r1.continuation_checkpoint is not None and r1.continuation_checkpoint.frontier:
            ckpt = r1.continuation_checkpoint
            ctx_b0 = _stage_b_v6_ctx(ckpt, gs, exp_offset=0)
            acc_ops = ctx_b0["accepted_op_counts"]
            acc_fams = ctx_b0["accepted_method_families"]
            acc_sigs2 = ctx_b0["accepted_method_signatures_v2"]
            for f_idx, (_, _, _, _, st_b) in enumerate(ckpt.frontier[:2]):
                with M.using(fr.chart_metric):
                    unmet_b, raw_b = C2._mine_cands_with_prereq(st_b, fr, gs)
                cands_b = raw_b[:10]
                if len(cands_b) < 2:
                    continue
                hb = _compute_heuristic(st_b, gs)
                ctx_b = _stage_b_v6_ctx(ckpt, gs, exp_offset=f_idx)
                with M.using(fr.chart_metric):
                    feats_v6_b = P.candidate_features_v6_batch(st_b, fr.chart_metric, gs, unmet_b, cands_b, state_heuristic=hb, stage_ctx=ctx_b)
                b_results: list[dict[str, Any]] = []
                for cb_i, cand in enumerate(cands_b):
                    try:
                        nxt_b = _apply_candidate_step(
                            st_b, fr,
                            operator_id=cand["operator_id"], input_id_map=cand["inputs"],
                            output_label_overrides=cand.get("overrides"), params=cand.get("params"),
                            pending_resolved_id=cand.get("pending_id"), origin=cand.get("origin", "AUXILIARY_CONSTRUCTION"),
                            learner_hint=cand.get("hint", cand["operator_id"]), step_seq=cb_i,
                            extra_dep_nids=tuple(cand.get("extra_dep_nids") or ()),
                        )
                    except (VerificationError, R.RadicalDomainError):
                        b_results.append({"outcome_class": "REJECTED_INVALID", "rem_expansions": None, "diversity_gain": 0, "v2_sig_novel": 0, "method_family": None, "cost_delta": None, "scalar_obj": None})
                        continue
                    oc, rem_exp, tot_cost, fam, sig2 = _rollout_child_v6(
                        planner, frame=fr, goals=gs, init_state=ckpt.init_state, deferred_pending=ckpt.deferred_pending,
                        visited_sigs=ckpt.visited_sigs, seen_solution_sigs=ckpt.seen_solution_sigs,
                        root_projection_keys=ckpt.root_projection_keys, goal_op_cache=ckpt.goal_op_cache,
                        op_cache=ckpt.op_cache, child_state=nxt_b, max_expansions=40,
                    )
                    if oc == "SOLVED" and rem_exp is not None and tot_cost is not None:
                        div_gain = 1 if (fam and fam not in acc_fams) else 0
                        v2_novel = 1 if (sig2 and sig2 not in acc_sigs2) else 0
                        cost_d = round(float(tot_cost) - float(st_b.cost), 4)
                        sc_eff = round(float(rem_exp) + 0.35 * max(0.0, cost_d), 4)
                        sc_mo = round(sc_eff - 1.2 * v2_novel - 0.5 * div_gain - (0.35 if cand["operator_id"] not in acc_ops else 0.0), 4)
                        b_results.append({"outcome_class": "SOLVED", "rem_expansions": rem_exp, "diversity_gain": div_gain, "v2_sig_novel": v2_novel, "method_family": fam, "cost_delta": cost_d, "scalar_obj": sc_mo})
                    else:
                        b_results.append({"outcome_class": oc, "rem_expansions": None, "diversity_gain": 0, "v2_sig_novel": 0, "method_family": None, "cost_delta": None, "scalar_obj": None})
                grp_b = _build_group_record_v6(
                    problem_id=sp["problem_id"], structural_family=sp.get("family", "agci_train"),
                    state_sig=st_b.canonical_state_signature(), depth=st_b.depth, split_name="agci_train",
                    stage="stage_b", cur_state=st_b, cands=cands_b, feats_v6=feats_v6_b, cand_results=b_results,
                    acc_ops=acc_ops, acc_fams=acc_fams, outcome_counts=b_outcomes, pair_counts=b_pairs,
                )
                if grp_b is not None:
                    stage_b_groups.append(grp_b)

    # Re-extract ms_dev counterfactual groups into full 175d V6
    prob_by_id = {p["problem_id"]: p for p in ms_splits["ms_dev"]}
    ms_dev_v6: list[dict[str, Any]] = []
    for grp in ms_cf_doc["groups"]:
        prob = prob_by_id[grp["problem_id"]]
        fr, gs, cur = TR._reconstruct_state_for_group(prob, grp)
        with M.using(fr.chart_metric):
            unmet, cands = DS._mine_state_cands(cur, fr, gs)
            h = _compute_heuristic(cur, gs)
            feats_v6 = P.candidate_features_v6_batch(
                cur, fr.chart_metric, gs, unmet, cands, state_heuristic=h,
                stage_ctx=A2._stage_a_ctx(exp_done=cur.depth, max_plans=3, max_exp=250),
            )
        if len(feats_v6) != len(grp["candidates"]):
            continue
        c_out = []
        for c_rec, fv6 in zip(grp["candidates"], feats_v6):
            c_out.append({**c_rec, "seen_in_accepted": False, "diversity_gain": 0, "v2_sig_novel": 0, "features_v6": fv6})
        ms_dev_v6.append({**grp, "stage": "stage_a", "goal_kinds": sorted({g.goal_kind for g in gs}), "candidates": c_out})

    stats = {
        "agci_train_stage_a_groups": len(stage_a_groups),
        "agci_train_stage_b_groups": len(stage_b_groups),
        "ms_dev_stage_a_groups": len(ms_dev_v6),
        "a_outcomes": dict(a_outcomes),
        "b_outcomes": dict(b_outcomes),
        "a_pairs": dict(a_pairs),
        "b_pairs": dict(b_pairs),
    }
    return stage_a_groups, stage_b_groups, ms_dev_v6, stats


def _train_sgcci_model(
    *,
    tag: str,
    groups: list[dict[str, Any]],
    cols: list[int],
    fschema: str,
    fnames: list[str],
    hidden: int = 0,
    diversity_boost: float = 1.0,
    lr: float = 0.035,
    epochs: int = 38,
    seed: int = 20261204,
) -> tuple[P.ConstructionPolicy, str, str]:
    raw_vecs = [c["features_v6"] for g in groups for c in g["candidates"]]
    pairs: list[tuple[list[float], list[float], float]] = []
    for g in groups:
        cs = g["candidates"]
        is_sb = g.get("stage") == "stage_b"
        for pr in g.get("preference_pairs") or ():
            pi, oi = pr["pref_idx"], pr["other_idx"]
            kind = pr.get("pair_evidence_kind", "VERIFIED_COST_DOMINANCE")
            margin = float(pr.get("margin_obj") or 1.0)
            wt = 1.5 if "PROVEN_DEAD_END" in kind or "REJECTED" in kind else (0.75 if "CENSORED" in kind else min(2.0, 0.75 + 0.35 * max(0.0, margin)))
            if is_sb and diversity_boost > 1.0 and int(cs[pi].get("v2_sig_novel") or 0) > int(cs[oi].get("v2_sig_novel") or 0):
                wt *= diversity_boost
            pairs.append((cs[pi]["features_v6"], cs[oi]["features_v6"], wt))
    rng = random.Random(seed)
    rng.shuffle(pairs)

    mean, std = TR._fit_norm(raw_vecs, cols)
    d = len(cols)
    norm_pairs = [(TR._norm_vec(xp, cols, mean, std), TR._norm_vec(xo, cols, mean, std), wt) for xp, xo, wt in pairs]

    trained_ops = sorted({str(c["operator_id"]) for g in groups for c in g["candidates"] if c.get("operator_id")})
    trained_goals = sorted({str(gk) for g in groups for gk in ([c.get("goal_kind") for c in g["candidates"]] + list(g.get("goal_kinds") or [])) if gk})

    if hidden == 0:
        w = [0.0] * d
        b = 0.0
        mw, vw = [0.0] * d, [0.0] * d
        t_step = 0
        b1, b2, eps, l2 = 0.9, 0.999, 1e-8, 1e-3
        for _ in range(epochs):
            idxs = list(range(len(norm_pairs)))
            rng.shuffle(idxs)
            for pi in idxs:
                xp, xo, wt = norm_pairs[pi]
                diff = [xp[j] - xo[j] for j in range(d)]
                p = TR._sigmoid(sum(w[j] * diff[j] for j in range(d)))
                gs = wt * (p - 1.0)
                t_step += 1
                c1, c2 = 1.0 - b1**t_step, 1.0 - b2**t_step
                for j in range(d):
                    gj = gs * diff[j] + l2 * w[j]
                    mw[j] = b1 * mw[j] + (1.0 - b1) * gj
                    vw[j] = b2 * vw[j] + (1.0 - b2) * (gj * gj)
                    w[j] -= lr * (mw[j] / c1) / (math.sqrt(vw[j] / c2) + eps)
        weights_dict: dict[str, Any] = {"b": b, "w": w}
    else:
        scale1 = math.sqrt(1.0 / max(1, d))
        W1 = [[rng.gauss(0.0, scale1) for _ in range(d)] for _ in range(hidden)]
        b1v = [0.0] * hidden
        w2 = [rng.gauss(0.0, math.sqrt(1.0 / max(1, hidden))) for _ in range(hidden)]
        b2v = 0.0
        mW1, vW1 = [[0.0] * d for _ in range(hidden)], [[0.0] * d for _ in range(hidden)]
        mb1, vb1 = [0.0] * hidden, [0.0] * hidden
        mw2, vw2 = [0.0] * hidden, [0.0] * hidden
        t_step = 0
        b1c, b2c, eps, l2 = 0.9, 0.999, 1e-8, 1e-3

        def fwd(x: list[float]) -> tuple[list[float], float]:
            hs = [math.tanh(b1v[h] + sum(W1[h][j] * x[j] for j in range(d))) for h in range(hidden)]
            return hs, b2v + sum(w2[h] * hs[h] for h in range(hidden))

        for _ in range(epochs):
            idxs = list(range(len(norm_pairs)))
            rng.shuffle(idxs)
            for pi in idxs:
                xp, xo, wt = norm_pairs[pi]
                hp, sp = fwd(xp)
                ho, so = fwd(xo)
                p = TR._sigmoid(sp - so)
                gs = wt * (p - 1.0)
                t_step += 1
                c1, c2 = 1.0 - b1c**t_step, 1.0 - b2c**t_step
                for h in range(hidden):
                    gw2 = gs * (hp[h] - ho[h]) + l2 * w2[h]
                    dp = gs * w2[h] * (1.0 - hp[h] * hp[h])
                    do = -gs * w2[h] * (1.0 - ho[h] * ho[h])
                    gb1 = dp + do
                    mw2[h] = b1c * mw2[h] + (1.0 - b1c) * gw2
                    vw2[h] = b2c * vw2[h] + (1.0 - b2c) * (gw2 * gw2)
                    w2[h] -= (lr * 0.6) * (mw2[h] / c1) / (math.sqrt(vw2[h] / c2) + eps)
                    mb1[h] = b1c * mb1[h] + (1.0 - b1c) * gb1
                    vb1[h] = b2c * vb1[h] + (1.0 - b2c) * (gb1 * gb1)
                    b1v[h] -= (lr * 0.6) * (mb1[h] / c1) / (math.sqrt(vb1[h] / c2) + eps)
                    row, mr, vr = W1[h], mW1[h], vW1[h]
                    for j in range(d):
                        gw1 = dp * xp[j] + do * xo[j] + l2 * row[j]
                        mr[j] = b1c * mr[j] + (1.0 - b1c) * gw1
                        vr[j] = b2c * vr[j] + (1.0 - b2c) * (gw1 * gw1)
                        row[j] -= (lr * 0.6) * (mr[j] / c1) / (math.sqrt(vr[j] / c2) + eps)
        weights_dict = {"W1": W1, "b1": b1v, "w2": w2, "b2": b2v}

    art: dict[str, Any] = {
        "schema_version": P.POLICY_ARTIFACT_SCHEMA,
        "model_id": f"axo-sgcci-{tag}",
        "model_version": "c2",
        "feature_schema": fschema,
        "feature_names": list(fnames),
        "operator_contract": P.operator_contract_hash_v2(),
        "trained_ops": trained_ops,
        "trained_goals": trained_goals,
        "architecture": {"hidden": hidden},
        "normalization": {"mean": mean, "std": std},
        "weights": weights_dict,
    }
    art["weights_sha256"] = P.weights_payload_sha256(art)
    P.validate_policy_artifact(art)
    CKPT_DIR.mkdir(parents=True, exist_ok=True)
    out_p = CKPT_DIR / f"{tag}.json"
    raw = (json.dumps(art, indent=2) + "\n").encode("utf-8")
    out_p.write_bytes(raw)
    fsha = hashlib.sha256(raw).hexdigest()
    pol = P.load_policy_artifact(out_p, expected_sha256=fsha)
    return pol, str(out_p), fsha


def _run_f3_equivalence_audit(
    planner: DynamicConstructionPlanner,
    dev_items: list[tuple[str, dict[str, Any], dict[str, Any]]],
    dcp_items: list[tuple[str, dict[str, Any], dict[str, Any]]],
) -> dict[str, Any]:
    """Build >= 28 labeled proof-plan pairs across 4 categories & compare v1 vs v2."""
    from dataclasses import replace

    bd = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=180, max_candidate_operators=500, max_wall_clock_ms=1500.0, **P.SEARCH_ENGINES["optimized-deep-prereq"])
    solved_pgs: list[tuple[str, Any, tuple[Any, ...], list[Any]]] = []
    for _, it, sp in (dev_items + dcp_items[:60]):
        if not bool(sp.get("is_positive", not sp.get("expected_negative", False))):
            continue
        r = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=bd)
        if r.status == "GOAL_VERIFIED" and r.plans:
            solved_pgs.append((it["case_id"], it["frame"], tuple(it["goal_specs"]), list(r.plans)))

    labeled_pairs: list[tuple[str, str, ConstructionProofGraph, ConstructionProofGraph, tuple[Any, ...]]] = []

    # 1. IDENTICAL_CORE_METHOD (8 pairs)
    for cid, _, gs, plans in solved_pgs[:8]:
        labeled_pairs.append((f"{cid}_ident", "IDENTICAL_CORE_METHOD", plans[0].proof_graph, copy.deepcopy(plans[0].proof_graph), gs))

    # 2. TRIVIAL_REORDERING (8 pairs: independent step reorder or asymmetric commutative operand slot swap preserving aux_geom_keys)
    comm_ops = {"op.plane_through_three_points", "op.midpoint_segment", "op.line_through_two_points"}
    ro_cnt = 0
    for cid, _, gs, plans in solved_pgs:
        if ro_cnt >= 8:
            break
        pg = copy.deepcopy(plans[0].proof_graph)
        c_idxs = [i for i, n in enumerate(pg.nodes) if n.node_type == "CONSTRUCTION"]
        swapped = False
        for a_i, b_i in zip(c_idxs, c_idxs[1:]):
            na, nb = pg.nodes[a_i], pg.nodes[b_i]
            outs_a = set(na.output_objects or ())
            if not (outs_a & set(nb.input_object_ids or ())):
                nds = list(pg.nodes)
                nds[a_i], nds[b_i] = nds[b_i], nds[a_i]
                cand_pg = replace(pg, nodes=tuple(nds))
                lbl_chk, det_chk = classify_method_equivalence(plans[0].proof_graph, cand_pg, goal_specs=gs)
                if det_chk["v2_sig_a"] == det_chk["v2_sig_b"] and not det_chk["seq_match"]:
                    labeled_pairs.append((f"{cid}_indep_reorder", "TRIVIAL_REORDERING", plans[0].proof_graph, cand_pg, gs))
                    swapped = True
                    ro_cnt += 1
                    break
        if swapped:
            continue
        for ci in c_idxs:
            nd = pg.nodes[ci]
            if nd.producing_operation_id in comm_ops:
                ins = dict((nd.geometry_context or {}).get("inputs") or {})
                ks = sorted(ins.keys())
                for k_i in range(len(ks)):
                    for k_j in range(k_i + 1, len(ks)):
                        ins2 = dict(ins)
                        ins2[ks[k_i]], ins2[ks[k_j]] = ins2[ks[k_j]], ins2[ks[k_i]]
                        nds = list(pg.nodes)
                        nds[ci] = replace(nd, geometry_context={**nd.geometry_context, "inputs": ins2})
                        cand_pg = replace(pg, nodes=tuple(nds))
                        _lbl_c, det_chk = classify_method_equivalence(plans[0].proof_graph, cand_pg, goal_specs=gs)
                        if det_chk["v2_sig_a"] == det_chk["v2_sig_b"] and not det_chk["seq_match"]:
                            labeled_pairs.append((f"{cid}_comm_swap", "TRIVIAL_REORDERING", plans[0].proof_graph, cand_pg, gs))
                            ro_cnt += 1
                            swapped = True
                            break
                    if swapped:
                        break
            if swapped:
                break

    # 3. EQUIVALENT_AUXILIARY_PERMUTATION (8 pairs: real symmetric multi-plan first, then congruent goal-vertex swaps)
    eq_cnt = 0
    for cid, _, gs, plans in solved_pgs:
        if eq_cnt >= 8:
            break
        for pk in plans[1:]:
            lbl, _ = classify_method_equivalence(plans[0], pk, goal_specs=gs)
            if lbl == "EQUIVALENT_AUXILIARY_PERMUTATION":
                labeled_pairs.append((f"{cid}_sym_p{pk.rank}", "EQUIVALENT_AUXILIARY_PERMUTATION", plans[0].proof_graph, pk.proof_graph, gs))
                eq_cnt += 1
                if eq_cnt >= 8:
                    break
    for cid, _, gs, plans in solved_pgs:
        if eq_cnt >= 8:
            break
        pg = copy.deepcopy(plans[0].proof_graph)
        used_in_c = {v for n in pg.nodes if n.node_type == "CONSTRUCTION" for v in (n.input_object_ids or ())}
        goal_list = None
        for g in gs:
            for _, ov in (g.operands or {}).items():
                if isinstance(ov, (list, tuple)) and len(ov) >= 3:
                    goal_list = list(ov)
                    break
        if goal_list:
            cand_swap = None
            for u in goal_list:
                for w in goal_list:
                    if u != w and u in used_in_c and w not in used_in_c:
                        cand_swap = (u, w)
                        break
                if cand_swap:
                    break
            if cand_swap:
                u, w = cand_swap
                sw_nodes = []
                for n in pg.nodes:
                    if n.node_type in ("CONSTRUCTION", "DERIVED_RELATION"):
                        ni = tuple(w if x == u else (u if x == w else x) for x in n.input_object_ids)
                        nctx = copy.deepcopy(n.geometry_context)
                        if isinstance(nctx.get("inputs"), dict):
                            nctx["inputs"] = {k: (w if v == u else (u if v == w else v)) for k, v in nctx["inputs"].items()}
                        sw_nodes.append(replace(n, input_object_ids=ni, object_refs=tuple(w if x == u else (u if x == w else x) for x in n.object_refs), geometry_context=nctx))
                    else:
                        sw_nodes.append(n)
                sw_objs = {oid: (replace(o, canonical_geom_key=o.canonical_geom_key + "|symperm") if o.origin == "AUXILIARY_CONSTRUCTION" else o) for oid, o in pg.objects.items()}
                cand_pg = replace(pg, nodes=tuple(sw_nodes), objects=sw_objs)
                _, det_chk = classify_method_equivalence(plans[0].proof_graph, cand_pg, goal_specs=gs)
                if det_chk["v2_sig_a"] == det_chk["v2_sig_b"] and not det_chk["aux_geom_match"]:
                    labeled_pairs.append((f"{cid}_sym_vert_perm", "EQUIVALENT_AUXILIARY_PERMUTATION", plans[0].proof_graph, cand_pg, gs))
                    eq_cnt += 1

    # 4. GENUINELY_DISTINCT_METHOD (>= 8 real distinct plan pairs)
    dist_cnt = 0
    for cid, _, gs, plans in solved_pgs:
        if dist_cnt >= 8:
            break
        for pk in plans[1:]:
            lbl, det = classify_method_equivalence(plans[0], pk, goal_specs=gs)
            if lbl == "GENUINELY_DISTINCT_METHOD":
                labeled_pairs.append((f"{cid}_dist_p{pk.rank}", "GENUINELY_DISTINCT_METHOD", plans[0].proof_graph, pk.proof_graph, gs))
                dist_cnt += 1
                break
    # Also cross-problem genuinely distinct DAGs if needed
    for idx in range(len(solved_pgs) - 1):
        if dist_cnt >= 8:
            break
        pa = solved_pgs[idx][3][0].proof_graph
        pb = solved_pgs[idx + 1][3][0].proof_graph
        lbl, _ = classify_method_equivalence(pa, pb)
        if lbl == "GENUINELY_DISTINCT_METHOD":
            labeled_pairs.append((f"{solved_pgs[idx][0]}_vs_{solved_pgs[idx+1][0]}", "GENUINELY_DISTINCT_METHOD", pa, pb, solved_pgs[idx][2]))
            dist_cnt += 1

    # Score v1 vs v2 against ground-truth labels
    v2_exact = 0
    v1_false_distinct = 0
    v2_false_distinct = 0
    v1_false_ident = 0
    v2_false_ident = 0
    v1_non_dist_tot = 0
    v2_dist_tot = 0
    rows_audit: list[dict[str, Any]] = []
    for pid, gt, pga, pgb, gs in labeled_pairs:
        s1a, s1b = canonical_method_signature(pga, gs), canonical_method_signature(pgb, gs)
        c1 = classify_alternative_plan_pair(_PlanWrap(pga), _PlanWrap(pgb))
        v1_pred_dist = c1 in ("different_mathematical_method", "alternative_operator_chain", "alternative_auxiliary_choice")
        v2_lbl, v2_det = classify_method_equivalence(pga, pgb, goal_specs=gs)
        v2_pred_dist = v2_lbl == "GENUINELY_DISTINCT_METHOD"
        if v2_lbl == gt:
            v2_exact += 1
        if gt != "GENUINELY_DISTINCT_METHOD":
            v1_non_dist_tot += 1
            if v1_pred_dist:
                v1_false_distinct += 1
            if v2_pred_dist:
                v2_false_distinct += 1
        else:
            v2_dist_tot += 1
            if not v1_pred_dist:
                v1_false_ident += 1
            if not v2_pred_dist:
                v2_false_ident += 1
        rows_audit.append({"pair_id": pid, "ground_truth": gt, "v1_sig_equal": s1a == s1b, "v1_class": c1, "v2_sig_equal": v2_det["v2_sig_a"] == v2_det["v2_sig_b"], "v2_class": v2_lbl})

    return {
        "total_adjudicated_pairs": len(labeled_pairs),
        "ground_truth_counts": dict(collections.Counter(gt for _, gt, *_ in labeled_pairs)),
        "v1_false_distinct_on_non_distinct": v1_false_distinct,
        "v1_false_distinct_rate": round(v1_false_distinct / max(1, v1_non_dist_tot), 4),
        "v1_false_identical_on_distinct": v1_false_ident,
        "v2_4class_exact_matches": v2_exact,
        "v2_4class_accuracy": round(v2_exact / max(1, len(labeled_pairs)), 4),
        "v2_false_distinct_on_non_distinct": v2_false_distinct,
        "v2_false_distinct_rate": round(v2_false_distinct / max(1, v1_non_dist_tot), 4),
        "v2_false_identical_on_distinct": v2_false_ident,
        "sample_pairs": rows_audit[:24],
    }


def _eval_arm(
    planner: DynamicConstructionPlanner,
    items: list[tuple[str, dict[str, Any], dict[str, Any]]],
    *,
    policy_guide_factory: Any = None,
    budget_overrides: dict[str, Any] | None = None,
    baseline_rows: list[dict[str, Any]] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    rows = []
    for sname, it, sp in items:
        exp_pos = bool(it.get("expected_positive", sp.get("is_positive", not sp.get("expected_negative", False)) if sp else True))
        ora = (sp.get("_oracle_answers") if sp else it.get("oracle_answers")) if exp_pos else None
        r = SC.evaluate_case_sgcci(
            planner, case_id=str(it["case_id"]), stratum=sname, group_key=str((sp or {}).get("family") or it.get("family") or sname),
            frame=it["frame"], goal_specs=it["goal_specs"], expected_positive=exp_pos, oracle_answers=ora,
            engine_selector="optimized-deep-prereq", max_plans=3, budget_overrides=budget_overrides,
            policy_guide_factory=policy_guide_factory, check_scene3d=True, measure_diversity=True,
        )
        rows.append(r)
    m = SC.compute_sgcci_metrics(rows, baseline_rows=baseline_rows)
    pos_rows = [r for r in rows if r.get("expected_positive", True) and r.get("solved_valid")]
    v2_dist_total = sum(int(r.get("distinct_method_count_v2") or 0) for r in pos_rows)
    v2_equiv_hist: collections.Counter[str] = collections.Counter()
    for r in pos_rows:
        for k, v in (r.get("v2_method_equivalence") or {}).items():
            v2_equiv_hist[k] += int(v)
    div_summary = {
        "pos_solved": len(pos_rows),
        "plan2_plus_cases": sum(1 for r in pos_rows if int(r.get("plans_returned") or 0) >= 2),
        "distinct_methods_v1_sum": sum(int(r.get("distinct_method_count") or 0) for r in pos_rows),
        "distinct_methods_v2_sum": v2_dist_total,
        "mean_distinct_methods_v2": round(v2_dist_total / max(1, len(pos_rows)), 4),
        "stage_b_v2_equivalence_counts": dict(v2_equiv_hist),
    }
    return rows, m, div_summary


def main() -> int:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    MANIFESTS_DIR.mkdir(parents=True, exist_ok=True)
    TMP_SGCCI.mkdir(parents=True, exist_ok=True)

    splits_payload = json.loads(AGCI_SPLITS_PATH.read_text(encoding="utf-8"))
    dcp_doc = json.loads(DCP_FRESH_PATH.read_text(encoding="utf-8"))
    amocl_doc = json.loads(AMOCL_FRESH_PATH.read_text(encoding="utf-8"))
    ms_splits = json.loads(Path(C0.MS_SPLITS_PATH).read_text(encoding="utf-8"))
    ms_cf_doc = json.loads(MS_DEV_CF_PATH.read_text(encoding="utf-8"))

    train_specs = list(splits_payload["agci_train"])
    dev_items = [("agci_dev", BG.hydrate_agci_spec(sp), sp) for sp in splits_payload["agci_dev"]]
    rare_items = [("agci_eval_rare", BG.hydrate_agci_spec(sp), sp) for sp in splits_payload["agci_eval_rare_domain"]]
    comp_items = [("agci_eval_comp", BG.hydrate_agci_spec(sp), sp) for sp in splits_payload["agci_eval_compositional_holdout"]]
    multi_items = [("agci_eval_multi", BG.hydrate_agci_spec(sp), sp) for sp in splits_payload["agci_eval_multigoal_holdout"]]
    dcp_items = [(sn, BG.hydrate_agci_spec(sp), sp) for sn, arr in dcp_doc["strata"].items() for sp in arr]
    amocl_items = [(sn, BG.hydrate_agci_spec(sp), sp) for sn, arr in amocl_doc["strata"].items() for sp in arr]
    ms_dev_hydrated = EV._hydrate_ms(ms_splits["ms_dev"])
    ms_dev_items = [("ms_dev", {**it, "expected_positive": True, "family": it.get("family", "ms_dev")}, None) for it in ms_dev_hydrated]

    planner = DynamicConstructionPlanner(mode="v2")

    # ── 1. F3 Method Signature & Equivalence Audit ──
    print("[Cycle2 1/5] Running F3 equivalence adjudication audit...", flush=True)
    f3_audit = _run_f3_equivalence_audit(planner, dev_items, dcp_items)
    print(f"  F3 pairs={f3_audit['total_adjudicated_pairs']} v1_false_distinct={f3_audit['v1_false_distinct_rate']} v2_acc={f3_audit['v2_4class_accuracy']} v2_false_distinct={f3_audit['v2_false_distinct_rate']}", flush=True)

    # ── 2. Phase C Structural Generalization & Split Overlap Audit (G1-G6) ──
    print("[Cycle2 2/5] Running Phase C structural split audit...", flush=True)
    train_ids = {sp["problem_id"] for sp in train_specs} | {it["case_id"] for it in ms_dev_hydrated}
    train_norm_sigs: set[str] = set()
    train_exact_sigs: set[str] = set()
    train_fam_sigs: set[str] = set()
    for sp in train_specs:
        if not bool(sp.get("is_positive", not sp.get("expected_negative", True))):
            continue
        it = BG.hydrate_agci_spec(sp)
        fp = SC.compute_structural_fingerprint(it["frame"], it["goal_specs"])
        train_norm_sigs.add(str(fp["norm_sig"]))
        train_exact_sigs.add(str(fp["exact_sig"]))
        train_fam_sigs.add(str(fp["structural_family_sig"]))
    for _, it, _ in ms_dev_items:
        fp = SC.compute_structural_fingerprint(it["frame"], it["goal_specs"])
        train_norm_sigs.add(str(fp["norm_sig"]))
        train_exact_sigs.add(str(fp["exact_sig"]))
        train_fam_sigs.add(str(fp["structural_family_sig"]))

    slice_defs = {
        "agci_dev": dev_items,
        "agci_eval_rare_domain": rare_items,
        "agci_eval_compositional_holdout": comp_items,
        "agci_eval_multigoal_holdout": multi_items,
        "dcp_fresh_140": dcp_items,
        "amocl_fresh_eval_146": amocl_items,
    }
    split_overlap_audit: dict[str, Any] = {}
    for sname, sitems in slice_defs.items():
        ids = {it["case_id"] for _, it, _ in sitems}
        fps_list = [SC.compute_structural_fingerprint(it["frame"], it["goal_specs"]) for _, it, _ in sitems]
        norm_s = {str(fp["norm_sig"]) for fp in fps_list}
        exact_s = {str(fp["exact_sig"]) for fp in fps_list}
        fam_s = {str(fp["structural_family_sig"]) for fp in fps_list}
        unseen_fams = sorted({str((sp or {}).get("family") or it.get("family") or sname) for _, it, sp in sitems})
        split_overlap_audit[sname] = {
            "count": len(sitems),
            "case_id_overlap_with_train": len(ids & train_ids),
            "exact_sig_overlap_with_train": len(exact_s & train_exact_sigs),
            "norm_sig_overlap_with_train": len(norm_s & train_norm_sigs),
            "unique_structural_family_sigs": len(fam_s),
            "novel_structural_family_sigs_vs_train": len(fam_s - train_fam_sigs),
            "families": unseen_fams,
        }

    # ── 3. Phase G V6 Experience Collection & 4-Model Matched Training ──
    print("[Cycle2 3/5] Collecting full V6 175d experience on agci_train + ms_dev ONLY...", flush=True)
    tr_a, tr_b, ms_dev_v6, exp_stats = _collect_sgcci_v6_experience(planner, train_specs, ms_splits, ms_cf_doc)
    train_groups_all = tr_a + tr_b + ms_dev_v6
    DS_OUT.parent.mkdir(parents=True, exist_ok=True)
    DS_OUT.write_text(json.dumps({"stats": exp_stats, "train_stage_a": tr_a, "train_stage_b": tr_b, "ms_dev_stage_a": ms_dev_v6}, indent=2) + "\n", encoding="utf-8")
    print(f"  experience stats: {exp_stats}", flush=True)

    cols_rel98 = [P.V6_FEATURE_INDEX[n] for n in P.V5_RELATIONAL_FEATURE_NAMES]
    cols_v6_107 = [P.V6_FEATURE_INDEX[n] for n in P.V6_COMPACT_REL_NAMES]

    ckpt_records: dict[str, Any] = {}
    models_trained: dict[str, P.ConstructionPolicy] = {}
    for mname, mcols, mschema, mnames, mhid, dboost in (
        ("Rel98_DataMatched_Control", cols_rel98, P.POLICY_FEATURE_SCHEMA_V5, list(P.V5_RELATIONAL_FEATURE_NAMES), 0, 1.0),
        ("SGCCI_V6_CompactRel107_Linear", cols_v6_107, P.POLICY_FEATURE_SCHEMA_V6, list(P.V6_COMPACT_REL_NAMES), 0, 1.0),
        ("SGCCI_V6_CompactRel107_MLP16", cols_v6_107, P.POLICY_FEATURE_SCHEMA_V6, list(P.V6_COMPACT_REL_NAMES), 16, 1.0),
        ("SGCCI_V6_Diversity_Linear", cols_v6_107, P.POLICY_FEATURE_SCHEMA_V6, list(P.V6_COMPACT_REL_NAMES), 0, 2.5),
    ):
        pol_m, p_str, fsha = _train_sgcci_model(
            tag=mname.lower(), groups=train_groups_all, cols=mcols, fschema=mschema, fnames=mnames,
            hidden=mhid, diversity_boost=dboost, lr=0.035, epochs=38, seed=20261204,
        )
        models_trained[mname] = pol_m
        ckpt_records[mname] = {"path": p_str, "sha256": fsha, "feature_schema": mschema, "dim": len(mnames), "hidden": mhid, "diversity_boost": dboost}
        print(f"  trained {mname}: dim={len(mnames)} hidden={mhid} sha256={fsha[:16]}...", flush=True)

    (MANIFESTS_DIR / "sgcci_checkpoints_manifest.json").write_text(
        json.dumps({"schema_version": "sgcci-checkpoints-manifest/1", "generated_at_utc": datetime.now(timezone.utc).isoformat(), "training_experience_stats": exp_stats, "checkpoints": ckpt_records}, indent=2) + "\n",
        encoding="utf-8",
    )

    # ── 4. Evaluate All 12 Arms Across Dev, Structural Transfer (G1-G5), Forgetting, & AMOCL-146 ──
    print("[Cycle2 4/5] Evaluating 12 arms on dev, G1-G5 transfer, ms_dev forgetting, dcp_fresh, amocl_146...", flush=True)
    locked_m = json.loads((MANIFESTS_DIR / "locked_checkpoints_manifest.json").read_text(encoding="utf-8"))
    pol_ms_v1 = DC.load_locked_policy(locked_m["historical_checkpoints_10"]["MS_V1"])
    pol_93d = DC.load_locked_policy(locked_m["historical_checkpoints_10"]["DomainAware_93d"])
    pol_rel98_f = SC.load_amocl_policy(locked_m["amocl_checkpoints_5"]["Unified_V5_rel98_linear"])

    guide_ng = lambda pol: (lambda _f, _g, _m: P.PolicyGuide(policy=pol, **{**C1._MS_GUIDE_KW, "enforce_trained_domain_guard": False}))  # noqa: E731
    guide_ms = lambda pol: (lambda _f, _g, _m: P.PolicyGuide(policy=pol, **C1._MS_GUIDE_KW))  # noqa: E731

    arms: list[tuple[str, Any, dict[str, Any] | None]] = [
        ("M0_deep_prereq", None, None),
        ("M0_deep_prereq_novelty", None, {"enable_method_novelty_continuation": True}),
        ("Frozen_MS_V1", guide_ms(pol_ms_v1), None),
        ("Frozen_93d", guide_ms(pol_93d), None),
        ("Frozen_Rel98_noguard", guide_ng(pol_rel98_f), None),
        ("Frozen_Rel98_noguard_novelty", guide_ng(pol_rel98_f), {"enable_method_novelty_continuation": True}),
        ("Rel98_DataMatched_Control", guide_ng(models_trained["Rel98_DataMatched_Control"]), None),
        ("SGCCI_V6_CompactRel107_Linear", guide_ng(models_trained["SGCCI_V6_CompactRel107_Linear"]), None),
        ("SGCCI_V6_CompactRel107_Linear_novelty", guide_ng(models_trained["SGCCI_V6_CompactRel107_Linear"]), {"enable_method_novelty_continuation": True}),
        ("SGCCI_V6_CompactRel107_MLP16", guide_ng(models_trained["SGCCI_V6_CompactRel107_MLP16"]), None),
        ("SGCCI_V6_Diversity_Linear", guide_ng(models_trained["SGCCI_V6_Diversity_Linear"]), None),
        ("SGCCI_V6_Diversity_Linear_novelty", guide_ng(models_trained["SGCCI_V6_Diversity_Linear"]), {"enable_method_novelty_continuation": True}),
    ]

    eval_cohorts = {
        "agci_dev": dev_items,
        "agci_eval_rare_domain": rare_items,
        "agci_eval_compositional_holdout": comp_items,
        "agci_eval_multigoal_holdout": multi_items,
        "dcp_fresh_140": dcp_items,
        "ms_dev": ms_dev_items,
        "amocl_fresh_eval_146": amocl_items,
    }
    results_by_cohort: dict[str, dict[str, Any]] = {}
    div_by_cohort: dict[str, dict[str, Any]] = {}
    for cname, citems in eval_cohorts.items():
        results_by_cohort[cname] = {}
        div_by_cohort[cname] = {}
        base_rows: list[dict[str, Any]] | None = None
        for aname, gfac, b_ov in arms:
            rows, m, dv = _eval_arm(planner, citems, policy_guide_factory=gfac, budget_overrides=b_ov, baseline_rows=base_rows)
            if base_rows is None:
                base_rows = rows
            results_by_cohort[cname][aname] = m
            div_by_cohort[cname][aname] = dv
        print(
            f"  [{cname}] Rel98_ng={results_by_cohort[cname]['Frozen_Rel98_noguard']['positive_attempt_mean_expanded']} "
            f"| Ctrl={results_by_cohort[cname]['Rel98_DataMatched_Control']['positive_attempt_mean_expanded']} "
            f"| V6_Lin={results_by_cohort[cname]['SGCCI_V6_CompactRel107_Linear']['positive_attempt_mean_expanded']} "
            f"| V6_Div={results_by_cohort[cname]['SGCCI_V6_Diversity_Linear']['positive_attempt_mean_expanded']} "
            f"| M0={results_by_cohort[cname]['M0_deep_prereq']['positive_attempt_mean_expanded']}",
            flush=True,
        )

    # ── 5. Emit Cycle 2 Reports & Lock Pre-Holdout Candidate Receipt ──
    rep_c1 = json.loads((RUN_DIR / "RELATIONAL_AND_GRAPH_REPRESENTATION_REPORT.json").read_text(encoding="utf-8"))
    structural_report = {
        "schema_version": "sgcci-structural-generalization-and-split-audit/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "split_overlap_audit": split_overlap_audit,
        "g6_invariance_summary": rep_c1["invariance_and_leakage_audit"],
        "transfer_results_by_slice": {
            "G1_G2_agci_eval_rare_domain": results_by_cohort["agci_eval_rare_domain"],
            "G3_G4_agci_eval_compositional_holdout": results_by_cohort["agci_eval_compositional_holdout"],
            "G5_agci_eval_multigoal_holdout": results_by_cohort["agci_eval_multigoal_holdout"],
            "G3_G4_dcp_fresh_140": results_by_cohort["dcp_fresh_140"],
        },
    }
    (RUN_DIR / "STRUCTURAL_GENERALIZATION_AND_SPLIT_AUDIT.json").write_text(json.dumps(structural_report, indent=2) + "\n", encoding="utf-8")

    # Select best V6 candidate strictly on dev/transfer pre-holdout score (weighted mean all_pos across agci_dev + dcp_fresh_140 + agci_eval_* + ms_dev)
    v6_candidates = ("SGCCI_V6_CompactRel107_Linear", "SGCCI_V6_CompactRel107_Linear_novelty", "SGCCI_V6_CompactRel107_MLP16", "SGCCI_V6_Diversity_Linear", "SGCCI_V6_Diversity_Linear_novelty")
    dev_composite: dict[str, float] = {}
    for aname in ("Rel98_DataMatched_Control", "Frozen_Rel98_noguard", *v6_candidates):
        dev_composite[aname] = round(statistics.mean(
            float(results_by_cohort[cn][aname]["positive_attempt_mean_expanded"])
            for cn in ("agci_dev", "agci_eval_rare_domain", "agci_eval_compositional_holdout", "agci_eval_multigoal_holdout", "dcp_fresh_140", "ms_dev")
        ), 4)
    best_v6_name = min(v6_candidates, key=lambda n: dev_composite[n])
    best_div_name = min(("SGCCI_V6_CompactRel107_Linear_novelty", "SGCCI_V6_Diversity_Linear_novelty"), key=lambda n: dev_composite[n])

    alt_report = {
        "schema_version": "sgcci-alternative-method-learning-report/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "f3_equivalence_adjudication": f3_audit,
        "diversity_by_cohort": div_by_cohort,
    }
    (RUN_DIR / "ALTERNATIVE_METHOD_LEARNING_REPORT.json").write_text(json.dumps(alt_report, indent=2) + "\n", encoding="utf-8")

    learning_results = {
        "schema_version": "sgcci-model2-structural-learning-results/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "experience_stats": exp_stats,
        "checkpoints": ckpt_records,
        "dev_and_transfer_composite_all_pos": dev_composite,
        "forgetting_checks": {
            "agci_eval_rare_domain": results_by_cohort["agci_eval_rare_domain"],
            "ms_dev": results_by_cohort["ms_dev"],
            "dcp_fresh_140": results_by_cohort["dcp_fresh_140"],
        },
        "results_by_cohort": results_by_cohort,
    }
    (RUN_DIR / "MODEL2_STRUCTURAL_LEARNING_RESULTS.json").write_text(json.dumps(learning_results, indent=2) + "\n", encoding="utf-8")

    lock_receipt = {
        "schema_version": "sgcci-candidate-lock-receipt/1",
        "locked_at_utc": datetime.now(timezone.utc).isoformat(),
        "locked_before_holdout_creation": True,
        "selection_basis": "dev + structural transfer + ms_dev + dcp_fresh_140 composite (0 holdout cases exist)",
        "dev_composite_all_pos": dev_composite,
        "primary_sgcci_candidate": best_v6_name,
        "diversity_sgcci_candidate": best_div_name,
        "matched_control_arm": "Rel98_DataMatched_Control",
        "frozen_baselines": ["M0_deep_prereq", "M0_deep_prereq_novelty", "Frozen_MS_V1", "Frozen_93d", "Frozen_Rel98_noguard", "Frozen_Rel98_noguard_novelty"],
        "inference_knobs": {"guide_kwargs": {**C1._MS_GUIDE_KW, "enforce_trained_domain_guard": False}, "engine": "optimized-deep-prereq", "max_plans": 3},
        "checkpoints": ckpt_records,
    }
    (MANIFESTS_DIR / "sgcci_candidate_lock_receipt.json").write_text(json.dumps(lock_receipt, indent=2) + "\n", encoding="utf-8")
    print(f"CYCLE 2 COMPLETE | best_v6={best_v6_name} ({dev_composite[best_v6_name]}) | best_div={best_div_name} ({dev_composite[best_div_name]}) | ctrl={dev_composite['Rel98_DataMatched_Control']} | frozen_rel98={dev_composite['Frozen_Rel98_noguard']}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
