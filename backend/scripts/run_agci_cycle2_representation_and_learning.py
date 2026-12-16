# -*- coding: utf-8 -*-
"""Cycle 2: Policy V4 (151d) & ID-Free V4_RELATIONAL (88d) Representation,
F5 Invariances, Pre-Execution Leakage Audit, Counterfactual Rollout Learning
& Strict O4/G8 Promotion Gate.

STRICT SPLIT DISCIPLINE:
- NEVER accesses any `agci_eval_*` held-out stratum.
- Audits & trains ONLY on `agci_train` (+ frozen `ms_dev` control).
- Evaluates model ablations ONLY on `agci_dev` + forgetting controls
  (`Prospective_75`, `S2_48`, `ad_fresh_representative`, `ad_fresh_hard`).
"""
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
import heapq
import itertools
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
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.operators import GoalSpec, evaluate_goal_if_witnessed  # noqa: E402
from app.simulation.construction.planner import (  # noqa: E402
    DynamicConstructionPlanner,
    SearchBudget,
    _apply_candidate_step,
    _collect_typed_views,
    _compute_heuristic,
    _generate_candidates,
)
from app.simulation.construction.prerequisites import compute_dependency_aware_heuristic  # noqa: E402
from app.simulation.construction.state import make_initial_search_state  # noqa: E402
from app.simulation.geometry import metric as M  # noqa: E402
import build_agci_benchmark_corpus as BG  # noqa: E402
import build_multistep_hard_dataset as DS  # noqa: E402
import evaluate_phase_f_model2_adoption as PF  # noqa: E402
import run_adaptive_cycle0_repro_and_option_b as C0  # noqa: E402
import run_agci_cycle1_symbolic_and_quality as C1  # noqa: E402
import train_and_ablate_multistep_policy as TR  # noqa: E402

assert str(Path(P.__file__).resolve()).startswith(str(REPO_ROOT)), f"Wrong worktree import: {P.__file__}"

