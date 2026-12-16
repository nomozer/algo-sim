# -*- coding: utf-8 -*-
"""Cycle 2: V5 F3/F7 Invariance & Stage Collision Audit, Multi-Objective Experience Collection, Conflict Analysis & Learning."""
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

import amocl_eval_core as AC  # noqa: E402
import build_agci_benchmark_corpus as BG  # noqa: E402
import build_multistep_hard_dataset as DS  # noqa: E402
import dcp_eval_core as DC  # noqa: E402
import evaluate_phase_f_model2_adoption as PF  # noqa: E402
import run_adaptive_cycle0_repro_and_option_b as C0  # noqa: E402
import run_agci_cycle1_symbolic_and_quality as C1  # noqa: E402
import run_agci_cycle2_representation_and_learning as C2  # noqa: E402
import train_and_ablate_multistep_policy as TR  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import (  # noqa: E402
    ContinuationCheckpoint,
    DynamicConstructionPlanner,
    SearchBudget,
    _apply_candidate_step,
    _compute_heuristic,
)
from app.simulation.construction.prerequisites import compute_dependency_aware_heuristic  # noqa: E402
from app.simulation.construction.state import make_initial_search_state  # noqa: E402
from app.simulation.construction.verifier import VerificationError  # noqa: E402
from app.simulation.geometry import metric as M  # noqa: E402
from app.simulation.geometry import radical as R  # noqa: E402

assert str(Path(P.__file__).resolve()).startswith(str(REPO_ROOT)), f"Wrong worktree import: {P.__file__}"

RUN_DIR = resolve_script_out_dir(f"adaptive-multi-objective-construction-learning", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
MANIFESTS_DIR = RUN_DIR / "manifests"
TMP_AMOCL = Path(r"D:\tmp\axo-session2-amocl")
CKPT_DIR = TMP_AMOCL / "checkpoints"
DS_OUT = TMP_AMOCL / "datasets/amocl_train_dev_v5_multiobjective.json"

AGCI_SPLITS_PATH = Path(r"D:\tmp\axo-session2-advanced-construction\splits\agci_splits.json")
DCP_FRESH_PATH = Path(r"D:\tmp\axo-session2-deep-compositional\splits\dcp_fresh_eval.json")
MS_DEV_CF_PATH = Path(r"D:\tmp\axo-session2-ms-intel\datasets\ms_dev_counterfactual.json")
AD_SPLITS_PATH = Path(BG.AD_SPLITS_PATH)


def _stage_a_ctx(exp_done: int = 0, max_plans: int = 3, max_exp: int = 250) -> dict[str, Any]:
    return {
        "solutions_found": 0,
        "max_plans": max_plans,
        "expanded_states": exp_done,
        "max_expanded_states": max_exp,
        "accepted_op_counts": {},
        "accepted_method_families": (),
    }


def _stage_b_ctx_from_ckpt(ckpt: ContinuationCheckpoint, exp_offset: int = 0, max_plans: int = 3, max_exp: int = 250) -> dict[str, Any]:
    from app.simulation.construction.presentation_adapter import _method_theorem_family

    acc_ops: dict[str, int] = {}
    acc_fams: list[str] = []
    for it_sol in ckpt.collected_solutions:
        for raw_op in it_sol[5]:
            op_s = str(raw_op).split("(", 1)[0]
            acc_ops[op_s] = acc_ops.get(op_s, 0) + 1
        acc_fams.append(_method_theorem_family(it_sol[1]))
    return {
        "solutions_found": len(ckpt.collected_solutions),
        "max_plans": max_plans,
        "expanded_states": int(ckpt.base_expanded_states) + exp_offset,
        "max_expanded_states": max_exp,
        "accepted_op_counts": acc_ops,
        "accepted_method_families": tuple(sorted(set(acc_fams))),
    }


def _extract_state_op_counts_and_fams(ckpt: ContinuationCheckpoint) -> tuple[dict[str, int], frozenset[str]]:
    from app.simulation.construction.presentation_adapter import _method_theorem_family

    acc_ops: dict[str, int] = {}
    fams: set[str] = set()
    for it_sol in ckpt.collected_solutions:
        for raw_op in it_sol[5]:
            op_s = str(raw_op).split("(", 1)[0]
            acc_ops[op_s] = acc_ops.get(op_s, 0) + 1
        fams.add(_method_theorem_family(it_sol[1]))
    return acc_ops, frozenset(fams)


def _run_v5_invariance_and_stage_audit(
    planner: DynamicConstructionPlanner,
    train_specs: list[dict[str, Any]],
    dev_specs: list[dict[str, Any]],
) -> dict[str, Any]:
    """Audit >= 40 states spanning Stage A and Stage B for F3/F7 invariance, parity, and zero leakage."""
    manifest = P.build_v5_feature_manifest()
    MANIFESTS_DIR.mkdir(parents=True, exist_ok=True)
    (MANIFESTS_DIR / "v5_feature_manifest.json").write_text(
        json.dumps(
            {
                "schema_version": "amocl-v5-feature-manifest/1",
                "feature_schema": P.POLICY_FEATURE_SCHEMA_V5,
                "v5_full_dim": P.V5_FEATURE_DIM,
                "v5_relational_dim": len(P.V5_RELATIONAL_FEATURE_NAMES),
                "v5_g7_names": list(P.V5_G7_NAMES),
                "features": manifest,
            },
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )
    leak_violations = [m["name"] for m in manifest if not m.get("available_pre_execution")]
    label_violations = [m["name"] for m in manifest if not m.get("vertex_label_invariant")]

    w_probe = [0.04 * ((i % 9) - 4) + (0.11 if i >= P.V4_FEATURE_DIM else 0.0) for i in range(P.V5_FEATURE_DIM)]
    art_v5 = {
        "schema_version": P.POLICY_ARTIFACT_SCHEMA,
        "model_id": "v5-audit-probe",
        "model_version": "0.0",
        "feature_schema": P.POLICY_FEATURE_SCHEMA_V5,
        "feature_names": list(P.V5_FEATURE_NAMES),
        "operator_contract": P.operator_contract_hash_v2(),
        "trained_ops": sorted(P.OPERATOR_SPECS.keys()),
        "trained_goals": sorted({str(g.get("goal_kind") or "") for sp in train_specs for g in sp.get("goal_specs") or [] if g.get("goal_kind")}),
        "architecture": {"hidden": 0},
        "normalization": {"mean": [0.15] * P.V5_FEATURE_DIM, "std": [1.15] * P.V5_FEATURE_DIM},
        "weights": {"b": 0.1, "w": w_probe},
    }
    art_v5["weights_sha256"] = P.weights_payload_sha256(art_v5)
    pol_v5 = P.ConstructionPolicy(artifact=art_v5, file_sha256=art_v5["weights_sha256"])

    rel_cols = [P.V5_FEATURE_INDEX[n] for n in P.V5_RELATIONAL_FEATURE_NAMES]
    art_rel = {
        **art_v5,
        "model_id": "v5-rel98-audit-probe",
        "feature_names": list(P.V5_RELATIONAL_FEATURE_NAMES),
        "normalization": {"mean": [0.15] * len(rel_cols), "std": [1.15] * len(rel_cols)},
        "weights": {"b": 0.1, "w": [w_probe[i] for i in rel_cols]},
    }
    art_rel["weights_sha256"] = P.weights_payload_sha256(art_rel)
    pol_rel = P.ConstructionPolicy(artifact=art_rel, file_sha256=art_rel["weights_sha256"])

    pool = [sp for sp in (train_specs + dev_specs) if sp.get("spec_kind") in ("custom_frame", "agci_custom")]
    budget_deep = SearchBudget(
        max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=1500.0,
        **P.SEARCH_ENGINES["optimized-deep-prereq"],
    )

    stage_a_audited = 0
    stage_b_audited = 0
    max_rename_diff = 0.0
    max_scale_diff = 0.0
    max_perm_diff = 0.0
    max_fast_diff = 0.0

    for sp in pool:
        if stage_a_audited >= 24 and stage_b_audited >= 20:
            break
        it0 = BG.hydrate_agci_spec(sp)
        fr0, gs0 = it0["frame"], it0["goal_specs"]
        st0 = make_initial_search_state(fr0)
        unmet0, cands0 = C2._mine_cands_with_prereq(st0, fr0, gs0)
        if len(cands0) < 2:
            continue
        h0 = _compute_heuristic(st0, gs0)
        ctx_a = _stage_a_ctx(0, 3, 250)
        ctx_b_synth = {
            "solutions_found": 1,
            "max_plans": 3,
            "expanded_states": 8,
            "max_expanded_states": 250,
            "accepted_op_counts": {cands0[0]["operator_id"]: 1},
            "accepted_method_families": (P._candidate_method_family_proxy(cands0[0]["operator_id"], cands0[0].get("goal_kind")),),
        }

        ren_res = C2._rename_state_and_cands(sp, cands0, fr0, gs0)
        it_sc = BG.hydrate_agci_spec(C1._scale_custom_frame_spec(sp, k=3))
        fr_sc, gs_sc = it_sc["frame"], it_sc["goal_specs"]
        st_sc = make_initial_search_state(fr_sc)
        unmet_sc, _ = C2._mine_cands_with_prereq(st_sc, fr_sc, gs_sc)
        h_sc = _compute_heuristic(st_sc, gs_sc)

        for ctx in (ctx_a, ctx_b_synth):
            is_b = ctx["solutions_found"] >= 1
            if (not is_b and stage_a_audited >= 26) or (is_b and stage_b_audited >= 24):
                continue
            f0 = P.candidate_features_v5_batch(st0, fr0.chart_metric, gs0, unmet0, cands0, state_heuristic=h0, stage_ctx=ctx)
            bs = pol_v5.score(f0)
            fs = pol_v5.score_candidates_fast(st0, fr0.chart_metric, gs0, unmet0, cands0, state_heuristic=h0, stage_ctx=ctx)
            max_fast_diff = max(max_fast_diff, max(abs(a - b) for a, b in zip(bs, fs)))

            f0_rel = [[r[idx] for idx in rel_cols] for r in f0]
            bs_rel = pol_rel.score(f0_rel)
            fs_rel = pol_rel.score_candidates_fast(st0, fr0.chart_metric, gs0, unmet0, cands0, state_heuristic=h0, stage_ctx=ctx)
            max_fast_diff = max(max_fast_diff, max(abs(a - b) for a, b in zip(bs_rel, fs_rel)))

            perm_idx = list(reversed(range(len(cands0))))
            fp = P.candidate_features_v5_batch(st0, fr0.chart_metric, gs0, unmet0, [cands0[i] for i in perm_idx], state_heuristic=h0, stage_ctx=ctx)
            for pi, oi in enumerate(perm_idx):
                max_perm_diff = max(max_perm_diff, max(abs(a - b) for a, b in zip(fp[pi], f0[oi])))

            f_sc = P.candidate_features_v5_batch(st_sc, fr_sc.chart_metric, gs_sc, unmet_sc, cands0, state_heuristic=h_sc, stage_ctx=ctx)
            max_scale_diff = max(max_scale_diff, max(abs(a - b) for r0, rsc in zip(f0, f_sc) for a, b in zip(r0, rsc)))

            if ren_res is not None:
                fr_r, st_r, gs_r, cands_r = ren_res
                unmet_r, _ = C2._mine_cands_with_prereq(st_r, fr_r, gs_r)
                h_r = _compute_heuristic(st_r, gs_r)
                f_r = P.candidate_features_v5_batch(st_r, fr_r.chart_metric, gs_r, unmet_r, cands_r, state_heuristic=h_r, stage_ctx=ctx)
                max_rename_diff = max(max_rename_diff, max(abs(a - b) for r0, rr in zip(f0, f_r) for a, b in zip(r0, rr)))

            if is_b:
                stage_b_audited += 1
            else:
                stage_a_audited += 1

        # Also audit a real live ContinuationCheckpoint Stage-B frontier state parity/perm!
        if stage_b_audited < 28:
            r1 = planner.plan(frame=fr0, goal_specs=gs0, budget=budget_deep, stop_after_first_plan=True)
            if r1.status == "GOAL_VERIFIED" and r1.continuation_checkpoint is not None and r1.continuation_checkpoint.frontier:
                ckpt = r1.continuation_checkpoint
                _, _, _, _, st_b = ckpt.frontier[0]
                unmet_b, cands_b = C2._mine_cands_with_prereq(st_b, fr0, gs0)
                if len(cands_b) >= 2:
                    hb = _compute_heuristic(st_b, gs0)
                    ctx_b_real = _stage_b_ctx_from_ckpt(ckpt, 1, 3, 250)
                    fb = P.candidate_features_v5_batch(st_b, fr0.chart_metric, gs0, unmet_b, cands_b, state_heuristic=hb, stage_ctx=ctx_b_real)
                    max_fast_diff = max(max_fast_diff, max(abs(a - b) for a, b in zip(pol_v5.score(fb), pol_v5.score_candidates_fast(st_b, fr0.chart_metric, gs0, unmet_b, cands_b, state_heuristic=hb, stage_ctx=ctx_b_real))))
                    perm_b = list(reversed(range(len(cands_b))))
                    fb_p = P.candidate_features_v5_batch(st_b, fr0.chart_metric, gs0, unmet_b, [cands_b[i] for i in perm_b], state_heuristic=hb, stage_ctx=ctx_b_real)
                    for pi, oi in enumerate(perm_b):
                        max_perm_diff = max(max_perm_diff, max(abs(a - b) for a, b in zip(fb_p[pi], fb[oi])))
                    stage_b_audited += 1

    total_audited = stage_a_audited + stage_b_audited
    return {
        "schema_version": "amocl-v5-invariance-audit/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "agci_eval_untouched": True,
        "v5_feature_dim": P.V5_FEATURE_DIM,
        "v5_relational_dim": len(P.V5_RELATIONAL_FEATURE_NAMES),
        "manifest_count": len(manifest),
        "pre_execution_leak_count": len(leak_violations),
        "vertex_label_violation_count": len(label_violations),
        "stage_a_states_audited": stage_a_audited,
        "stage_b_states_audited": stage_b_audited,
        "states_audited": total_audited,
        "max_rename_abs_diff": max_rename_diff,
        "max_scale_k3_abs_diff": max_scale_diff,
        "max_permutation_abs_diff": max_perm_diff,
        "max_fast_linear_parity_abs_diff": max_fast_diff,
        "f5_all_invariances_passed": (
            len(leak_violations) == 0
            and len(label_violations) == 0
            and max_rename_diff <= 1e-12
            and max_scale_diff <= 1e-12
            and max_perm_diff <= 1e-12
            and max_fast_diff <= 1e-9
            and total_audited >= 40
        ),
    }


def _rollout_child_via_planner(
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
) -> tuple[str, int | None, float | None, str | None]:
    """Evaluate a post-action child state using exact closed-loop planner search for the NEXT distinct verified plan."""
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
    res = planner.plan(
        frame=frame,
        goal_specs=goals,
        budget=sub_budget,
        resume_checkpoint=ckpt,
        rekey_on_resume=False,
    )
    if res.status == "GOAL_VERIFIED" and res.plans:
        from app.simulation.construction.presentation_adapter import _method_theorem_family

        pl = res.plans[0]
        exp_used = max(0, int(res.telemetry.get("expanded_states") or 1) - 1)
        fam = _method_theorem_family(pl.proof_graph)
        return "SOLVED", exp_used, float(pl.score_tuple[0]), fam
    if res.status == "CONTRADICTORY_CONSTRAINTS":
        return "PROVEN_DEAD_END", None, None, None
    return "BUDGET_EXHAUSTED_CONTINUATION", None, None, None


def _build_group_record(
    *,
    problem_id: str,
    structural_family: str,
    state_sig: str,
    depth: int,
    split_name: str,
    stage: str,
    cur_state: Any,
    cands: list[dict[str, Any]],
    feats_v5: list[list[float]],
    cand_results: list[dict[str, Any]],
    acc_ops: dict[str, int],
    acc_fams: frozenset[str],
    outcome_counts: collections.Counter[str],
    pair_counts: collections.Counter[str],
    pareto_records: list[dict[str, Any]],
) -> dict[str, Any] | None:
    solved_idxs = [i for i, r in enumerate(cand_results) if r["outcome_class"] == "SOLVED"]
    if not solved_idxs:
        return None
    best_obj = min(cand_results[i]["scalar_obj"] for i in solved_idxs)
    for i in solved_idxs:
        cand_results[i]["outcome_class"] = (
            "VERIFIED_PREFERRED_ACTION"
            if abs(cand_results[i]["scalar_obj"] - best_obj) <= 1e-6
            else "VERIFIED_VALID_SUBOPTIMAL"
        )
    for cr in cand_results:
        outcome_counts[cr["outcome_class"]] += 1

    # Pareto frontier on (rem_expansions asc, -diversity_gain asc, cost_delta asc)
    if stage == "stage_b":
        nd_idxs: list[int] = []
        for i in solved_idxs:
            ci = cand_results[i]
            ti = (ci["rem_expansions"], -ci["diversity_gain"], ci["cost_delta"])
            dominated = False
            for j in solved_idxs:
                if i == j:
                    continue
                cj = cand_results[j]
                tj = (cj["rem_expansions"], -cj["diversity_gain"], cj["cost_delta"])
                if all(a <= b for a, b in zip(tj, ti)) and any(a < b for a, b in zip(tj, ti)):
                    dominated = True
                    break
            if not dominated:
                nd_idxs.append(i)
        has_tradeoff = len({(cand_results[i]["rem_expansions"], cand_results[i]["diversity_gain"]) for i in nd_idxs}) >= 2
        pareto_records.append({
            "problem_id": problem_id,
            "state_sig": state_sig,
            "pareto_count": len(nd_idxs),
            "efficiency_vs_diversity_tradeoff": has_tradeoff,
            "pareto_candidates": [
                {
                    "operator_id": cands[i]["operator_id"],
                    "rem_expansions": cand_results[i]["rem_expansions"],
                    "diversity_gain": cand_results[i]["diversity_gain"],
                    "method_family": cand_results[i].get("method_family"),
                    "op_novel": cands[i]["operator_id"] not in acc_ops,
                }
                for i in nd_idxs
            ],
        })

    cand_recs: list[dict[str, Any]] = []
    for cand, fv5, cr in zip(cands, feats_v5, cand_results):
        cand_recs.append({
            "operator_id": cand["operator_id"],
            "goal_kind": cand.get("goal_kind"),
            "seen_in_accepted": cand["operator_id"] in acc_ops,
            "accepted_method_families": sorted(acc_fams),
            "outcome_class": cr["outcome_class"],
            "rem_expansions": cr["rem_expansions"],
            "diversity_gain": cr["diversity_gain"],
            "method_family": cr.get("method_family"),
            "cost_delta": cr["cost_delta"],
            "scalar_obj": cr["scalar_obj"],
            "scalar_obj_eff": cr["scalar_obj_eff"],
            "features_v5": fv5,
            "features_v4": fv5[: P.V4_FEATURE_DIM],
            "features_v3": fv5[: P.V3_FEATURE_DIM],
        })

    prefs = [i for i, c in enumerate(cand_recs) if c["outcome_class"] == "VERIFIED_PREFERRED_ACTION"]
    pairs: list[dict[str, Any]] = []
    for pi in prefs:
        p_exp = int(cand_recs[pi]["rem_expansions"] or 0)
        p_obj = float(cand_recs[pi]["scalar_obj"])
        p_div = int(cand_recs[pi]["diversity_gain"] or 0)
        for ni, nc in enumerate(cand_recs):
            if ni == pi:
                continue
            oc = nc["outcome_class"]
            if oc == "VERIFIED_VALID_SUBOPTIMAL":
                kind = "VERIFIED_DIVERSITY_DOMINANCE" if (p_div > int(nc["diversity_gain"] or 0)) else "VERIFIED_COST_DOMINANCE"
                pairs.append({"pref_idx": pi, "other_idx": ni, "pair_evidence_kind": kind, "margin_obj": round(float(nc["scalar_obj"]) - p_obj, 4)})
                pair_counts[kind] += 1
            elif oc in ("REJECTED_INVALID", "PROVEN_DEAD_END"):
                pairs.append({"pref_idx": pi, "other_idx": ni, "pair_evidence_kind": f"VERIFIED_VS_{oc}", "margin_obj": 2.0})
                pair_counts[f"VERIFIED_VS_{oc}"] += 1
            elif oc == "BUDGET_EXHAUSTED_CONTINUATION" and p_exp <= 18:
                pairs.append({"pref_idx": pi, "other_idx": ni, "pair_evidence_kind": "CENSORED_EFFORT_BOUND_DOMINANCE", "margin_obj": 1.2})
                pair_counts["CENSORED_EFFORT_BOUND_DOMINANCE"] += 1

    if len(cand_recs) < 2 or not prefs or not pairs:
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


def _collect_stage_a_and_stage_b_groups(
    planner: DynamicConstructionPlanner,
    specs: list[dict[str, Any]],
    split_name: str,
    *,
    max_cands_per_state: int = 10,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    """Collect verified Stage-A (first plan) and Stage-B (continuation/diversity) counterfactual groups."""
    stage_a_groups: list[dict[str, Any]] = []
    stage_b_groups: list[dict[str, Any]] = []
    a_outcomes: collections.Counter[str] = collections.Counter()
    b_outcomes: collections.Counter[str] = collections.Counter()
    a_pairs: collections.Counter[str] = collections.Counter()
    b_pairs: collections.Counter[str] = collections.Counter()
    pareto_records: list[dict[str, Any]] = []

    budget_p1 = SearchBudget(
        max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=1500.0,
        **P.SEARCH_ENGINES["optimized-deep-prereq"],
    )

    for idx_sp, sp in enumerate(specs):
        exp_pos = bool(sp.get("is_positive", not sp.get("expected_negative", True)))
        if not exp_pos:
            continue
        it = BG.hydrate_agci_spec(sp)
        fr, gs = it["frame"], it["goal_specs"]
        init_st = make_initial_search_state(fr)

        # ---- Stage A collection (root + up to 1 deeper state from Plan-1 path) ----
        a_states = [init_st]
        # Explore root and up to 1 depth-1 state using exact planner rollout
        a_idx = 0
        while a_idx < len(a_states) and a_idx < 2:
            st_cur = a_states[a_idx]
            a_idx += 1
            with M.using(fr.chart_metric):
                unmet, raw_cands = C2._mine_cands_with_prereq(st_cur, fr, gs)
            cands = raw_cands[:max_cands_per_state]
            if len(cands) < 2:
                continue
            h_cur = _compute_heuristic(st_cur, gs)
            ctx_a = _stage_a_ctx(exp_done=st_cur.depth, max_plans=3, max_exp=250)
            with M.using(fr.chart_metric):
                feats_v5 = P.candidate_features_v5_batch(st_cur, fr.chart_metric, gs, unmet, cands, state_heuristic=h_cur, stage_ctx=ctx_a)

            c_results: list[dict[str, Any]] = []
            nxt_for_depth: Any = None
            best_nxt_cost = float("inf")
            for cand_idx, cand in enumerate(cands):
                try:
                    nxt = _apply_candidate_step(
                        st_cur,
                        fr,
                        operator_id=cand["operator_id"],
                        input_id_map=cand["inputs"],
                        output_label_overrides=cand.get("overrides"),
                        params=cand.get("params"),
                        pending_resolved_id=cand.get("pending_id"),
                        origin=cand.get("origin", "AUXILIARY_CONSTRUCTION"),
                        learner_hint=cand.get("hint", cand["operator_id"]),
                        step_seq=cand_idx,
                        extra_dep_nids=tuple(cand.get("extra_dep_nids") or ()),
                    )
                except (VerificationError, R.RadicalDomainError):
                    c_results.append({"outcome_class": "REJECTED_INVALID", "rem_expansions": None, "diversity_gain": 0, "method_family": None, "cost_delta": None, "scalar_obj": None, "scalar_obj_eff": None})
                    continue

                oc, rem_exp, tot_cost, fam = _rollout_child_via_planner(
                    planner,
                    frame=fr,
                    goals=gs,
                    init_state=init_st,
                    deferred_pending=(),
                    visited_sigs={st_cur.canonical_state_signature(): st_cur.depth},
                    seen_solution_sigs=frozenset(),
                    root_projection_keys=frozenset(),
                    goal_op_cache={},
                    op_cache={},
                    child_state=nxt,
                    max_expansions=36,
                )
                if oc == "SOLVED" and rem_exp is not None and tot_cost is not None:
                    sc = float(rem_exp) + 0.35 * max(0.0, float(tot_cost) - float(st_cur.cost))
                    c_results.append({
                        "outcome_class": "SOLVED",
                        "rem_expansions": rem_exp,
                        "diversity_gain": 0,
                        "method_family": fam,
                        "cost_delta": round(float(tot_cost) - float(st_cur.cost), 4),
                        "scalar_obj": round(sc, 4),
                        "scalar_obj_eff": round(sc, 4),
                    })
                    if st_cur.depth == 0 and rem_exp >= 1 and sc < best_nxt_cost:
                        best_nxt_cost = sc
                        nxt_for_depth = nxt
                else:
                    c_results.append({"outcome_class": oc, "rem_expansions": None, "diversity_gain": 0, "method_family": None, "cost_delta": None, "scalar_obj": None, "scalar_obj_eff": None})

            grp_a = _build_group_record(
                problem_id=sp["problem_id"],
                structural_family=sp.get("family", split_name),
                state_sig=st_cur.canonical_state_signature(),
                depth=st_cur.depth,
                split_name=split_name,
                stage="stage_a",
                cur_state=st_cur,
                cands=cands,
                feats_v5=feats_v5,
                cand_results=c_results,
                acc_ops={},
                acc_fams=frozenset(),
                outcome_counts=a_outcomes,
                pair_counts=a_pairs,
                pareto_records=pareto_records,
            )
            if grp_a is not None:
                stage_a_groups.append(grp_a)
            if nxt_for_depth is not None and len(a_states) < 2:
                a_states.append(nxt_for_depth)

        # ---- Stage B collection from real Plan-1 ContinuationCheckpoint ----
        r1 = planner.plan(frame=fr, goal_specs=gs, budget=budget_p1, stop_after_first_plan=True)
        if r1.status == "GOAL_VERIFIED" and r1.continuation_checkpoint is not None and r1.continuation_checkpoint.frontier:
            ckpt = r1.continuation_checkpoint
            acc_ops, acc_fams = _extract_state_op_counts_and_fams(ckpt)
            for f_idx, (_, _, _, _, st_b) in enumerate(ckpt.frontier[:2]):
                with M.using(fr.chart_metric):
                    unmet_b, raw_b = C2._mine_cands_with_prereq(st_b, fr, gs)
                cands_b = raw_b[:max_cands_per_state]
                if len(cands_b) < 2:
                    continue
                hb = _compute_heuristic(st_b, gs)
                ctx_b = _stage_b_ctx_from_ckpt(ckpt, exp_offset=f_idx, max_plans=3, max_exp=250)
                with M.using(fr.chart_metric):
                    feats_v5_b = P.candidate_features_v5_batch(st_b, fr.chart_metric, gs, unmet_b, cands_b, state_heuristic=hb, stage_ctx=ctx_b)

                b_results: list[dict[str, Any]] = []
                for cand_idx_b, cand in enumerate(cands_b):
                    try:
                        nxt_b = _apply_candidate_step(
                            st_b,
                            fr,
                            operator_id=cand["operator_id"],
                            input_id_map=cand["inputs"],
                            output_label_overrides=cand.get("overrides"),
                            params=cand.get("params"),
                            pending_resolved_id=cand.get("pending_id"),
                            origin=cand.get("origin", "AUXILIARY_CONSTRUCTION"),
                            learner_hint=cand.get("hint", cand["operator_id"]),
                            step_seq=cand_idx_b,
                            extra_dep_nids=tuple(cand.get("extra_dep_nids") or ()),
                        )
                    except (VerificationError, R.RadicalDomainError):
                        b_results.append({"outcome_class": "REJECTED_INVALID", "rem_expansions": None, "diversity_gain": 0, "method_family": None, "cost_delta": None, "scalar_obj": None, "scalar_obj_eff": None})
                        continue

                    oc, rem_exp, tot_cost, fam = _rollout_child_via_planner(
                        planner,
                        frame=fr,
                        goals=gs,
                        init_state=ckpt.init_state,
                        deferred_pending=ckpt.deferred_pending,
                        visited_sigs=ckpt.visited_sigs,
                        seen_solution_sigs=ckpt.seen_solution_sigs,
                        root_projection_keys=ckpt.root_projection_keys,
                        goal_op_cache=ckpt.goal_op_cache,
                        op_cache=ckpt.op_cache,
                        child_state=nxt_b,
                        max_expansions=40,
                    )
                    if oc == "SOLVED" and rem_exp is not None and tot_cost is not None:
                        div_gain = 1 if (fam and fam not in acc_fams) else 0
                        cost_d = round(float(tot_cost) - float(st_b.cost), 4)
                        sc_eff = round(float(rem_exp) + 0.35 * max(0.0, cost_d), 4)
                        # Multi-objective score: effort + cost delta - diversity bonus
                        sc_mo = round(sc_eff - 1.5 * div_gain - (0.35 if cand["operator_id"] not in acc_ops else 0.0), 4)
                        b_results.append({
                            "outcome_class": "SOLVED",
                            "rem_expansions": rem_exp,
                            "diversity_gain": div_gain,
                            "method_family": fam,
                            "cost_delta": cost_d,
                            "scalar_obj": sc_mo,
                            "scalar_obj_eff": sc_eff,
                        })
                    else:
                        b_results.append({"outcome_class": oc, "rem_expansions": None, "diversity_gain": 0, "method_family": None, "cost_delta": None, "scalar_obj": None, "scalar_obj_eff": None})

                grp_b = _build_group_record(
                    problem_id=sp["problem_id"],
                    structural_family=sp.get("family", split_name),
                    state_sig=st_b.canonical_state_signature(),
                    depth=st_b.depth,
                    split_name=split_name,
                    stage="stage_b",
                    cur_state=st_b,
                    cands=cands_b,
                    feats_v5=feats_v5_b,
                    cand_results=b_results,
                    acc_ops=acc_ops,
                    acc_fams=acc_fams,
                    outcome_counts=b_outcomes,
                    pair_counts=b_pairs,
                    pareto_records=pareto_records,
                )
                if grp_b is not None:
                    stage_b_groups.append(grp_b)

        if (idx_sp + 1) % 25 == 0:
            print(f"[Cycle2 Collect {split_name}] {idx_sp + 1}/{len(specs)} | stage_a_groups={len(stage_a_groups)} stage_b_groups={len(stage_b_groups)}", flush=True)

    sum_a = {
        "split": split_name,
        "stage": "stage_a",
        "groups": len(stage_a_groups),
        "m0_optimal": sum(1 for g in stage_a_groups if g["m0_first_is_preferred"]),
        "m0_suboptimal": sum(1 for g in stage_a_groups if not g["m0_first_is_preferred"]),
        "outcome_counts": dict(a_outcomes),
        "pair_counts": dict(a_pairs),
    }
    sum_b = {
        "split": split_name,
        "stage": "stage_b",
        "groups": len(stage_b_groups),
        "m0_optimal": sum(1 for g in stage_b_groups if g["m0_first_is_preferred"]),
        "m0_suboptimal": sum(1 for g in stage_b_groups if not g["m0_first_is_preferred"]),
        "outcome_counts": dict(b_outcomes),
        "pair_counts": dict(b_pairs),
        "pareto_states": len(pareto_records),
        "states_with_efficiency_vs_diversity_tradeoff": sum(1 for p in pareto_records if p["efficiency_vs_diversity_tradeoff"]),
        "pareto_records_sample": pareto_records[:15],
    }
    return stage_a_groups, stage_b_groups, sum_a, sum_b


def _reextract_ms_dev_v5(ms_splits: dict[str, Any], ms_cf_doc: dict[str, Any]) -> list[dict[str, Any]]:
    prob_by_id = {p["problem_id"]: p for p in ms_splits["ms_dev"]}
    groups_out: list[dict[str, Any]] = []
    for grp in ms_cf_doc["groups"]:
        prob = prob_by_id[grp["problem_id"]]
        fr, gs, cur = TR._reconstruct_state_for_group(prob, grp)
        with M.using(fr.chart_metric):
            unmet, cands = DS._mine_state_cands(cur, fr, gs)
            h = _compute_heuristic(cur, gs)
            feats_v5 = P.candidate_features_v5_batch(
                cur,
                fr.chart_metric,
                gs,
                unmet,
                cands,
                state_heuristic=h,
                stage_ctx=_stage_a_ctx(exp_done=cur.depth, max_plans=3, max_exp=250),
            )
        if len(feats_v5) != len(grp["candidates"]):
            continue
        c_out = []
        for c_rec, fv5 in zip(grp["candidates"], feats_v5):
            c_out.append({
                **c_rec,
                "seen_in_accepted": False,
                "diversity_gain": 0,
                "features_v5": fv5,
                "features_v4": fv5[: P.V4_FEATURE_DIM],
                "features_v3": fv5[: P.V3_FEATURE_DIM],
            })
        groups_out.append({**grp, "stage": "stage_a", "goal_kinds": sorted({g.goal_kind for g in gs}), "candidates": c_out})
    return groups_out


def _collision_audit_stage(groups: list[dict[str, Any]], cols: list[int], *, feat_key: str) -> dict[str, Any]:
    """Compare raw feature collisions including Stage A vs Stage B opposing preferences."""
    return TR._collision_audit(groups, cols, feat_key=feat_key)


def _analyze_stage_a_vs_stage_b_conflicts(
    stage_a_groups: list[dict[str, Any]],
    stage_b_groups: list[dict[str, Any]],
) -> dict[str, Any]:
    """Quantify objective conflict between Stage A (first-plan) and Stage B (continuation/diversity)."""
    # Group preferred operator rate & novel vs repeated operator success in Stage B
    a_pref_ops: dict[str, collections.Counter[str]] = collections.defaultdict(collections.Counter)
    b_pref_ops: dict[str, collections.Counter[str]] = collections.defaultdict(collections.Counter)
    b_novel_solved = b_novel_tot = b_rep_solved = b_rep_tot = 0
    b_novel_div = 0

    for g in stage_a_groups:
        pid = g["problem_id"]
        for c in g["candidates"]:
            if c["outcome_class"] == "VERIFIED_PREFERRED_ACTION":
                a_pref_ops[pid][c["operator_id"]] += 1

    for g in stage_b_groups:
        pid = g["problem_id"]
        for c in g["candidates"]:
            if c["outcome_class"] == "VERIFIED_PREFERRED_ACTION":
                b_pref_ops[pid][c["operator_id"]] += 1
            if c.get("seen_in_accepted"):
                b_rep_tot += 1
                if c["outcome_class"] in ("VERIFIED_PREFERRED_ACTION", "VERIFIED_VALID_SUBOPTIMAL"):
                    b_rep_solved += 1
            else:
                b_novel_tot += 1
                if c["outcome_class"] in ("VERIFIED_PREFERRED_ACTION", "VERIFIED_VALID_SUBOPTIMAL"):
                    b_novel_solved += 1
                    b_novel_div += int(c.get("diversity_gain") or 0)

    shared_pids = sorted(set(a_pref_ops.keys()) & set(b_pref_ops.keys()))
    disagreements = 0
    for pid in shared_pids:
        top_a = a_pref_ops[pid].most_common(1)[0][0]
        top_b = b_pref_ops[pid].most_common(1)[0][0]
        if top_a != top_b:
            disagreements += 1

    # Also measure pairwise inversion rate if V4 (151d) features are merged across A & B
    v4_cols = list(range(P.V4_FEATURE_DIM))
    v5_cols = list(range(P.V5_FEATURE_DIM))
    merged = stage_a_groups + stage_b_groups
    col_v4_merged = _collision_audit_stage(merged, v4_cols, feat_key="features_v4")
    col_v5_merged = _collision_audit_stage(merged, v5_cols, feat_key="features_v5")

    return {
        "shared_problems_with_stage_a_and_b_prefs": len(shared_pids),
        "top_preferred_op_disagreements": disagreements,
        "problem_level_top_op_conflict_rate": round(disagreements / max(1, len(shared_pids)), 4),
        "stage_b_novel_op_candidates": b_novel_tot,
        "stage_b_novel_op_valid_cont_rate": round(b_novel_solved / max(1, b_novel_tot), 4),
        "stage_b_novel_op_new_method_family_count": b_novel_div,
        "stage_b_repeated_op_candidates": b_rep_tot,
        "stage_b_repeated_op_valid_cont_rate": round(b_rep_solved / max(1, b_rep_tot), 4),
        "merged_v4_151d_collision_audit": col_v4_merged,
        "merged_v5_161d_collision_audit": col_v5_merged,
    }


def _train_v5_model(
    *,
    tag: str,
    groups: list[dict[str, Any]],
    cols: list[int],
    hidden: int = 0,
    lr: float = 0.035,
    epochs: int = 38,
    seed: int = 20261224,
) -> tuple[P.ConstructionPolicy, str]:
    raw_vecs = [c["features_v5"] for g in groups for c in g["candidates"]]
    pairs, _ = C2._make_pairs_by_key(groups, feat_key="features_v5", mode="pair", seed=seed)
    mean, std = TR._fit_norm(raw_vecs, cols)
    d = len(cols)
    rng = random.Random(seed)
    norm_pairs = [(TR._norm_vec(xp, cols, mean, std), TR._norm_vec(xo, cols, mean, std), wt) for xp, xo, wt in pairs]

    trained_ops = sorted({str(c["operator_id"]) for g in groups for c in g["candidates"] if c.get("operator_id")})
    trained_goals = sorted({
        str(gk)
        for g in groups
        for gk in ([c.get("goal_kind") for c in g["candidates"]] + list(g.get("goal_kinds") or []))
        if gk
    })

    if hidden == 0:
        w = [0.0] * d
        b = 0.0
        mw, vw = [0.0] * d, [0.0] * d
        t_step = 0
        b1, b2, eps = 0.9, 0.999, 1e-8
        l2 = 1e-3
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
        mW1 = [[0.0] * d for _ in range(hidden)]
        vW1 = [[0.0] * d for _ in range(hidden)]
        mb1, vb1 = [0.0] * hidden, [0.0] * hidden
        mw2, vw2 = [0.0] * hidden, [0.0] * hidden
        t_step = 0
        b1c, b2c, eps = 0.9, 0.999, 1e-8
        l2 = 1e-3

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
        "model_id": f"axo-amocl-{tag}",
        "model_version": "c2",
        "feature_schema": P.POLICY_FEATURE_SCHEMA_V5,
        "feature_names": [P.V5_FEATURE_NAMES[c] for c in cols],
        "operator_contract": P.operator_contract_hash_v2(),
        "trained_ops": trained_ops,
        "trained_goals": trained_goals,
        "architecture": {"hidden": hidden},
        "normalization": {"mean": mean, "std": std},
        "weights": weights_dict,
    }
    art["weights_sha256"] = P.weights_payload_sha256(art)
    P.validate_policy_artifact(art)
    out_p = CKPT_DIR / f"{tag}.json"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(art, indent=2) + "\n").encode("utf-8")
    out_p.write_bytes(raw)
    fsha = hashlib.sha256(raw).hexdigest()
    pol = P.load_policy_artifact(out_p, expected_sha256=fsha)
    return pol, str(out_p)


def _eval_items(
    planner: DynamicConstructionPlanner,
    items: list[tuple[str, dict[str, Any], dict[str, Any]]],
    *,
    engine_selector: Any,
    max_plans: int = 3,
    policy_guide_factory: Any = None,
    baseline_rows: list[dict[str, Any]] | None = None,
    check_scene3d: bool = True,
    measure_diversity: bool = True,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    rows = []
    for st_name, it, sp in items:
        exp_pos = bool(it.get("expected_positive", sp.get("is_positive", not sp.get("expected_negative", True))))
        rows.append(
            AC.evaluate_single_case(
                planner,
                case_id=it["case_id"],
                stratum=st_name,
                group_key=str(sp.get("problem_family") or it.get("family") or st_name),
                frame=it["frame"],
                goal_specs=it["goal_specs"],
                expected_positive=exp_pos,
                oracle_answers=(sp.get("_oracle_answers") if sp else it.get("oracle_answers")) if exp_pos else None,
                engine_selector=engine_selector,
                max_plans=max_plans,
                policy_guide_factory=policy_guide_factory,
                check_scene3d=check_scene3d,
                measure_diversity=measure_diversity,
            )
        )
    return rows, AC.compute_amocl_metrics(rows, baseline_rows=baseline_rows)


def main() -> int:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    MANIFESTS_DIR.mkdir(parents=True, exist_ok=True)
    CKPT_DIR.mkdir(parents=True, exist_ok=True)

    locked_m = json.loads((MANIFESTS_DIR / "locked_checkpoints_manifest.json").read_text(encoding="utf-8"))
    gates_spec = json.loads((MANIFESTS_DIR / "preregistered_amocl_gates.json").read_text(encoding="utf-8"))

    splits_payload = json.loads(AGCI_SPLITS_PATH.read_text(encoding="utf-8"))
    # Strict anti-leakage boundary: use ONLY agci_train and ms_dev for training; agci_dev for tuning/dev eval; NEVER read agci_eval_*!
    train_specs = list(splits_payload["agci_train"])
    dev_specs = list(splits_payload["agci_dev"])
    del splits_payload

    ms_splits = json.loads(Path(C0.MS_SPLITS_PATH).read_text(encoding="utf-8"))
    ms_cf_doc = json.loads(MS_DEV_CF_PATH.read_text(encoding="utf-8"))
    ad_splits = json.loads(AD_SPLITS_PATH.read_text(encoding="utf-8"))
    dcp_fresh = json.loads(DCP_FRESH_PATH.read_text(encoding="utf-8"))

    planner = DynamicConstructionPlanner(mode="v2")

    # ── 1. V5 F3/F7 Invariance & Stage-A/B Audit (>= 40 states) ──
    print("[Cycle2 1/5] Running V5 invariance & leakage audit...", flush=True)
    v5_audit = _run_v5_invariance_and_stage_audit(planner, train_specs, dev_specs)
    assert v5_audit["f5_all_invariances_passed"], f"V5 audit failed: {v5_audit}"
    print(f"  states_audited={v5_audit['states_audited']} max_rename={v5_audit['max_rename_abs_diff']} max_scale={v5_audit['max_scale_k3_abs_diff']} max_fast={v5_audit['max_fast_linear_parity_abs_diff']}", flush=True)

    # ── 2. Collect Stage-A & Stage-B Multi-Objective Experience (agci_train, agci_dev, ms_dev) ──
    print("[Cycle2 2/5] Collecting Stage-A & Stage-B multi-objective experience...", flush=True)
    tr_a, tr_b, tr_a_sum, tr_b_sum = _collect_stage_a_and_stage_b_groups(planner, train_specs, "agci_train")
    dev_a, dev_b, dev_a_sum, dev_b_sum = _collect_stage_a_and_stage_b_groups(planner, dev_specs, "agci_dev")
    ms_dev_v5 = _reextract_ms_dev_v5(ms_splits, ms_cf_doc)

    cols_v3 = list(range(P.V3_FEATURE_DIM))
    cols_v4 = list(range(P.V4_FEATURE_DIM))
    cols_v5_full = list(range(P.V5_FEATURE_DIM))
    cols_v5_rel = [P.V5_FEATURE_INDEX[n] for n in P.V5_RELATIONAL_FEATURE_NAMES]

    conflict_report = _analyze_stage_a_vs_stage_b_conflicts(tr_a, tr_b)
    col_audit = {
        "train_stage_a": {"V4_151d": _collision_audit_stage(tr_a, cols_v4, feat_key="features_v4"), "V5_161d": _collision_audit_stage(tr_a, cols_v5_full, feat_key="features_v5")},
        "train_stage_b": {"V4_151d": _collision_audit_stage(tr_b, cols_v4, feat_key="features_v4"), "V5_rel98": _collision_audit_stage(tr_b, cols_v5_rel, feat_key="features_v5"), "V5_161d": _collision_audit_stage(tr_b, cols_v5_full, feat_key="features_v5")},
        "dev_combined": {"V4_151d": _collision_audit_stage(dev_a + dev_b, cols_v4, feat_key="features_v4"), "V5_161d": _collision_audit_stage(dev_a + dev_b, cols_v5_full, feat_key="features_v5")},
    }
    v5_audit["collision_resolution_audit"] = col_audit
    (RUN_DIR / "FEATURE_INVARIANCE_AND_LEAKAGE_AUDIT.json").write_text(json.dumps(v5_audit, indent=2) + "\n", encoding="utf-8")

    DS_OUT.parent.mkdir(parents=True, exist_ok=True)
    DS_OUT.write_text(
        json.dumps(
            {
                "train_stage_a": tr_a,
                "train_stage_b": tr_b,
                "ms_dev_stage_a": ms_dev_v5,
                "dev_stage_a": dev_a,
                "dev_stage_b": dev_b,
            },
            ensure_ascii=False,
        ) + "\n",
        encoding="utf-8",
    )

    exp_report = {
        "schema_version": "amocl-multi-objective-experience-report/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "agci_eval_untouched": True,
        "dataset_path": str(DS_OUT),
        "train_stage_a_summary": tr_a_sum,
        "train_stage_b_summary": tr_b_sum,
        "ms_dev_stage_a_groups": len(ms_dev_v5),
        "dev_stage_a_summary": dev_a_sum,
        "dev_stage_b_summary": dev_b_sum,
        "stage_a_vs_stage_b_conflict_analysis": conflict_report,
    }
    (RUN_DIR / "MODEL2_MULTI_OBJECTIVE_EXPERIENCE_REPORT.json").write_text(json.dumps(exp_report, indent=2) + "\n", encoding="utf-8")
    print(f"  tr_a={len(tr_a)} tr_b={len(tr_b)} ms_dev={len(ms_dev_v5)} conflict_rate={conflict_report['problem_level_top_op_conflict_rate']}", flush=True)

    # ── 3. Controlled Training Matrix (isolated agci_train + ms_dev ONLY!) ──
    print("[Cycle2 3/5] Training objective-conditioned V5 models...", flush=True)
    pool_stage_a = tr_a + ms_dev_v5
    pool_stage_b = tr_b
    # Balance Stage A and Stage B representation cleanly without duplicate ratio collapse
    rep_b = max(1, round(len(pool_stage_a) / max(1, len(pool_stage_b)))) if pool_stage_b else 1
    pool_unified = pool_stage_a + (pool_stage_b * min(3, rep_b))

    trained: dict[str, tuple[P.ConstructionPolicy, str, list[int]]] = {}
    configs_to_train = [
        ("StageA_V5_161d_linear", pool_stage_a, cols_v5_full, 0, 0.035),
        ("StageB_V5_161d_linear", pool_stage_b if pool_stage_b else pool_stage_a, cols_v5_full, 0, 0.035),
        ("Unified_V5_161d_linear", pool_unified, cols_v5_full, 0, 0.035),
        ("Unified_V5_rel98_linear", pool_unified, cols_v5_rel, 0, 0.035),
        ("Unified_V5_161d_mlp16", pool_unified, cols_v5_full, 16, 0.02),
    ]
    ckpt_manifest: dict[str, Any] = {}
    for mname, mpool, mcols, mhid, mlr in configs_to_train:
        pol, cpath = _train_v5_model(tag=mname.lower(), groups=mpool, cols=mcols, hidden=mhid, lr=mlr)
        trained[mname] = (pol, cpath, mcols)
        ckpt_manifest[mname] = {
            "model_id": pol.model_id,
            "feature_schema": pol.artifact["feature_schema"],
            "feature_dim": len(pol.artifact["feature_names"]),
            "hidden": mhid,
            "path": cpath,
            "file_sha256": pol.file_sha256,
            "weights_sha256": pol.artifact["weights_sha256"],
            "operator_contract": pol.artifact["operator_contract"],
            "trained_groups_count": len(mpool),
        }

    (MANIFESTS_DIR / "amocl_checkpoints_manifest.json").write_text(
        json.dumps(
            {
                "schema_version": "amocl-checkpoints-manifest/1",
                "generated_at_utc": datetime.now(timezone.utc).isoformat(),
                "training_splits": ["agci_train", "ms_dev"],
                "agci_dev_or_eval_leaked": False,
                "checkpoints": ckpt_manifest,
            },
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )

    # Offline ranking on agci_dev (Stage A, Stage B, combined)
    offline_ranking: dict[str, Any] = {
        "StageA_dev": {"M0_list_order": C2._score_groups_key(None, dev_a, cols_v5_full, feat_key="features_v5")},
        "StageB_dev": {"M0_list_order": C2._score_groups_key(None, dev_b, cols_v5_full, feat_key="features_v5")},
        "Combined_dev": {"M0_list_order": C2._score_groups_key(None, dev_a + dev_b, cols_v5_full, feat_key="features_v5")},
    }
    for mname, (pol, _cpath, mcols) in trained.items():
        offline_ranking["StageA_dev"][mname] = C2._score_groups_key(pol, dev_a, mcols, feat_key="features_v5")
        offline_ranking["StageB_dev"][mname] = C2._score_groups_key(pol, dev_b, mcols, feat_key="features_v5")
        offline_ranking["Combined_dev"][mname] = C2._score_groups_key(pol, dev_a + dev_b, mcols, feat_key="features_v5")

    # ── 4. Closed-Loop Evaluation on agci_dev & dcp_fresh_140 vs Locked Baselines ──
    print("[Cycle2 4/5] Running closed-loop evaluation on agci_dev & dcp_fresh_140...", flush=True)
    pol_v5_ship = DC.load_locked_policy(locked_m["historical_checkpoints_10"]["V5_shipped"])
    pol_ms = DC.load_locked_policy(locked_m["historical_checkpoints_10"]["MS_V1"])
    pol_93d = DC.load_locked_policy(locked_m["historical_checkpoints_10"]["DomainAware_93d"])
    pol_dcp_v4 = DC.load_locked_policy(locked_m["dcp_checkpoints_4"]["DCP_V4_full151_linear_pair"])

    dev_items = [("agci_dev", BG.hydrate_agci_spec(sp), sp) for sp in dev_specs]
    fresh_items = [(sn, BG.hydrate_agci_spec(sp), sp) for sn, arr in dcp_fresh["strata"].items() for sp in arr]

    def _ms_fac(po: P.ConstructionPolicy, *, guard: bool = True, fast: bool = True, **extra: Any):
        kw = {**C1._MS_GUIDE_KW, "enforce_trained_domain_guard": guard, "fast_linear_scoring": fast, **extra}
        return lambda _f, _g, _m: P.PolicyGuide(policy=po, **kw)

    arm_factories: list[tuple[str, Any, Any]] = [
        ("M0_deep", "optimized-deep-prereq", None),
        ("Frozen_MS_V1", "optimized-deep-prereq", _ms_fac(pol_ms)),
        ("Frozen_93d", "optimized-deep-prereq", _ms_fac(pol_93d)),
        ("Frozen_DCP_V4_full151", "optimized-deep-prereq", _ms_fac(pol_dcp_v4)),
        ("StageA_V5_161d_linear", "optimized-deep-prereq", _ms_fac(trained["StageA_V5_161d_linear"][0])),
        ("StageB_V5_161d_linear", "optimized-deep-prereq", _ms_fac(trained["StageB_V5_161d_linear"][0])),
        ("Unified_V5_161d_linear", "optimized-deep-prereq", _ms_fac(trained["Unified_V5_161d_linear"][0])),
        ("Unified_V5_rel98_linear_guarded", "optimized-deep-prereq", _ms_fac(trained["Unified_V5_rel98_linear"][0], guard=True)),
        ("Unified_V5_rel98_linear_noguard", "optimized-deep-prereq", _ms_fac(trained["Unified_V5_rel98_linear"][0], guard=False)),
        ("Unified_V5_161d_mlp16", "optimized-deep-prereq", _ms_fac(trained["Unified_V5_161d_mlp16"][0], fast=False)),
        (
            "StageAware_StageA_V5_then_StageB_V5_norekey",
            "optimized-deep-prereq",
            lambda _f, _g, _m: P.PolicyGuide(
                policy=trained["StageA_V5_161d_linear"][0],
                **C1._MS_GUIDE_KW,
                stage_b_mode="switch_policy",
                stage_b_rekey_frontier=False,
                stage_b_guide=P.PolicyGuide(policy=trained["StageB_V5_161d_linear"][0], **C1._MS_GUIDE_KW),
            ),
        ),
        (
            "StageAware_DCP_V4_then_StageB_V5_norekey",
            "optimized-deep-prereq",
            lambda _f, _g, _m: P.PolicyGuide(
                policy=pol_dcp_v4,
                **C1._MS_GUIDE_KW,
                stage_b_mode="switch_policy",
                stage_b_rekey_frontier=False,
                stage_b_guide=P.PolicyGuide(policy=trained["StageB_V5_161d_linear"][0], **C1._MS_GUIDE_KW),
            ),
        ),
        (
            "StageAware_DCP_V4_then_93d_norekey",
            "optimized-deep-prereq",
            lambda _f, _g, _m: P.PolicyGuide(
                policy=pol_dcp_v4,
                **C1._MS_GUIDE_KW,
                stage_b_mode="switch_policy",
                stage_b_rekey_frontier=False,
                stage_b_guide=P.PolicyGuide(policy=pol_93d, **C1._MS_GUIDE_KW),
            ),
        ),
    ]

    closed_eval: dict[str, dict[str, Any]] = {}
    for cohort_lbl, items_c in (("agci_dev_mp3", dev_items), ("dcp_fresh_140_mp3", fresh_items)):
        res_c: dict[str, Any] = {}
        rows_m0, base_m0_m = _eval_items(planner, items_c, engine_selector="optimized-deep-prereq", max_plans=3, check_scene3d=True, measure_diversity=True)
        res_c["M0_deep"] = base_m0_m
        for aname, eng_sel, pg_fac in arm_factories[1:]:
            _r_arm, m_arm = _eval_items(planner, items_c, engine_selector=eng_sel, max_plans=3, policy_guide_factory=pg_fac, baseline_rows=rows_m0, check_scene3d=True, measure_diversity=True)
            res_c[aname] = m_arm
            print(f"  [{cohort_lbl}] {aname}: pos={m_arm['positive_solved']}/{m_arm['positive_total']} plans={m_arm['plans_valid_total']} fp={m_arm['c_first_mean_expanded']} cont={m_arm['c_continue_mean_expanded']} all_pos={m_arm['positive_attempt_mean_expanded']} p95={m_arm['positive_attempt_wall_p95_ms']}ms lost={len(m_arm['plans_lost_cases'])}", flush=True)
        closed_eval[cohort_lbl] = res_c

    # Counterfactual Stage-B Continuation Check on frozen DCP_V4 Plan-1 checkpoints (dcp_fresh_140)
    print("  [Counterfactual Stage-B] Capturing frozen DCP_V4 checkpoints on dcp_fresh_140...", flush=True)
    import run_amocl_cycle1_stage_aware_and_m0 as C1A  # noqa: E402
    cf_sb = C1A._counterfactual_stage_b_suite(
        planner,
        fresh_items,
        origin_name="DCP_V4_fresh140",
        stage_a_policy=pol_dcp_v4,
        stage_b_guides={
            "Continue_M0": None,
            "Continue_93d": _ms_fac(pol_93d),
            "Continue_DCP_V4_full151": _ms_fac(pol_dcp_v4),
            "Continue_StageB_V5_161d": _ms_fac(trained["StageB_V5_161d_linear"][0]),
            "Continue_Unified_V5_161d": _ms_fac(trained["Unified_V5_161d_linear"][0]),
            "Continue_Unified_V5_161d_mlp16": _ms_fac(trained["Unified_V5_161d_mlp16"][0], fast=False),
        },
    )

    # Also test max_plans=1 for StageA_V5_161d_linear vs Frozen_V5_shipped, Frozen_DCP_V4, M0_deep on dcp_fresh_140!
    mp1_rows_m0, mp1_m0_m = _eval_items(planner, fresh_items, engine_selector="optimized-deep-prereq", max_plans=1, check_scene3d=True, measure_diversity=False)
    closed_eval["dcp_fresh_140_mp1"] = {"M0_deep": mp1_m0_m}
    for aname, pg_fac in (
        ("Frozen_V5_shipped", lambda _f, _g, _m: P.PolicyGuide(policy=pol_v5_ship, **C1._V5_GUIDE_KW)),
        ("Frozen_93d", _ms_fac(pol_93d)),
        ("Frozen_DCP_V4_full151", _ms_fac(pol_dcp_v4)),
        ("StageA_V5_161d_linear", _ms_fac(trained["StageA_V5_161d_linear"][0])),
        ("Unified_V5_161d_linear", _ms_fac(trained["Unified_V5_161d_linear"][0])),
        ("Unified_V5_161d_mlp16", _ms_fac(trained["Unified_V5_161d_mlp16"][0], fast=False)),
    ):
        _, m_1 = _eval_items(planner, fresh_items, engine_selector="optimized-deep-prereq", max_plans=1, policy_guide_factory=pg_fac, baseline_rows=mp1_rows_m0, check_scene3d=True, measure_diversity=False)
        closed_eval["dcp_fresh_140_mp1"][aname] = m_1

    # Pick strongest AMOCL arms on agci_dev & dcp_fresh_140 for forgetting controls & gate evaluation
    amocl_arms = [a[0] for a in arm_factories[4:]]
    f_eval = closed_eval["dcp_fresh_140_mp3"]
    best_first_plan_arm = min(
        amocl_arms,
        key=lambda k: (len(f_eval[k]["plans_lost_cases"]), f_eval[k]["c_first_all_pos_attempt_mean_expanded"], f_eval[k]["positive_attempt_mean_expanded"]),
    )
    best_cont_arm = min(
        amocl_arms,
        key=lambda k: (len(f_eval[k]["plans_lost_cases"]), f_eval[k]["c_continue_mean_expanded"], -f_eval[k]["diversity"]["cases_with_multiple_distinct_methods"]),
    )
    best_full_arm = min(
        amocl_arms,
        key=lambda k: (len(f_eval[k]["plans_lost_cases"]), f_eval[k]["positive_attempt_mean_expanded"], f_eval[k]["positive_attempt_wall_p95_ms"]),
    )

    # ── 5. Forgetting Controls + Preregistered AMOCL Gate Evaluation ──
    print(f"[Cycle2 5/5] Running 4 forgetting controls on top AMOCL arms ({best_first_plan_arm}, {best_full_arm})...", flush=True)
    p75_items = [("Prospective_75", {**it, "expected_positive": True}, {}) for it in PF._load_p75_items()]
    s2_items = [("S2_48", {**it, "expected_positive": bool(it.get("is_positive", True))}, {}) for it in PF._load_s2_items()]
    ad_rep_items = [("ad_fresh_representative", BG.hydrate_agci_spec(sp), sp) for sp in ad_splits["ad_fresh_representative"]]
    ad_hard_items = [("ad_fresh_hard", BG.hydrate_agci_spec(sp), sp) for sp in ad_splits["ad_fresh_hard"]]

    ctrl_specs = [
        ("Prospective_75", p75_items, 75, 0, True),
        ("S2_48", s2_items, 34, 14, True),
        ("ad_fresh_representative", ad_rep_items, 90, 10, False),
        ("ad_fresh_hard", ad_hard_items, 42, 0, False),
    ]
    base_ctrl_rows: dict[str, list[dict[str, Any]]] = {}
    for clbl, citems, _, _, _ in ctrl_specs:
        base_ctrl_rows[clbl], _ = _eval_items(planner, citems, engine_selector="optimized-prereq", max_plans=3, check_scene3d=False, measure_diversity=False)

    arm_fac_map = {a[0]: a[2] for a in arm_factories}
    forgetting_by_arm: dict[str, dict[str, Any]] = {}
    for target_arm in sorted({best_first_plan_arm, best_cont_arm, best_full_arm, "Unified_V5_161d_linear", "StageA_V5_161d_linear"}):
        fac = arm_fac_map[target_arm]
        ctrls_doc: dict[str, Any] = {}
        for clbl, citems, min_pos, min_neg, sc3 in ctrl_specs:
            _, cand_m_c = _eval_items(planner, citems, engine_selector="optimized-prereq", max_plans=3, policy_guide_factory=fac, baseline_rows=base_ctrl_rows[clbl], check_scene3d=sc3, measure_diversity=False)
            cand_m_c["min_positive_solved"] = min_pos
            if min_neg:
                cand_m_c["min_negative_refused"] = min_neg
            ctrls_doc[clbl] = cand_m_c
        forgetting_by_arm[target_arm] = ctrls_doc

    strongest_frozen_fp = min(("Frozen_MS_V1", "Frozen_93d", "Frozen_DCP_V4_full151"), key=lambda k: f_eval[k]["c_first_all_pos_attempt_mean_expanded"])
    strongest_frozen_cont = min(("Frozen_MS_V1", "Frozen_93d", "Frozen_DCP_V4_full151"), key=lambda k: f_eval[k]["c_continue_mean_expanded"])
    strongest_frozen_full = min(("Frozen_MS_V1", "Frozen_93d", "Frozen_DCP_V4_full151"), key=lambda k: f_eval[k]["positive_attempt_mean_expanded"])

    gates_doc = {
        "first_plan_gate": AC.evaluate_amocl_gates(
            f_eval[best_first_plan_arm],
            f_eval["M0_deep"],
            f_eval[strongest_frozen_fp],
            forgetting_by_arm[best_first_plan_arm],
            v5_audit,
            gates_spec["first_plan_qualification_gate"],
            objective="first_plan",
        ),
        "continuation_gate": AC.evaluate_amocl_gates(
            f_eval[best_cont_arm],
            f_eval["M0_deep"],
            f_eval[strongest_frozen_cont],
            forgetting_by_arm[best_cont_arm],
            v5_audit,
            gates_spec["continuation_qualification_gate"],
            objective="continuation",
        ),
        "full_search_promotion_gate": AC.evaluate_amocl_gates(
            f_eval[best_full_arm],
            f_eval["M0_deep"],
            f_eval[strongest_frozen_full],
            forgetting_by_arm[best_full_arm],
            v5_audit,
            gates_spec["full_search_promotion_gate"],
            objective="full_search",
        ),
    }

    learning_doc = {
        "schema_version": "amocl-objective-conditioned-learning/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "agci_eval_untouched": True,
        "training_corpus_isolation": ["agci_train", "ms_dev"],
        "offline_dev_ranking": offline_ranking,
        "counterfactual_stage_b_dcp_v4_fresh140": cf_sb,
        "closed_loop_evaluation": closed_eval,
        "selected_candidates": {
            "best_first_plan_arm": best_first_plan_arm,
            "best_continuation_arm": best_cont_arm,
            "best_full_search_arm": best_full_arm,
            "strongest_frozen_first_plan": strongest_frozen_fp,
            "strongest_frozen_continuation": strongest_frozen_cont,
            "strongest_frozen_full_search": strongest_frozen_full,
        },
        "forgetting_controls": forgetting_by_arm,
        "gate_evaluations_dcp_fresh_140": gates_doc,
    }
    (RUN_DIR / "MODEL2_OBJECTIVE_CONDITIONED_LEARNING_RESULTS.json").write_text(
        json.dumps(learning_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"DONE Cycle 2 | best_fp={best_first_plan_arm} best_cont={best_cont_arm} best_full={best_full_arm}", flush=True)
    print(f"Gate verdicts: fp={gates_doc['first_plan_gate']['verdict']} cont={gates_doc['continuation_gate']['verdict']} full={gates_doc['full_search_promotion_gate']['verdict']}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