RUN_DIR = resolve_script_out_dir(f"advanced-geometric-construction-intelligence", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
TMP_ROOT = Path(r"D:\tmp\axo-session2-advanced-construction")
CKPT_DIR = TMP_ROOT / "checkpoints"
DS_OUT = TMP_ROOT / "datasets/agci_train_dev_v4_counterfactual.json"
MS_DEV_CF_PATH = Path(r"D:\tmp\axo-session2-ms-intel\datasets\ms_dev_counterfactual.json")


def _mine_cands_with_prereq(cur: Any, fr: Any, goals: tuple[GoalSpec, ...]) -> tuple[list[GoalSpec], list[dict[str, Any]]]:
    tv = _collect_typed_views(cur)
    pts, lns, pls, segs, secs, sols = tv
    sph_ = {oid: o.exact_value for oid, o in cur.objects.items() if o.object_kind == "sphere3"}
    cir_ = {oid: o.exact_value for oid, o in cur.objects.items() if o.object_kind == "circle3"}
    cs_ = {oid: o.exact_value for oid, o in cur.objects.items() if o.object_kind == "curved_solid3"}
    csec_ = {oid: o.exact_value for oid, o in cur.objects.items() if o.object_kind == "curved_section3"}
    rels = set(cur.relations)
    ktid = {k: list(v) for k, v in cur.key_to_ids.items()}
    unmet = [
        gs
        for gs in goals
        if evaluate_goal_if_witnessed(
            gs,
            points_by_id=pts,
            lines_by_id=lns,
            planes_by_id=pls,
            segments_by_id=segs,
            sections_by_id=secs,
            solids_by_id=sols,
            spheres_by_id=sph_,
            circles_by_id=cir_,
            curved_solids_by_id=cs_,
            curved_sections_by_id=csec_,
            relations=rels,
            key_to_ids=ktid,
            chart_metric=fr.chart_metric,
            label_aliases=cur.label_aliases,
        )
        is None
    ]
    if not unmet:
        return [], []
    seen_ck: set[str] = set()
    cands: list[dict[str, Any]] = []
    for ag in unmet:
        ag_list = _generate_candidates(cur, fr, ag, mode="v2", typed_views=tv, enable_advanced_compositions=True)
        for cand in ag_list:
            ck = f"{cand['operator_id']}:{sorted(cand['inputs'].items())}:{cand.get('pending_id')}"
            if ck not in seen_ck:
                seen_ck.add(ck)
                c = dict(cand)
                c.setdefault("goal_kind", ag.goal_kind)
                cands.append(c)
    return unmet, cands


def _rollout_prereq(cur: Any, child: Any, fr: Any, goals: tuple[GoalSpec, ...], *, max_expansions: int = 44, max_cand_ops: int = 150, max_depth: int = 8) -> dict[str, Any]:
    t0 = time.perf_counter()
    ctr = itertools.count(1)
    fq: list[tuple[float, int, Any]] = [(float(child.cost) + compute_dependency_aware_heuristic(child, goals), next(ctr), child)]
    vis = {child.canonical_state_signature()}
    exp = cand_evals = 0
    hit_budget = False
    while fq and exp < max_expansions and cand_evals < max_cand_ops:
        _, _, st = heapq.heappop(fq)
        exp += 1
        tv = _collect_typed_views(st)
        pts, lns, pls, segs, secs, sols = tv
        sph_ = {oid: o.exact_value for oid, o in st.objects.items() if o.object_kind == "sphere3"}
        cir_ = {oid: o.exact_value for oid, o in st.objects.items() if o.object_kind == "circle3"}
        cs_ = {oid: o.exact_value for oid, o in st.objects.items() if o.object_kind == "curved_solid3"}
        csec_ = {oid: o.exact_value for oid, o in st.objects.items() if o.object_kind == "curved_section3"}
        rels = set(st.relations)
        ktid = {k: list(v) for k, v in st.key_to_ids.items()}
        solved_evals = []
        for gs in goals:
            ev = evaluate_goal_if_witnessed(
                gs,
                points_by_id=pts,
                lines_by_id=lns,
                planes_by_id=pls,
                segments_by_id=segs,
                sections_by_id=secs,
                solids_by_id=sols,
                spheres_by_id=sph_,
                circles_by_id=cir_,
                curved_solids_by_id=cs_,
                curved_sections_by_id=csec_,
                relations=rels,
                key_to_ids=ktid,
                chart_metric=fr.chart_metric,
                label_aliases=st.label_aliases,
            )
            if ev is None:
                solved_evals = []
                break
            solved_evals.append(ev)
        if solved_evals:
            rem_ops = int(st.depth - cur.depth)
            rem_aux = int(st.aux_count - cur.aux_count)
            return {
                "solved": True,
                "hit_budget": False,
                "outcome_raw": "SOLVED",
                "math_cost": {
                    "rem_ops": rem_ops,
                    "total_ops": int(st.depth),
                    "aux_count": int(st.aux_count),
                    "rem_aux_delta": rem_aux,
                    "goals_completed": len(goals),
                    "shared_aux_reuse": 0,
                },
                "search_cost": {
                    "rem_expansions": exp,
                    "rem_cand_evals": cand_evals,
                    "rem_wall_ms": round((time.perf_counter() - t0) * 1000.0, 3),
                },
                "pedagogical_proxy": {"premise_reuse_count": 0, "aux_necessity_ratio": 1.0},
                "verified_answer": str(solved_evals[0].get("answer") or ""),
            }
        if st.depth >= max_depth:
            hit_budget = True
            continue
        _, sub_cs = _mine_cands_with_prereq(st, fr, goals)
        for s_i, sc in enumerate(sub_cs[:10]):
            if cand_evals >= max_cand_ops:
                hit_budget = True
                break
            cand_evals += 1
            try:
                nx = _apply_candidate_step(
                    st,
                    fr,
                    operator_id=sc["operator_id"],
                    input_id_map=sc["inputs"],
                    output_label_overrides=sc.get("overrides"),
                    params=sc.get("params"),
                    pending_resolved_id=sc.get("pending_id"),
                    origin=sc.get("origin", "AUXILIARY_CONSTRUCTION"),
                    learner_hint="",
                    step_seq=s_i + 1,
                )
            except Exception:
                nx = None
            if nx is not None:
                ns = nx.canonical_state_signature()
                if ns not in vis:
                    vis.add(ns)
                    heapq.heappush(fq, (float(nx.cost) + compute_dependency_aware_heuristic(nx, goals), next(ctr), nx))
    is_ex = hit_budget or exp >= max_expansions or cand_evals >= max_cand_ops or bool(fq)
    return {
        "solved": False,
        "hit_budget": is_ex,
        "outcome_raw": "BUDGET_EXHAUSTED_CONTINUATION" if is_ex else "PROVEN_DEAD_END",
        "math_cost": None,
        "search_cost": {"rem_expansions": exp, "rem_cand_evals": cand_evals, "rem_wall_ms": round((time.perf_counter() - t0) * 1000.0, 3)},
        "pedagogical_proxy": None,
        "verified_answer": None,
    }


def _collect_counterfactual_groups_agci(specs: list[dict[str, Any]], split_name: str, *, max_states_per_case: int = 2) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    groups: list[dict[str, Any]] = []
    outcome_counts: collections.Counter[str] = collections.Counter()
    pair_counts: collections.Counter[str] = collections.Counter()
    m0_suboptimal = 0
    m0_optimal = 0

    for sp in specs:
        it = BG.hydrate_agci_spec(sp)
        fr, goals = it["frame"], it["goal_specs"]
        init_st = make_initial_search_state(fr)
        q: collections.deque[tuple[Any, list[dict[str, Any]]]] = collections.deque([(init_st, [])])
        visited = {init_st.canonical_state_signature()}
        expanded = 0
        while q and expanded < max_states_per_case:
            cur, action_path = q.popleft()
            if cur.depth > 5:
                continue
            unmet, cands = _mine_cands_with_prereq(cur, fr, goals)
            if not cands:
                continue
            if len(cands) == 1:
                try:
                    nx1 = _apply_candidate_step(
                        cur, fr, operator_id=cands[0]["operator_id"], input_id_map=cands[0]["inputs"],
                        output_label_overrides=cands[0].get("overrides"), params=cands[0].get("params"),
                        pending_resolved_id=cands[0].get("pending_id"), origin=cands[0].get("origin", "AUXILIARY_CONSTRUCTION"),
                        learner_hint="", step_seq=1,
                    )
                except Exception:
                    nx1 = None
                if nx1 is not None and nx1.canonical_state_signature() not in visited and nx1.depth <= 4:
                    visited.add(nx1.canonical_state_signature())
                    q.append((nx1, [*action_path, {"operator_id": cands[0]["operator_id"], "inputs": dict(cands[0]["inputs"]), "params": dict(cands[0].get("params") or {}), "pending_id": cands[0].get("pending_id"), "origin": cands[0].get("origin", "AUXILIARY_CONSTRUCTION")}]))
                continue

            expanded += 1
            h_cur = compute_dependency_aware_heuristic(cur, goals)
            feats_v4 = P.candidate_features_v4_batch(cur, fr.chart_metric, goals, unmet, cands, state_heuristic=h_cur)
            cur_sig = cur.canonical_state_signature()
            cand_recs: list[dict[str, Any]] = []
            valid_next: list[tuple[int, str, Any, dict[str, Any]]] = []

            for idx_c, (cand, fv) in enumerate(zip(cands, feats_v4)):
                if idx_c >= 8:
                    cand_recs.append({
                        "action_id": P.action_id(cand), "operator_id": cand["operator_id"], "input_slots": dict(cand["inputs"]),
                        "goal_kind": cand.get("goal_kind"), "features_v4": fv, "features_v3": fv[: P.V3_FEATURE_DIM],
                        "outcome_class": "VALID_UNEXPLORED", "scalar_obj": None, "cost_to_go": None, "search_cost": None,
                    })
                    continue
                try:
                    nxt = _apply_candidate_step(
                        cur, fr, operator_id=cand["operator_id"], input_id_map=cand["inputs"],
                        output_label_overrides=cand.get("overrides"), params=cand.get("params"),
                        pending_resolved_id=cand.get("pending_id"), origin=cand.get("origin", "AUXILIARY_CONSTRUCTION"),
                        learner_hint="", step_seq=idx_c + 1,
                    )
                except Exception:
                    nxt = None
                if nxt is None:
                    cand_recs.append({
                        "action_id": P.action_id(cand), "operator_id": cand["operator_id"], "input_slots": dict(cand["inputs"]),
                        "goal_kind": cand.get("goal_kind"), "features_v4": fv, "features_v3": fv[: P.V3_FEATURE_DIM],
                        "outcome_class": "REJECTED_INVALID", "scalar_obj": None, "cost_to_go": None, "search_cost": None,
                    })
                    continue
                nsig = nxt.canonical_state_signature()
                if nsig == cur_sig:
                    cand_recs.append({
                        "action_id": P.action_id(cand), "operator_id": cand["operator_id"], "input_slots": dict(cand["inputs"]),
                        "goal_kind": cand.get("goal_kind"), "features_v4": fv, "features_v3": fv[: P.V3_FEATURE_DIM],
                        "outcome_class": "PROVEN_DEAD_END", "scalar_obj": None, "cost_to_go": None,
                        "search_cost": {"rem_expansions": 0, "rem_cand_evals": 0, "rem_wall_ms": 0.0},
                    })
                    continue
                step_spec = {"operator_id": cand["operator_id"], "inputs": dict(cand["inputs"]), "params": dict(cand.get("params") or {}), "pending_id": cand.get("pending_id"), "origin": cand.get("origin", "AUXILIARY_CONSTRUCTION")}
                if nsig not in visited and nxt.depth <= 4:
                    valid_next.append((idx_c, nsig, nxt, step_spec))
                roll = _rollout_prereq(cur, nxt, fr, goals)
                if roll["solved"]:
                    obj_val = DS._scalar_objective(roll["math_cost"], roll["search_cost"], "math_cost_primary")
                    cand_recs.append({
                        "action_id": P.action_id(cand), "operator_id": cand["operator_id"], "input_slots": dict(cand["inputs"]),
                        "goal_kind": cand.get("goal_kind"), "features_v4": fv, "features_v3": fv[: P.V3_FEATURE_DIM],
                        "outcome_class": "SOLVED_PENDING_REL", "scalar_obj": round(obj_val, 6),
                        "cost_to_go": roll["math_cost"]["rem_ops"], "search_cost": roll["search_cost"],
                    })
                else:
                    cand_recs.append({
                        "action_id": P.action_id(cand), "operator_id": cand["operator_id"], "input_slots": dict(cand["inputs"]),
                        "goal_kind": cand.get("goal_kind"), "features_v4": fv, "features_v3": fv[: P.V3_FEATURE_DIM],
                        "outcome_class": roll["outcome_raw"], "scalar_obj": None, "cost_to_go": None, "search_cost": roll["search_cost"],
                    })

            enq = 0
            seen_op_q: set[str] = set()
            for _, nsig, nxt, sspec in valid_next:
                if sspec["operator_id"] in seen_op_q and enq >= 1:
                    continue
                visited.add(nsig)
                q.append((nxt, [*action_path, sspec]))
                seen_op_q.add(sspec["operator_id"])
                enq += 1
                if enq >= 2:
                    break

            solved_recs = [c for c in cand_recs if c["outcome_class"] == "SOLVED_PENDING_REL"]
            if solved_recs:
                best_obj = min(c["scalar_obj"] for c in solved_recs)
                for c in solved_recs:
                    c["outcome_class"] = "VERIFIED_PREFERRED_ACTION" if abs(c["scalar_obj"] - best_obj) <= 1e-6 else "VERIFIED_VALID_SUBOPTIMAL"

            for c in cand_recs:
                outcome_counts[c["outcome_class"]] += 1

            prefs = [i for i, c in enumerate(cand_recs) if c["outcome_class"] == "VERIFIED_PREFERRED_ACTION"]
            pairs: list[dict[str, Any]] = []
            for pi in prefs:
                p_exp = int((cand_recs[pi].get("search_cost") or {}).get("rem_expansions") or 0)
                p_obj = float(cand_recs[pi]["scalar_obj"])
                for ni, nc in enumerate(cand_recs):
                    if ni == pi:
                        continue
                    oc = nc["outcome_class"]
                    if oc == "VERIFIED_VALID_SUBOPTIMAL":
                        pairs.append({"pref_idx": pi, "other_idx": ni, "pair_evidence_kind": "VERIFIED_COST_DOMINANCE", "margin_obj": round(float(nc["scalar_obj"]) - p_obj, 4)})
                        pair_counts["VERIFIED_COST_DOMINANCE"] += 1
                    elif oc in ("REJECTED_INVALID", "PROVEN_DEAD_END"):
                        pairs.append({"pref_idx": pi, "other_idx": ni, "pair_evidence_kind": f"VERIFIED_VS_{oc}", "margin_obj": 2.0})
                        pair_counts[f"VERIFIED_VS_{oc}"] += 1
                    elif oc == "BUDGET_EXHAUSTED_CONTINUATION" and p_exp <= 11:
                        pairs.append({"pref_idx": pi, "other_idx": ni, "pair_evidence_kind": "CENSORED_EFFORT_BOUND_DOMINANCE", "margin_obj": 1.2})
                        pair_counts["CENSORED_EFFORT_BOUND_DOMINANCE"] += 1

            if len(cand_recs) >= 2 and prefs and pairs:
                m0_ok = cand_recs[0]["outcome_class"] == "VERIFIED_PREFERRED_ACTION"
                if m0_ok:
                    m0_optimal += 1
                else:
                    m0_suboptimal += 1
                groups.append({
                    "problem_id": sp["problem_id"],
                    "structural_family": sp.get("family", split_name),
                    "state_sig": cur_sig,
                    "depth": cur.depth,
                    "data_split": split_name,
                    "m0_first_is_preferred": m0_ok,
                    "candidates": cand_recs,
                    "preference_pairs": pairs,
                })

    return groups, {
        "split": split_name,
        "groups": len(groups),
        "m0_optimal": m0_optimal,
        "m0_suboptimal": m0_suboptimal,
        "outcome_counts": dict(outcome_counts),
        "pair_counts": dict(pair_counts),
    }


def _reextract_ms_dev_v4(ms_splits: dict[str, Any], ms_cf_doc: dict[str, Any]) -> list[dict[str, Any]]:
    prob_by_id = {p["problem_id"]: p for p in ms_splits["ms_dev"]}
    groups_out: list[dict[str, Any]] = []
    for grp in ms_cf_doc["groups"]:
        prob = prob_by_id[grp["problem_id"]]
        fr, gs, cur = TR._reconstruct_state_for_group(prob, grp)
        with M.using(fr.chart_metric):
            unmet, cands = DS._mine_state_cands(cur, fr, gs)
            h = _compute_heuristic(cur, gs)
            feats_v4 = P.candidate_features_v4_batch(cur, fr.chart_metric, gs, unmet, cands, state_heuristic=h)
        if len(feats_v4) != len(grp["candidates"]):
            continue
        c_out = []
        for c_rec, fv4 in zip(grp["candidates"], feats_v4):
            c_out.append({**c_rec, "features_v4": fv4, "features_v3": fv4[: P.V3_FEATURE_DIM]})
        groups_out.append({**grp, "candidates": c_out})
    return groups_out


def _rename_state_and_cands(sp: dict[str, Any], cands: list[dict[str, Any]], fr: Any, goals: tuple[GoalSpec, ...]) -> tuple[Any, Any, tuple[GoalSpec, ...], list[dict[str, Any]]] | None:
    if sp.get("spec_kind") not in ("custom_frame", "agci_custom"):
        return None
    pool = ["Z1", "Z2", "Z3", "Z4", "Z5", "Z6", "Z7", "Z8", "Z9", "Y1", "Y2", "Y3"]
    cf = copy.deepcopy(sp["custom_frame"])
    old_pts = sorted(cf["coords"].keys())
    if len(old_pts) > len(pool):
        return None
    vmap = {old: pool[i] for i, old in enumerate(old_pts)}
    for oid in list(fr.planes.keys()) + list(fr.lines.keys()):
        vmap[oid] = oid
    sp_ren = copy.deepcopy(sp)
    cf["coords"] = {vmap[k]: v for k, v in cf["coords"].items()}
    ss = cf["solid_spec"]
    if ss.get("apex") in vmap:
        ss["apex"] = vmap[ss["apex"]]
    if ss.get("base_vertices"):
        ss["base_vertices"] = [vmap[x] for x in ss["base_vertices"]]
    if ss.get("top_vertices"):
        ss["top_vertices"] = [vmap[x] for x in ss["top_vertices"]]
    if cf.get("pending"):
        for pd in cf["pending"]:
            if pd.get("output_label"):
                vmap[pd["output_label"]] = f"M_{pd['output_label']}"
                pd["output_label"] = vmap[pd["output_label"]]
            pd["input_refs"] = {
                rk: ([vmap.get(x, x) for x in rv] if isinstance(rv, list) else vmap.get(rv, rv))
                for rk, rv in (pd.get("input_refs") or {}).items()
            }
    new_goals = []
    for g in sp["goal_specs"]:
        g2 = copy.deepcopy(g)
        g2["operands"] = {
            ok: ([vmap.get(x, x) for x in ov] if isinstance(ov, list) else vmap.get(ov, ov))
            for ok, ov in g2["operands"].items()
        }
        new_goals.append(g2)
    sp_ren["custom_frame"] = cf
    sp_ren["goal_specs"] = new_goals
    it_r = BG.hydrate_agci_spec(sp_ren)
    fr_r, gs_r = it_r["frame"], it_r["goal_specs"]
    st_r = make_initial_search_state(fr_r)
    # Match generated line/plane object IDs by exact coordinate/canonical keys if needed
    pk_map = {o.canonical_geom_key: oid for oid, o in st_r.objects.items()}
    st_0 = make_initial_search_state(fr)
    obj_id_map = dict(vmap)
    for oid0, o0 in st_0.objects.items():
        if o0.object_kind in ("line3", "plane3", "segment3") and o0.canonical_geom_key in pk_map:
            obj_id_map[oid0] = pk_map[o0.canonical_geom_key]
    cands_r = [
        {
            **c,
            "inputs": {k: ([obj_id_map.get(x, x) for x in v] if isinstance(v, list) else obj_id_map.get(v, v)) for k, v in c["inputs"].items()},
        }
        for c in cands
    ]
    return fr_r, st_r, gs_r, cands_r


def _run_f5_invariance_audit(train_specs: list[dict[str, Any]], dev_specs: list[dict[str, Any]]) -> dict[str, Any]:
    manifest = P.build_v4_feature_manifest()
    leak_violations = [m["name"] for m in manifest if not m.get("available_pre_execution")]
    label_violations = [m["name"] for m in manifest if not m.get("vertex_label_invariant")]

    pool = [sp for sp in (train_specs + dev_specs) if sp.get("spec_kind") in ("custom_frame", "agci_custom")]
    checked = 0
    max_rename_diff = 0.0
    max_scale_diff = 0.0
    max_perm_diff = 0.0
    max_fast_diff = 0.0

    # Dummy fixed V4 weights for fast-linear vs batch scoring parity test
    w_rand = [0.05 * ((i % 9) - 4) for i in range(P.V4_FEATURE_DIM)]
    art_v4 = {
        "schema_version": P.POLICY_ARTIFACT_SCHEMA,
        "model_id": "v4-parity-probe",
        "model_version": "0.0",
        "feature_schema": P.POLICY_FEATURE_SCHEMA_V4,
        "feature_names": list(P.V4_FEATURE_NAMES),
        "operator_contract": P.operator_contract_hash_v2(),
        "architecture": {"hidden": 0},
        "normalization": {"mean": [0.1] * P.V4_FEATURE_DIM, "std": [1.2] * P.V4_FEATURE_DIM},
        "weights": {"b": 0.1, "w": w_rand},
    }
    art_v4["weights_sha256"] = P.weights_payload_sha256(art_v4)
    pol_probe = P.ConstructionPolicy(artifact=art_v4, file_sha256=art_v4["weights_sha256"])

    for sp in pool:
        if checked >= 18:
            break
        it0 = BG.hydrate_agci_spec(sp)
        fr0, gs0 = it0["frame"], it0["goal_specs"]
        st0 = make_initial_search_state(fr0)
        unmet0, cands0 = _mine_cands_with_prereq(st0, fr0, gs0)
        if len(cands0) < 2:
            continue
        h0 = compute_dependency_aware_heuristic(st0, gs0)
        f0 = P.candidate_features_v4_batch(st0, fr0.chart_metric, gs0, unmet0, cands0, state_heuristic=h0)

        # Fast parity
        bs = pol_probe.score(f0)
        fs = pol_probe.score_candidates_fast(st0, fr0.chart_metric, gs0, unmet0, cands0, state_heuristic=h0)
        max_fast_diff = max(max_fast_diff, max(abs(a - b) for a, b in zip(bs, fs)))

        # Permutation
        perm_idx = list(reversed(range(len(cands0))))
        fp = P.candidate_features_v4_batch(st0, fr0.chart_metric, gs0, unmet0, [cands0[i] for i in perm_idx], state_heuristic=h0)
        for pi, oi in enumerate(perm_idx):
            max_perm_diff = max(max_perm_diff, max(abs(a - b) for a, b in zip(fp[pi], f0[oi])))

        # Scale k=3
        sp_sc = C1._scale_custom_frame_spec(sp, k=3)
        it_sc = BG.hydrate_agci_spec(sp_sc)
        fr_sc, gs_sc = it_sc["frame"], it_sc["goal_specs"]
        st_sc = make_initial_search_state(fr_sc)
        unmet_sc, _ = _mine_cands_with_prereq(st_sc, fr_sc, gs_sc)
        h_sc = compute_dependency_aware_heuristic(st_sc, gs_sc)
        f_sc = P.candidate_features_v4_batch(st_sc, fr_sc.chart_metric, gs_sc, unmet_sc, cands0, state_heuristic=h_sc)
        max_scale_diff = max(max_scale_diff, max(abs(a - b) for r0, rsc in zip(f0, f_sc) for a, b in zip(r0, rsc)))

        # Vertex rename
        ren_res = _rename_state_and_cands(sp, cands0, fr0, gs0)
        if ren_res is not None:
            fr_r, st_r, gs_r, cands_r = ren_res
            unmet_r, _ = _mine_cands_with_prereq(st_r, fr_r, gs_r)
            h_r = compute_dependency_aware_heuristic(st_r, gs_r)
            f_r = P.candidate_features_v4_batch(st_r, fr_r.chart_metric, gs_r, unmet_r, cands_r, state_heuristic=h_r)
            max_rename_diff = max(max_rename_diff, max(abs(a - b) for r0, rr in zip(f0, f_r) for a, b in zip(r0, rr)))

        checked += 1

    return {
        "schema_version": "agci-feature-invariance-audit/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "held_out_eval_untouched": True,
        "v4_feature_dim": P.V4_FEATURE_DIM,
        "v4_relational_dim": len(P.V4_RELATIONAL_FEATURE_NAMES),
        "manifest_count": len(manifest),
        "pre_execution_leak_count": len(leak_violations),
        "vertex_label_violation_count": len(label_violations),
        "states_audited": checked,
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
            and max_fast_diff <= 1e-12
            and checked >= 12
        ),
    }


def _make_pairs_by_key(groups: list[dict[str, Any]], *, feat_key: str, mode: str, seed: int) -> tuple[list[tuple[list[float], list[float], float]], list[tuple[list[float], float, bool]]]:
    pairs: list[tuple[list[float], list[float], float]] = []
    vals: list[tuple[list[float], float, bool]] = []
    for g in groups:
        cs = g["candidates"]
        if mode != "value_only":
            for pr in g.get("preference_pairs") or ():
                pi, oi = pr["pref_idx"], pr["other_idx"]
                kind = pr.get("pair_evidence_kind", "VERIFIED_COST_DOMINANCE")
                margin = float(pr.get("margin_obj") or 1.0)
                wt = 1.5 if "PROVEN_DEAD_END" in kind or "REJECTED" in kind else (0.75 if "CENSORED" in kind else min(2.0, 0.75 + 0.35 * max(0.0, margin)))
                pairs.append((cs[pi][feat_key], cs[oi][feat_key], wt))
        if mode in ("composite", "value_only"):
            best_obj = min((float(c["scalar_obj"]) for c in cs if c.get("scalar_obj") is not None), default=1.0)
            for c in cs:
                if c.get("scalar_obj") is not None:
                    util = -math.log1p(max(0.0, float(c["scalar_obj"]) - best_obj))
                    vals.append((c[feat_key], util, False))
                elif c["outcome_class"] == "BUDGET_EXHAUSTED_CONTINUATION":
                    vals.append((c[feat_key], -math.log1p(1.0), True))
    rng = random.Random(seed)
    rng.shuffle(pairs)
    rng.shuffle(vals)
    return pairs, vals


def _train_model(
    *,
    tag: str,
    raw_vecs: list[list[float]],
    cols: list[int],
    schema_name: str,
    full_names: tuple[str, ...],
    pairs: list[tuple[list[float], list[float], float]],
    val_targets: list[tuple[list[float], float, bool]],
    value_weight: float = 0.0,
    hidden: int = 0,
    lr: float = 0.035,
    epochs: int = 36,
    seed: int = 20261224,
) -> P.ConstructionPolicy:
    mean, std = TR._fit_norm(raw_vecs, cols)
    d = len(cols)
    rng = random.Random(seed)
    norm_pairs = [(TR._norm_vec(xp, cols, mean, std), TR._norm_vec(xo, cols, mean, std), wt) for xp, xo, wt in pairs]
    norm_vals = [(TR._norm_vec(xv, cols, mean, std), y, cens) for xv, y, cens in val_targets]

    if hidden == 0:
        w = [0.0] * d
        b = 0.0
        mw, vw = [0.0] * d, [0.0] * d
        mb = vb = 0.0
        t_step = 0
        b1, b2, eps = 0.9, 0.999, 1e-8
        l2 = 1e-3
        for _ep in range(epochs):
            if norm_pairs:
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
            if value_weight > 0.0 and norm_vals:
                idv = list(range(len(norm_vals)))
                rng.shuffle(idv)
                for vi in idv:
                    xv, yt, cens = norm_vals[vi]
                    err = (b + sum(w[j] * xv[j] for j in range(d))) - yt
                    if cens and err <= 0.0:
                        continue
                    t_step += 1
                    c1, c2 = 1.0 - b1**t_step, 1.0 - b2**t_step
                    gb = value_weight * err
                    mb = b1 * mb + (1.0 - b1) * gb
                    vb = b2 * vb + (1.0 - b2) * (gb * gb)
                    b -= lr * (mb / c1) / (math.sqrt(vb / c2) + eps)
                    for j in range(d):
                        gj = value_weight * err * xv[j] + l2 * w[j]
                        mw[j] = b1 * mw[j] + (1.0 - b1) * gj
                        vw[j] = b2 * vw[j] + (1.0 - b2) * (gj * gj)
                        w[j] -= lr * (mw[j] / c1) / (math.sqrt(vw[j] / c2) + eps)
        weights_dict = {"b": b, "w": w}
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

        for _ep in range(epochs):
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

    art = {
        "schema_version": P.POLICY_ARTIFACT_SCHEMA,
        "model_id": f"axo-agci-{tag}",
        "model_version": "c2",
        "feature_schema": schema_name,
        "feature_names": [full_names[c] for c in cols],
        "operator_contract": P.operator_contract_hash_v2(),
        "architecture": {"hidden": hidden},
        "normalization": {"mean": mean, "std": std},
        "weights": weights_dict,
    }
    art["weights_sha256"] = P.weights_payload_sha256(art)
    P.validate_policy_artifact(art)
    out_p = CKPT_DIR / f"{tag}.json"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    raw_bytes = (json.dumps(art, indent=2) + "\n").encode("utf-8")
    out_p.write_bytes(raw_bytes)
    file_sha = hashlib.sha256(raw_bytes).hexdigest()
    return P.load_policy_artifact(out_p, expected_sha256=file_sha)


def _score_groups_key(pol: P.ConstructionPolicy | None, groups: list[dict[str, Any]], cols: list[int], *, feat_key: str) -> dict[str, Any]:
    top1 = m0_sub_h = m0_sub_t = p_ok = p_tot = 0
    mrr_s = 0.0
    for g in groups:
        cs = g["candidates"]
        if pol is None:
            scores = [-float(i) for i in range(len(cs))]
        else:
            scores = pol.score([[float(c[feat_key][k]) for k in cols] for c in cs])
        ranked = sorted(range(len(cs)), key=lambda i: (-scores[i], i))
        pset = {i for i, c in enumerate(cs) if c["outcome_class"] == "VERIFIED_PREFERRED_ACTION"}
        if ranked[0] in pset:
            top1 += 1
        if not g.get("m0_first_is_preferred", True):
            m0_sub_t += 1
            if ranked[0] in pset:
                m0_sub_h += 1
        for rk, ci in enumerate(ranked, 1):
            if ci in pset:
                mrr_s += 1.0 / rk
                break
        for pr in g.get("preference_pairs") or ():
            p_tot += 1
            if scores[pr["pref_idx"]] > scores[pr["other_idx"]]:
                p_ok += 1
    n = max(1, len(groups))
    return {
        "groups": len(groups),
        "top1": round(top1 / n, 4),
        "m0_sub_groups": m0_sub_t,
        "m0_sub_top1": round(m0_sub_h / max(1, m0_sub_t), 4),
        "pair_acc": round(p_ok / max(1, p_tot), 4),
        "mrr": round(mrr_s / n, 4),
    }


def main() -> int:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    CKPT_DIR.mkdir(parents=True, exist_ok=True)

    splits_payload = json.loads(BG.SPLITS_OUT.read_text(encoding="utf-8"))
    # Strict anti-leakage boundary: touch ONLY agci_train and agci_dev; NEVER read any agci_eval_* split!
    train_specs = list(splits_payload["agci_train"])
    dev_specs = list(splits_payload["agci_dev"])
    del splits_payload

    ms_splits = json.loads(C0.MS_SPLITS_PATH.read_text(encoding="utf-8"))
    ms_cf_doc = json.loads(MS_DEV_CF_PATH.read_text(encoding="utf-8"))
    ad_splits = json.loads(BG.AD_SPLITS_PATH.read_text(encoding="utf-8"))

    # 1. F5 Invariance & Pre-Execution Leakage Audit
    f5_audit = _run_f5_invariance_audit(train_specs, dev_specs)
    assert f5_audit["f5_all_invariances_passed"], f"F5 audit failed: {f5_audit}"

    # 2. Collect verified counterfactual rollouts on agci_train & agci_dev + re-extract V4 on ms_dev
    train_groups, tr_summary = _collect_counterfactual_groups_agci(train_specs, "agci_train")
    dev_groups, dev_summary = _collect_counterfactual_groups_agci(dev_specs, "agci_dev")
    ms_dev_groups = _reextract_ms_dev_v4(ms_splits, ms_cf_doc)

    # Collision audit across V3 (141d), V4_RELATIONAL (88d), and V4_FULL (151d)
    cols_v3 = list(range(P.V3_FEATURE_DIM))
    cols_v4_rel = [P.V4_FEATURE_INDEX[n] for n in P.V4_RELATIONAL_FEATURE_NAMES]
    cols_v4_full = list(range(P.V4_FEATURE_DIM))

    s2p_f3_groups = [g for g in ms_dev_groups if "F3_regular_tri_prism" in str(g.get("structural_family", ""))]
    col_audit = {
        "agci_train": {
            "V3_141d": TR._collision_audit(train_groups, cols_v3, feat_key="features_v3"),
            "V4_RELATIONAL_88d": TR._collision_audit(train_groups, cols_v4_rel, feat_key="features_v4"),
            "V4_FULL_151d": TR._collision_audit(train_groups, cols_v4_full, feat_key="features_v4"),
        },
        "agci_dev": {
            "V3_141d": TR._collision_audit(dev_groups, cols_v3, feat_key="features_v3"),
            "V4_RELATIONAL_88d": TR._collision_audit(dev_groups, cols_v4_rel, feat_key="features_v4"),
            "V4_FULL_151d": TR._collision_audit(dev_groups, cols_v4_full, feat_key="features_v4"),
        },
        "ms_dev_f3_regular_tri_prism": {
            "V3_141d": TR._collision_audit(s2p_f3_groups, cols_v3, feat_key="features_v3") if s2p_f3_groups else {},
            "V4_RELATIONAL_88d": TR._collision_audit(s2p_f3_groups, cols_v4_rel, feat_key="features_v4") if s2p_f3_groups else {},
            "V4_FULL_151d": TR._collision_audit(s2p_f3_groups, cols_v4_full, feat_key="features_v4") if s2p_f3_groups else {},
        },
    }
    f5_audit["collision_resolution_audit"] = col_audit
    (RUN_DIR / "FEATURE_INVARIANCE_AND_LEAKAGE_AUDIT.json").write_text(json.dumps(f5_audit, indent=2) + "\n", encoding="utf-8")

    # Persist collected counterfactual experience dataset (train + dev groups strictly separated)
    DS_OUT.parent.mkdir(parents=True, exist_ok=True)
    DS_OUT.write_text(json.dumps({"train_groups": train_groups, "dev_groups": dev_groups, "train_summary": tr_summary, "dev_summary": dev_summary}, ensure_ascii=False) + "\n", encoding="utf-8")

    # 3. Train 6 Policy Models on (agci_train + ms_dev) ONLY
    train_pool = train_groups + ms_dev_groups
    raw_vecs_v4 = [c["features_v4"] for g in train_pool for c in g["candidates"]]
    pairs_pair, _ = _make_pairs_by_key(train_pool, feat_key="features_v4", mode="pair", seed=20261224)
    pairs_comp, vals_comp = _make_pairs_by_key(train_pool, feat_key="features_v4", mode="composite", seed=20261224)
    _, vals_only = _make_pairs_by_key(train_pool, feat_key="features_v4", mode="value_only", seed=20261224)

    models: dict[str, tuple[P.ConstructionPolicy, list[int], str]] = {
        "V3_full141_linear_pair": (
            _train_model(tag="v3_full141_linear_pair", raw_vecs=raw_vecs_v4, cols=cols_v3, schema_name=P.POLICY_FEATURE_SCHEMA_V3, full_names=P.V3_FEATURE_NAMES, pairs=pairs_pair, val_targets=[]),
            cols_v3,
            "features_v3",
        ),
        "V4_rel88_linear_pair": (
            _train_model(tag="v4_rel88_linear_pair", raw_vecs=raw_vecs_v4, cols=cols_v4_rel, schema_name=P.POLICY_FEATURE_SCHEMA_V4, full_names=P.V4_FEATURE_NAMES, pairs=pairs_pair, val_targets=[]),
            cols_v4_rel,
            "features_v4",
        ),
        "V4_full151_linear_pair": (
            _train_model(tag="v4_full151_linear_pair", raw_vecs=raw_vecs_v4, cols=cols_v4_full, schema_name=P.POLICY_FEATURE_SCHEMA_V4, full_names=P.V4_FEATURE_NAMES, pairs=pairs_pair, val_targets=[]),
            cols_v4_full,
            "features_v4",
        ),
        "V4_full151_linear_value": (
            _train_model(tag="v4_full151_linear_value", raw_vecs=raw_vecs_v4, cols=cols_v4_full, schema_name=P.POLICY_FEATURE_SCHEMA_V4, full_names=P.V4_FEATURE_NAMES, pairs=[], val_targets=vals_only, value_weight=1.0),
            cols_v4_full,
            "features_v4",
        ),
        "V4_full151_linear_composite": (
            _train_model(tag="v4_full151_linear_composite", raw_vecs=raw_vecs_v4, cols=cols_v4_full, schema_name=P.POLICY_FEATURE_SCHEMA_V4, full_names=P.V4_FEATURE_NAMES, pairs=pairs_comp, val_targets=vals_comp, value_weight=0.35),
            cols_v4_full,
            "features_v4",
        ),
        "V4_full151_mlp16_pair": (
            _train_model(tag="v4_full151_mlp16_pair", raw_vecs=raw_vecs_v4, cols=cols_v4_full, schema_name=P.POLICY_FEATURE_SCHEMA_V4, full_names=P.V4_FEATURE_NAMES, pairs=pairs_pair, val_targets=[], hidden=16, lr=0.02),
            cols_v4_full,
            "features_v4",
        ),
    }

    offline_eval: dict[str, Any] = {"M0_list_order": _score_groups_key(None, dev_groups, cols_v4_full, feat_key="features_v4")}
    for name, (pol, cols, fkey) in models.items():
        offline_eval[name] = _score_groups_key(pol, dev_groups, cols, feat_key=fkey)

    # 4. Closed-loop agci_dev search comparison against Improved M0 and Frozen MS-V1 / DomainAware_93d
    planner = DynamicConstructionPlanner(mode="v2")
    agci_dev = [BG.hydrate_agci_spec(sp) for sp in dev_specs]
    pol_v5 = P.load_policy_artifact(C0.V5_PATH, expected_sha256=C0.V5_SHA)
    pol_ms = P.load_policy_artifact(C0.MS_V1_PATH, expected_sha256=C0.MS_V1_SHA)
    pol_arm6 = P.load_policy_artifact(C0._resolve_arm6_path(), expected_sha256=C0.ARM6_SHA)

    ms_no_guard_kw = {**C1._MS_GUIDE_KW, "enforce_trained_domain_guard": False}
    closed_dev: dict[str, Any] = {
        "M0_optimized": C1._summarize(C1._eval_cohort_arm(planner, agci_dev, engine_flags=P.SEARCH_ENGINES["optimized"], verify_l0_l4=True)),
        "M0_optimized_prereq": C1._summarize(C1._eval_cohort_arm(planner, agci_dev, engine_flags=P.SEARCH_ENGINES["optimized-prereq"], verify_l0_l4=True)),
        "M0_optimized_s2_prereq": C1._summarize(C1._eval_cohort_arm(planner, agci_dev, engine_flags=P.SEARCH_ENGINES["optimized-s2-prereq"], verify_l0_l4=True)),
        "Frozen_V5_optimized": C1._summarize(C1._eval_cohort_arm(planner, agci_dev, engine_flags=P.SEARCH_ENGINES["optimized"], policy_obj=pol_v5, guide_kw=C1._V5_GUIDE_KW)),
        "Frozen_MS_V1_prereq": C1._summarize(C1._eval_cohort_arm(planner, agci_dev, engine_flags=P.SEARCH_ENGINES["optimized-prereq"], policy_obj=pol_ms, guide_kw=C1._MS_GUIDE_KW)),
        "Frozen_DomainAware_93d_prereq": C1._summarize(C1._eval_cohort_arm(planner, agci_dev, engine_flags=P.SEARCH_ENGINES["optimized-prereq"], policy_obj=pol_arm6, guide_kw=C1._MS_GUIDE_KW)),
    }
    for name, (pol, _, _) in models.items():
        g_kw = C1._MS_GUIDE_KW if pol.artifact.get("architecture", {}).get("hidden", 0) == 0 else {**C1._MS_GUIDE_KW, "fast_linear_scoring": False}
        closed_dev[f"{name}_prereq"] = C1._summarize(
            C1._eval_cohort_arm(planner, agci_dev, engine_flags=P.SEARCH_ENGINES["optimized-prereq"], policy_obj=pol, guide_kw=g_kw, verify_l0_l4=True)
        )
        # For V4 relational (ID-free), ensure guard doesn't block anything
        if name == "V4_rel88_linear_pair":
            closed_dev[f"{name}_prereq_noguard"] = C1._summarize(
                C1._eval_cohort_arm(planner, agci_dev, engine_flags=P.SEARCH_ENGINES["optimized-prereq"], policy_obj=pol, guide_kw=ms_no_guard_kw, verify_l0_l4=True)
            )

    # Pick best learned Cycle 2 model by agci_dev (solved desc, plans desc, mean_expanded asc, wall_p95 asc)
    cand_names = [k for k in closed_dev if k.startswith(("V3_", "V4_"))]
    best_c2_arm = min(
        cand_names,
        key=lambda k: (
            -closed_dev[k]["positive_solved"],
            -closed_dev[k]["plans_total"],
            closed_dev[k]["mean_expanded"],
            closed_dev[k]["wall_p95_ms"],
        ),
    )
    best_model_key = best_c2_arm.replace("_prereq_noguard", "").replace("_prereq", "")
    best_pol = models[best_model_key][0]
    best_gkw = C1._MS_GUIDE_KW if best_pol.artifact.get("architecture", {}).get("hidden", 0) == 0 else {**C1._MS_GUIDE_KW, "fast_linear_scoring": False}

    # Forgetting checks on best Cycle 2 model
    p75_items = [{**it, "expected_positive": True} for it in PF._load_p75_items()]
    s2_items = [{**it, "expected_positive": bool(it.get("is_positive", True))} for it in PF._load_s2_items()]
    ad_rep = [BG.hydrate_agci_spec(sp) for sp in ad_splits["ad_fresh_representative"]]
    ad_hard = [BG.hydrate_agci_spec(sp) for sp in ad_splits["ad_fresh_hard"]]

    forgetting_controls = {
        "Prospective_75": C1._summarize(C1._eval_cohort_arm(planner, p75_items, engine_flags=P.SEARCH_ENGINES["optimized-prereq"], policy_obj=best_pol, guide_kw=best_gkw, verify_l0_l4=True)),
        "S2_48": C1._summarize(C1._eval_cohort_arm(planner, s2_items, engine_flags=P.SEARCH_ENGINES["optimized-prereq"], policy_obj=best_pol, guide_kw=best_gkw, verify_l0_l4=True)),
        "ad_fresh_representative": C1._summarize(C1._eval_cohort_arm(planner, ad_rep, engine_flags=P.SEARCH_ENGINES["optimized-prereq"], policy_obj=best_pol, guide_kw=best_gkw)),
        "ad_fresh_hard": C1._summarize(C1._eval_cohort_arm(planner, ad_hard, engine_flags=P.SEARCH_ENGINES["optimized-prereq"], policy_obj=best_pol, guide_kw=best_gkw)),
    }

    ablation_doc = {
        "schema_version": "agci-experience-and-ablations/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "held_out_eval_untouched": True,
        "training_splits_used": ["agci_train", "ms_dev"],
        "evaluation_split_used": "agci_dev",
        "collection_summary": {
            "agci_train": tr_summary,
            "agci_dev": dev_summary,
            "ms_dev_groups_reextracted_v4": len(ms_dev_groups),
            "dataset_path": str(DS_OUT),
        },
        "offline_dev_ranking": offline_eval,
        "closed_loop_agci_dev": closed_dev,
        "best_candidate_arm": best_c2_arm,
        "best_candidate_checkpoint_sha256": best_pol.file_sha256,
        "forgetting_controls": forgetting_controls,
    }
    (RUN_DIR / "EXPERIENCE_COLLECTION_AND_ABLATIONS.json").write_text(json.dumps(ablation_doc, indent=2) + "\n", encoding="utf-8")

    # 5. Strict O4/G8 Promotion Gate
    base_m0_pr = closed_dev["M0_optimized_prereq"]
    ref_ms = closed_dev["Frozen_MS_V1_prereq"]
    ref_93d = closed_dev["Frozen_DomainAware_93d_prereq"]
    cand_res = closed_dev[best_c2_arm]

    beats_m0_solve_and_plans = (
        cand_res["positive_solved"] >= base_m0_pr["positive_solved"]
        and cand_res["plans_total"] >= base_m0_pr["plans_total"]
        and cand_res["replay_checked"] == cand_res["replay_pass"]
    )
    reduces_exp_vs_m0_5pct = cand_res["mean_expanded"] <= 0.95 * base_m0_pr["mean_expanded"]
    beats_ms_and_93d = (
        cand_res["positive_solved"] >= max(ref_ms["positive_solved"], ref_93d["positive_solved"])
        and cand_res["mean_expanded"] < min(ref_ms["mean_expanded"], ref_93d["mean_expanded"])
    )
    latency_ok = cand_res["wall_p95_ms"] <= max(base_m0_pr["wall_p95_ms"], ref_ms["wall_p95_ms"]) * 1.15
    zero_forgetting = (
        forgetting_controls["Prospective_75"]["positive_solved"] == 75
        and forgetting_controls["Prospective_75"]["plans_total"] >= 142
        and forgetting_controls["S2_48"]["positive_solved"] == 34
        and forgetting_controls["S2_48"]["negative_refused"] == 14
        and not forgetting_controls["S2_48"]["false_served"]
        and forgetting_controls["ad_fresh_representative"]["positive_solved"] == 90
        and forgetting_controls["ad_fresh_representative"]["negative_refused"] == 10
        and forgetting_controls["ad_fresh_hard"]["positive_solved"] == 42
    )
    promote = bool(beats_m0_solve_and_plans and reduces_exp_vs_m0_5pct and beats_ms_and_93d and latency_ok and zero_forgetting)
    verdict = "PROMOTE_OPT_IN_RESEARCH_PROFILE" if promote else "NO_REPRODUCIBLE_LEARNING_GAIN"

    gate_doc = {
        "schema_version": "agci-policy-v4-promotion-gate/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "held_out_eval_untouched": True,
        "best_candidate": {
            "arm": best_c2_arm,
            "model_key": best_model_key,
            "checkpoint_path": str(CKPT_DIR / f"{best_model_key}.json"),
            "file_sha256": best_pol.file_sha256,
            "metrics_agci_dev": cand_res,
        },
        "baselines_agci_dev": {
            "M0_optimized_prereq": base_m0_pr,
            "Frozen_MS_V1_prereq": ref_ms,
            "Frozen_DomainAware_93d_prereq": ref_93d,
        },
        "gate_checks": {
            "f5_invariances_and_zero_leakage": f5_audit["f5_all_invariances_passed"],
            "beats_m0_solve_and_plans": beats_m0_solve_and_plans,
            "reduces_exp_vs_m0_at_least_5pct": reduces_exp_vs_m0_5pct,
            "strictly_beats_ms_v1_and_93d_mean_exp": beats_ms_and_93d,
            "latency_p95_within_1_15x": latency_ok,
            "zero_forgetting_across_4_controls": zero_forgetting,
        },
        "verdict": verdict,
        "product_defaults_unchanged": {
            "DEFAULT_SEARCH_ENGINE": P.DEFAULT_SEARCH_ENGINE,
            "DEFAULT_MODEL2_POLICY_PROFILE": P.DEFAULT_MODEL2_POLICY_PROFILE,
            "operator_contract_hash_v2": P.operator_contract_hash_v2(),
        },
    }
    (RUN_DIR / "POLICY_V4_PROMOTION_GATE.json").write_text(json.dumps(gate_doc, indent=2) + "\n", encoding="utf-8")

    print("CYCLE 2 COMPLETE:")
    print(f"  F5 invariances passed={f5_audit['f5_all_invariances_passed']} states={f5_audit['states_audited']}")
    print(f"  Counterfactual groups: train={len(train_groups)} dev={len(dev_groups)} ms_dev={len(ms_dev_groups)}")
    for k, v in closed_dev.items():
        print(f"  agci_dev {k}: {v['positive_solved']}/40 ({v['plans_total']}p) mean_exp={v['mean_expanded']} p95={v['wall_p95_ms']}ms")
    print(f"  Promotion Gate Verdict: {verdict} (best={best_c2_arm})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
