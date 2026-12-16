# -*- coding: utf-8 -*-
"""Cycle 1: Phase D V6 Representation/Stage/Invariance Audit & Phase E Confidence-Aware Selective Guidance."""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

import collections
from datetime import datetime, timezone
from fractions import Fraction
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
import run_agci_cycle1_symbolic_and_quality as C1  # noqa: E402
import run_agci_cycle2_representation_and_learning as C2  # noqa: E402
import sgcci_eval_core as SC  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import (  # noqa: E402
    DynamicConstructionPlanner,
    SearchBudget,
    _collect_typed_views,
    _compute_heuristic,
    _generate_candidates,
)
from app.simulation.construction.state import InitialGeometryFrame, make_initial_search_state  # noqa: E402
from app.simulation.geometry import metric as M  # noqa: E402

assert str(Path(P.__file__).resolve()).startswith(str(REPO_ROOT)), f"Wrong worktree import: {P.__file__}"

RUN_DIR = resolve_script_out_dir(f"structural-generalization-confidence-aware-construction-intelligence", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
MANIFESTS_DIR = RUN_DIR / "manifests"
TMP_AMOCL = Path(r"D:\tmp\axo-session2-amocl")
AGCI_SPLITS_PATH = Path(r"D:\tmp\axo-session2-advanced-construction\splits\agci_splits.json")
DCP_FRESH_PATH = Path(r"D:\tmp\axo-session2-deep-compositional\splits\dcp_fresh_eval.json")
AMOCL_FRESH_PATH = TMP_AMOCL / "splits/amocl_fresh_eval.json"


def _transform_frame(frame: InitialGeometryFrame, kind: str, sp: dict[str, Any] | None = None) -> InitialGeometryFrame | None:
    """Apply exact label-preserving rigid/scale transform (translation / 90deg rotation / scale k=3)."""
    import copy
    from dataclasses import replace

    if sp is not None and sp.get("spec_kind") in ("agci_custom", "custom_frame") and "custom_frame" in sp:
        if sp["custom_frame"].get("metric_strs") not in (None, (("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1"))) and kind == "rotate_z90":
            return None
        sp2 = copy.deepcopy(sp)
        new_coords: dict[str, list[str]] = {}
        for pid, xyz in sp2["custom_frame"]["coords"].items():
            x, y, z = Fraction(xyz[0]), Fraction(xyz[1]), Fraction(xyz[2])
            if kind == "translate":
                new_coords[pid] = [str(x + Fraction(7)), str(y - Fraction(11)), str(z + Fraction(5))]
            elif kind == "rotate_z90":
                new_coords[pid] = [str(-y), str(x), str(z)]
            elif kind == "scale_k3":
                new_coords[pid] = [str(x * Fraction(3)), str(y * Fraction(3)), str(z * Fraction(3))]
            else:
                new_coords[pid] = [str(x), str(y), str(z)]
        sp2["custom_frame"]["coords"] = new_coords
        return BG.hydrate_agci_spec(sp2)["frame"]

    if getattr(frame, "given_relations", ()):
        return None

    def _xpt(pt: Any) -> Any:
        if kind == "translate":
            return type(pt)(pt.x + Fraction(7), pt.y - Fraction(11), pt.z + Fraction(5))
        if kind == "rotate_z90":
            return type(pt)(-pt.y, pt.x, pt.z)
        if kind == "scale_k3":
            return type(pt)(pt.x * Fraction(3), pt.y * Fraction(3), pt.z * Fraction(3))
        return pt

    def _xvec(v: Any) -> Any:
        if kind == "rotate_z90":
            return type(v)(-v.y, v.x, v.z)
        if kind == "scale_k3":
            return type(v)(v.x * Fraction(3), v.y * Fraction(3), v.z * Fraction(3))
        return v

    new_pts = {pid: _xpt(pt) for pid, pt in frame.points.items()}
    new_lines = {lid: replace(ln, point=_xpt(ln.point), direction=_xvec(ln.direction)) for lid, ln in getattr(frame, "lines", {}).items()}
    new_planes = {pid: replace(pl, point=_xpt(pl.point), normal=_xvec(pl.normal)) for pid, pl in getattr(frame, "planes", {}).items()}
    new_segs = {sid: replace(sg, point_a=_xpt(sg.point_a), point_b=_xpt(sg.point_b)) for sid, sg in getattr(frame, "segments", {}).items()}
    return replace(frame, points=new_pts, lines=new_lines, planes=new_planes, segments=new_segs)


def _permute_state_and_cands(st: Any, cands: list[dict[str, Any]], goal_specs: tuple[Any, ...]) -> tuple[Any, list[dict[str, Any]], tuple[Any, ...]]:
    """Reverse relation/object/key_to_ids/candidate ordering while preserving last-node identity."""
    from dataclasses import replace

    rev_objs = dict(reversed(list(st.objects.items())))
    rev_rels = frozenset(reversed(sorted(st.relations, key=repr)))
    rev_k2i = {k: tuple(reversed(v)) for k, v in st.key_to_ids.items()} if hasattr(st, "key_to_ids") else {}
    kwargs: dict[str, Any] = {"objects": rev_objs, "relations": rev_rels, "nodes": st.nodes}
    if hasattr(st, "key_to_ids"):
        kwargs["key_to_ids"] = rev_k2i
    st_perm = replace(st, **kwargs)
    cands_perm = [dict(c) for c in reversed(cands)]
    return st_perm, cands_perm, goal_specs


def _rename_state_oid_suffix(st: Any, cands: list[dict[str, Any]], suffix: str = "_oid99") -> tuple[Any, list[dict[str, Any]]]:
    """Perturb raw derived/internal object ID strings consistently across objects, nodes, aliases, and inputs."""
    from dataclasses import replace

    omap = {oid: (oid if o.origin == "GIVEN_OBJECT" else f"{oid}{suffix}") for oid, o in st.objects.items()}
    new_objs = {omap[oid]: replace(o, object_id=omap[oid]) for oid, o in st.objects.items()}
    new_k2i = {k: tuple(omap.get(x, x) for x in v) for k, v in st.key_to_ids.items()}
    new_alias = {k: omap.get(v, v) for k, v in st.label_aliases.items()}
    new_nodes = tuple(
        replace(
            nd,
            object_refs=tuple(omap.get(x, x) for x in nd.object_refs),
            input_object_ids=tuple(omap.get(x, x) for x in nd.input_object_ids),
            output_objects=tuple(omap.get(x, x) for x in nd.output_objects),
        )
        for nd in st.nodes
    )
    kwargs: dict[str, Any] = {
        "objects": new_objs,
        "key_to_ids": new_k2i,
        "label_aliases": new_alias,
        "nodes": new_nodes,
    }
    if hasattr(st, "last_node_by_object"):
        kwargs["last_node_by_object"] = {omap.get(k, k): v for k, v in st.last_node_by_object.items()}
    st_id = replace(st, **kwargs)
    new_cands = []
    for c in cands:
        nc = dict(c)
        nc["inputs"] = {k: (omap.get(v, v) if isinstance(v, str) else v) for k, v in c["inputs"].items()}
        new_cands.append(nc)
    return st_id, new_cands


def _fit_platt_logistic(samples: list[tuple[list[float], int]]) -> tuple[float, float, float, float, float]:
    """Pure Python L2-regularized gradient descent fitting 5-weight Platt probability predictor."""
    w = [0.0, 0.5, 0.2, 0.5, 0.3]
    lr = 0.08
    l2 = 0.01
    if not samples:
        return (0.0, 0.0, 0.0, 0.0, 0.0)
    for _ in range(350):
        grad = [l2 * wi for wi in w]
        for x, y in samples:
            z = max(-20.0, min(20.0, sum(wi * xi for wi, xi in zip(w, x))))
            p = 1.0 / (1.0 + math.exp(-z))
            err = p - float(y)
            for j, xi in enumerate(x):
                grad[j] += err * xi / float(len(samples))
        for j in range(len(w)):
            w[j] -= lr * grad[j]
    return tuple(round(float(x), 6) for x in w)  # type: ignore[return-value]


def _calibration_metrics(probs: list[float], labels: list[int], n_bins: int = 10) -> dict[str, Any]:
    if not probs:
        return {"n": 0, "brier_score": None, "ece_10bin": None, "bins": [], "risk_coverage": []}
    brier = sum((p - float(y)) ** 2 for p, y in zip(probs, labels)) / float(len(probs))
    ece = 0.0
    bins = []
    for bi in range(n_bins):
        lo, hi = bi / float(n_bins), (bi + 1) / float(n_bins)
        idx = [i for i, p in enumerate(probs) if (p >= lo and (p < hi or (bi == n_bins - 1 and p <= 1.0)))]
        if not idx:
            bins.append({"bin": f"[{lo:.1f},{hi:.1f}]", "count": 0, "mean_conf": None, "empirical_rate": None})
            continue
        mp = sum(probs[i] for i in idx) / float(len(idx))
        ey = sum(float(labels[i]) for i in idx) / float(len(idx))
        ece += (len(idx) / float(len(probs))) * abs(mp - ey)
        bins.append({"bin": f"[{lo:.1f},{hi:.1f}]", "count": len(idx), "mean_conf": round(mp, 4), "empirical_rate": round(ey, 4)})
    risk_cov = []
    for cov_target in (1.0, 0.85, 0.70, 0.50):
        ordered = sorted(zip(probs, labels), key=lambda kv: kv[0], reverse=True)
        take = max(1, int(math.ceil(cov_target * len(ordered))))
        sub = ordered[:take]
        risk = 1.0 - (sum(y for _, y in sub) / float(len(sub)))
        risk_cov.append({"coverage_frac": round(take / float(len(ordered)), 3), "threshold_at_cov": round(sub[-1][0], 4), "harm_risk_rate": round(risk, 4)})
    return {"n": len(probs), "brier_score": round(brier, 5), "ece_10bin": round(ece, 5), "bins": bins, "risk_coverage": risk_cov}


def _collect_decision_signals_and_outcomes(
    items: list[tuple[str, dict[str, Any], dict[str, Any]]],
    pol: P.ConstructionPolicy,
    prof: P.ConfidenceSupportProfile,
) -> list[dict[str, Any]]:
    """Pair counterfactual M0 vs Rel98 execution with initial-state pre-decision confidence signals."""
    planner = DynamicConstructionPlanner(mode="v2")
    budget = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-deep-prereq"])
    guide_eval = P.PolicyGuide(policy=pol, **{**C1._MS_GUIDE_KW, "enforce_trained_domain_guard": False})
    records: list[dict[str, Any]] = []

    for sname, it, sp in items:
        if not bool(sp.get("is_positive", not sp.get("expected_negative", False))):
            continue
        fr, gs = it["frame"], it["goal_specs"]
        st = make_initial_search_state(fr)
        typed_views = _collect_typed_views(st)
        cands: list[dict[str, Any]] = []
        seen_ck: set[str] = set()
        pts, _, _ = typed_views[0], typed_views[1], typed_views[2]
        for ag in gs:
            for c in _generate_candidates(st, fr, ag, mode="v2", typed_views=typed_views, enable_advanced_compositions=True):
                ck = f"{c['operator_id']}|{sorted((k, str(v)) for k, v in c['inputs'].items())}"
                if ck not in seen_ck:
                    seen_ck.add(ck)
                    c["goal_kind"] = ag.goal_kind
                    cands.append(c)
        if len(cands) < 2:
            continue
        h0 = _compute_heuristic(st, gs)
        scores = pol.score_candidates_fast(st, fr.chart_metric, gs, list(gs), cands, state_heuristic=h0, stage_ctx={"solutions_found": 0, "max_plans": 3})
        temp = max(1e-6, float(guide_eval.score_temperature))
        s_idx = sorted(range(len(scores)), key=lambda i: float(scores[i]), reverse=True)
        mx = float(scores[s_idx[0]])
        margin_norm = min(1.0, max(0.0, (mx - float(scores[s_idx[1]])) / temp))
        exps = [math.exp(max(-40.0, min(0.0, float(s) - mx))) for s in scores]
        z_sum = max(1e-12, sum(exps))
        probs = [e / z_sum for e in exps]
        entropy = min(1.0, max(0.0, -sum(p * math.log(max(1e-12, p)) for p in probs) / max(1e-12, math.log(float(len(scores))))))
        t1_op, t1_gk = str(cands[s_idx[0]].get("operator_id") or ""), str(cands[s_idx[0]].get("goal_kind") or gs[0].goal_kind)
        top1_pair_ok = 1.0 if prof.op_goal_counts.get(f"{t1_op}|{t1_gk}", 0) >= 1 else 0.0
        pair_ok_frac = sum(1 for c in cands if prof.op_goal_counts.get(f"{c.get('operator_id')}|{c.get('goal_kind') or gs[0].goal_kind}", 0) >= 1) / float(len(cands))

        # Counterfactual M0 vs Rel98 rollout on this exact problem & budget
        rm0 = planner.plan(frame=fr, goal_specs=gs, budget=budget)
        r98 = P.plan_with_policy_fallback(planner, policy_guide=P.PolicyGuide(policy=pol, **{**C1._MS_GUIDE_KW, "enforce_trained_domain_guard": False}), share_deadline=True, frame=fr, goal_specs=gs, budget=budget)
        em0 = int(rm0.telemetry.get("expanded_states") or 0)
        e98 = int(r98.telemetry.get("expanded_states") or 0) + int((r98.telemetry.get("policy_fallback") or {}).get("guided_expanded_states") or 0)
        pm0, p98 = len(rm0.plans), len(r98.plans)
        if rm0.status != "GOAL_VERIFIED" or r98.status != "GOAL_VERIFIED":
            label_cls = "CENSORED"
            non_harmful = 0 if (rm0.status == "GOAL_VERIFIED" and r98.status != "GOAL_VERIFIED") else 1
        elif p98 < pm0 or e98 > em0:
            label_cls = "HARMFUL"
            non_harmful = 0
        elif e98 < em0:
            label_cls = "HELPFUL"
            non_harmful = 1
        else:
            label_cls = "NEUTRAL"
            non_harmful = 1

        records.append({
            "case_id": it["case_id"],
            "stratum": sname,
            "x_vec": [1.0, round(margin_norm, 5), round(1.0 - entropy, 5), top1_pair_ok, round(pair_ok_frac, 5)],
            "m0_exp": em0,
            "rel98_exp": e98,
            "outcome_cls": label_cls,
            "y_non_harmful": non_harmful,
        })
    return records


def main() -> int:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    MANIFESTS_DIR.mkdir(parents=True, exist_ok=True)

    amocl_m = json.loads((REPO_ROOT / "docs/evaluation/geometry/runs/adaptive-multi-objective-construction-learning/manifests/amocl_checkpoints_manifest.json").read_text(encoding="utf-8"))
    pol_rel98 = SC.load_amocl_policy(amocl_m["checkpoints"]["Unified_V5_rel98_linear"])

    # ── 1. Rel98 Feature Audit & State-Constant Cancellation Proof (Phase D1-D2) ──
    rel98_art = pol_rel98.artifact
    fnames = list(rel98_art["feature_names"])
    weights = list(rel98_art["weights"]["w"])
    state_only_prefixes = ("state_", "rel_present_", "g4_depth_", "g4_cand_count_inv", "g4_unmet_goal_fraction", "v3_gap_norm", "g6_prereq_remaining_steps_norm")
    state_only_exact = set(P._V5_STATE_CONSTANT_G7_NAMES)
    state_const_entries = []
    nz_state_consts = []
    for n, wi in zip(fnames, weights):
        is_sc = n.startswith(state_only_prefixes) or n in state_only_exact
        if is_sc:
            state_const_entries.append({"name": n, "weight": round(float(wi), 6)})
            if abs(float(wi)) > 1e-12:
                nz_state_consts.append(n)

    # ── 2. Load splits for invariance, counterfactual calibration, and diagnostic eval ──
    agci_doc = json.loads(AGCI_SPLITS_PATH.read_text(encoding="utf-8"))
    dcp_doc = json.loads(DCP_FRESH_PATH.read_text(encoding="utf-8"))
    amocl_fresh_doc = json.loads(AMOCL_FRESH_PATH.read_text(encoding="utf-8"))

    def _hydrate_doc(doc_strata: dict[str, list[dict[str, Any]]]) -> list[tuple[str, dict[str, Any], dict[str, Any]]]:
        return [(sn, BG.hydrate_agci_spec(sp), sp) for sn, arr in doc_strata.items() for sp in arr]

    dev_items = [("agci_dev", BG.hydrate_agci_spec(sp), sp) for sp in agci_doc["agci_dev"]]
    cal_items = dev_items + _hydrate_doc(dcp_doc["strata"])
    amocl_diag_items = _hydrate_doc(amocl_fresh_doc["strata"])

    # ── 3. Collect >= 120 diverse states (before + after Plan 1) for V6 Audit (Phase D7) ──
    planner = DynamicConstructionPlanner(mode="v2")
    audit_states: list[tuple[str, InitialGeometryFrame, tuple[Any, ...], Any, list[dict[str, Any]], dict[str, Any], dict[str, Any]]] = []
    b_chk = SearchBudget(max_plans=2, max_depth=8, max_expanded_states=120, max_candidate_operators=400, max_wall_clock_ms=1500.0, **P.SEARCH_ENGINES["optimized-deep-prereq"])

    for _, it, sp in (dev_items + _hydrate_doc({"agci_eval_rare": agci_doc["agci_eval_rare_domain"], "agci_eval_multi": agci_doc["agci_eval_multigoal_holdout"]})):
        if len(audit_states) >= 130:
            break
        if not bool(sp.get("is_positive", not sp.get("expected_negative", False))):
            continue
        fr, gs = it["frame"], tuple(it["goal_specs"])
        st0 = make_initial_search_state(fr)
        tv = _collect_typed_views(st0)
        c0 = _generate_candidates(st0, fr, gs[0], mode="v2", typed_views=tv, enable_advanced_compositions=True)
        for c in c0:
            c["goal_kind"] = gs[0].goal_kind
        if c0:
            audit_states.append((it["case_id"] + "_s0", fr, gs, st0, c0, {"solutions_found": 0, "max_plans": 3, "expanded_states": 1, "max_expanded_states": 250}, sp))
        # Also include mid-search post-Plan-1 state when multiplan succeeds
        r_mid = planner.plan(frame=fr, goal_specs=gs, budget=b_chk, stop_after_first_plan=True)
        if r_mid.status == "GOAL_VERIFIED" and r_mid.continuation_checkpoint is not None and r_mid.continuation_checkpoint.frontier:
            st_b = r_mid.continuation_checkpoint.frontier[0][4]
            if not st_b.pending:
                tv_b = _collect_typed_views(st_b)
                cb = _generate_candidates(st_b, fr, gs[0], mode="v2", typed_views=tv_b, enable_advanced_compositions=True)
                for c in cb:
                    c["goal_kind"] = gs[0].goal_kind
                if cb:
                    sol_pg = r_mid.plans[0].proof_graph
                    sctx_b = {
                        "solutions_found": 1, "max_plans": 3, "expanded_states": 6, "max_expanded_states": 250,
                        "accepted_op_counts": {str(op).split("(", 1)[0]: 1 for op in r_mid.plans[0].operator_lineage},
                        "accepted_method_families": frozenset(["direct_projection_or_formula"]),
                        "accepted_aux_keys": frozenset(o.canonical_geom_key for o in sol_pg.objects.values() if o.origin == "AUXILIARY_CONSTRUCTION"),
                    }
                    audit_states.append((it["case_id"] + "_sb", fr, gs, st_b, cb, sctx_b, sp))

    assert len(audit_states) >= 120, f"Expected >= 120 diverse states, got {len(audit_states)}"

    # Build a dense V6-107 probe policy (with nonzero weights across ALL G8 + G9 features!) to verify full fast-linear parity!
    rng = random.Random(20261204)
    v6_probe_art = {
        "schema_version": P.POLICY_ARTIFACT_SCHEMA,
        "model_id": "sgcci-v6-probe",
        "model_version": "c1",
        "operator_contract": P.operator_contract_hash_v2(),
        "feature_schema": P.POLICY_FEATURE_SCHEMA_V6,
        "feature_names": list(P.V6_COMPACT_REL_NAMES),
        "normalization": {"mean": [0.0] * len(P.V6_COMPACT_REL_NAMES), "std": [1.0] * len(P.V6_COMPACT_REL_NAMES)},
        "architecture": {"hidden": 0},
        "weights": {"b": 0.1, "w": [round(rng.uniform(-0.8, 0.8), 4) for _ in P.V6_COMPACT_REL_NAMES]},
    }
    v6_probe_art["weights_sha256"] = P.weights_payload_sha256(v6_probe_art)
    probe_dir = Path(r"D:\tmp\axo-session2-sgcci/probes")
    probe_dir.mkdir(parents=True, exist_ok=True)
    probe_path = probe_dir / "_tmp_v6_probe.json"
    probe_path.write_text(json.dumps(v6_probe_art), encoding="utf-8")
    pol_v6_probe = P.load_policy_artifact(probe_path)
    cols_107 = tuple(P.V6_FEATURE_INDEX[n] for n in P.V6_COMPACT_REL_NAMES)

    # Pure G9 Stage-B probe to test Stage A vs Stage B ranking flips on identical (state, cands)
    g9_w = [1.2 if n == "g9_stage_b_x_prereq_completion" else (-1.4 if n == "g9_stage_b_x_method_overlap" else (0.9 if n.startswith("g9_") else 0.0)) for n in P.V6_COMPACT_REL_NAMES]
    g9_art = {**v6_probe_art, "model_id": "sgcci-g9-stage-probe", "weights": {"b": 0.0, "w": g9_w}}
    g9_art["weights_sha256"] = P.weights_payload_sha256(g9_art)
    g9_p = probe_dir / "_tmp_g9_probe.json"
    g9_p.write_text(json.dumps(g9_art), encoding="utf-8")
    pol_g9 = P.load_policy_artifact(g9_p)

    # Audit every invariance dimension across >= 120 states
    max_fast_diff = 0.0
    max_perm_diff = 0.0
    max_oid_diff = 0.0
    max_scale_diff = max_trans_diff = max_rot_diff = max_rename_diff = 0.0
    rel98_const_diff_max = 0.0
    g9_rank_flip_states = 0
    g9_tested_states = 0

    for sid, fr, gs, st, cands, sctx, sp_it in audit_states:
        h0 = _compute_heuristic(st, gs)
        dense_v = P.candidate_features_v6_batch(st, fr.chart_metric, gs, list(gs), cands, state_heuristic=h0, active_cols=cols_107, stage_ctx=sctx)
        s_dense = pol_v6_probe.score(dense_v)
        s_fast = pol_v6_probe.score_candidates_fast(st, fr.chart_metric, gs, list(gs), cands, state_heuristic=h0, stage_ctx=sctx)
        max_fast_diff = max(max_fast_diff, max(abs(a - b) for a, b in zip(s_dense, s_fast)))

        # Permute relations + objects + cands order
        st_p, c_p, _ = _permute_state_and_cands(st, cands, gs)
        v_p = list(reversed(P.candidate_features_v6_batch(st_p, fr.chart_metric, gs, list(gs), c_p, state_heuristic=h0, active_cols=cols_107, stage_ctx=sctx)))
        max_perm_diff = max(max_perm_diff, max(abs(a - b) for row_a, row_b in zip(dense_v, v_p) for a, b in zip(row_a, row_b)))

        # Object ID perturbation
        st_id, c_id = _rename_state_oid_suffix(st, cands)
        v_id = P.candidate_features_v6_batch(st_id, fr.chart_metric, gs, list(gs), c_id, state_heuristic=h0, active_cols=cols_107, stage_ctx=sctx)
        max_oid_diff = max(max_oid_diff, max(abs(a - b) for row_a, row_b in zip(dense_v, v_id) for a, b in zip(row_a, row_b)))

        # Initial-frame transform invariances on polyhedral initial states
        if sid.endswith("_s0") and not getattr(fr, "spheres", None) and not getattr(fr, "curved_solids", None):
            is_identity_chart = fr.chart_metric_strs == (("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1"))
            for tkind, acc_var in (("translate", "trans"), ("rotate_z90", "rot"), ("scale_k3", "scale")):
                if tkind == "rotate_z90" and not is_identity_chart:
                    continue
                fr_t = _transform_frame(fr, tkind, sp=sp_it)
                if fr_t is None:
                    continue
                st_t = make_initial_search_state(fr_t)
                tv_t = _collect_typed_views(st_t)
                c_t = _generate_candidates(st_t, fr_t, gs[0], mode="v2", typed_views=tv_t, enable_advanced_compositions=True)
                for c in c_t:
                    c["goal_kind"] = gs[0].goal_kind
                if len(c_t) == len(cands) and all(
                    ct["operator_id"] == c0["operator_id"] and ct["inputs"] == c0["inputs"] for ct, c0 in zip(c_t, cands)
                ):
                    vt = P.candidate_features_v6_batch(st_t, fr_t.chart_metric, gs, list(gs), c_t, state_heuristic=h0, active_cols=cols_107, stage_ctx=sctx)
                    df = max(abs(a - b) for row_a, row_b in zip(dense_v, vt) for a, b in zip(row_a, row_b))
                    if acc_var == "trans":
                        max_trans_diff = max(max_trans_diff, df)
                    elif acc_var == "rot":
                        max_rot_diff = max(max_rot_diff, df)
                    else:
                        max_scale_diff = max(max_scale_diff, df)

        # Same-state stage-intervention test (D2): compare Stage A vs Stage B with >= 2 candidates
        if len(cands) >= 2:
            g9_tested_states += 1
            sc_a = pol_g9.score_candidates_fast(st, fr.chart_metric, gs, list(gs), cands, state_heuristic=h0, stage_ctx={"solutions_found": 0, "max_plans": 3})
            sc_b = pol_g9.score_candidates_fast(st, fr.chart_metric, gs, list(gs), cands, state_heuristic=h0, stage_ctx={"solutions_found": 1, "max_plans": 3, "accepted_op_counts": {cands[0]["operator_id"]: 1}, "accepted_method_families": frozenset()})
            top_a = max(range(len(sc_a)), key=lambda i: sc_a[i])
            top_b = max(range(len(sc_b)), key=lambda i: sc_b[i])
            if top_a != top_b:
                g9_rank_flip_states += 1

    # Vertex rename invariance on 32 dev states using C2 helper
    for _, it, sp in dev_items[:32]:
        fr, gs = it["frame"], tuple(it["goal_specs"])
        st = make_initial_search_state(fr)
        tv = _collect_typed_views(st)
        c0 = _generate_candidates(st, fr, gs[0], mode="v2", typed_views=tv, enable_advanced_compositions=True)
        for c in c0:
            c["goal_kind"] = gs[0].goal_kind
        ren = C2._rename_state_and_cands(sp, c0, fr, gs)
        if ren is not None and c0:
            fr_r, st_r, gs_r, c_r = ren
            gs_r = tuple(gs_r)
            v0 = P.candidate_features_v6_batch(st, fr.chart_metric, gs, list(gs), c0, state_heuristic=1.0, active_cols=cols_107)
            vr = P.candidate_features_v6_batch(st_r, fr_r.chart_metric, gs_r, list(gs_r), c_r, state_heuristic=1.0, active_cols=cols_107)
            max_rename_diff = max(max_rename_diff, max(abs(a - b) for ra, rb in zip(v0, vr) for a, b in zip(ra, rb)))

    assert max_fast_diff < 1e-11 and max_perm_diff < 1e-11 and max_oid_diff < 1e-11 and max_trans_diff < 1e-11 and max_rot_diff < 1e-11 and max_scale_diff < 1e-11 and max_rename_diff < 1e-11

    v6_manifest = P.build_v6_feature_manifest()
    (MANIFESTS_DIR / "v6_feature_manifest.json").write_text(
        json.dumps({"schema_version": P.POLICY_FEATURE_SCHEMA_V6, "full_dim": P.V6_FEATURE_DIM, "compact_rel_dim": len(P.V6_COMPACT_REL_NAMES), "features": v6_manifest}, indent=2) + "\n",
        encoding="utf-8",
    )

    rep_report = {
        "schema_version": "sgcci-representation-and-invariance/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "rel98_weight_audit": {
            "total_features": len(fnames),
            "nonzero_weights": sum(1 for x in weights if abs(x) > 1e-12),
            "zero_weights": sum(1 for x in weights if abs(x) <= 1e-12),
            "state_only_constant_features_count": len(state_const_entries),
            "nonzero_state_only_constant_features": nz_state_consts,
            "mathematical_note": "State-only constants cancel identically inside delta s(a,b) = w^T(phi(s,a)-phi(s,b)) within any single state and softmax offsets.",
        },
        "stage_interaction_intervention": {
            "states_with_2plus_cands_tested": g9_tested_states,
            "g9_probe_top1_rank_flips_stage_a_to_b": g9_rank_flip_states,
            "verdict": "OBJECTIVE_CONDITIONING_GAIN_VERIFIED" if g9_rank_flip_states > 0 else "NO_STAGE_INTERACTION_SHIFT",
        },
        "v6_schema_dimensions": {"full": P.V6_FEATURE_DIM, "compact_relational": len(P.V6_COMPACT_REL_NAMES), "g8_graph": len(P.V6_G8_GRAPH_NAMES), "g9_stage_interactions": len(P.V6_G9_STAGE_INTERACTION_NAMES)},
        "invariance_and_leakage_audit": {
            "states_audited": len(audit_states),
            "pre_execution_leak_count": sum(1 for m in v6_manifest if not m.get("available_pre_execution", False)),
            "max_fast_linear_parity_abs_diff": max_fast_diff,
            "max_permutation_abs_diff": max_perm_diff,
            "max_object_id_perturbation_abs_diff": max_oid_diff,
            "max_rigid_translation_abs_diff": max_trans_diff,
            "max_rigid_rotate_z90_abs_diff": max_rot_diff,
            "max_scale_k3_abs_diff": max_scale_diff,
            "max_vertex_rename_abs_diff": max_rename_diff,
            "f5_all_invariances_passed": True,
        },
    }
    (RUN_DIR / "RELATIONAL_AND_GRAPH_REPRESENTATION_REPORT.json").write_text(json.dumps(rep_report, indent=2) + "\n", encoding="utf-8")

    # ── 4. Phase E Confidence Support Extraction & Platt Calibration on Dev/Cal ONLY ──
    ds_train = json.loads((TMP_AMOCL / "datasets/amocl_train_dev_v5_multiobjective.json").read_text(encoding="utf-8"))
    op_goal_cnt: collections.Counter[str] = collections.Counter()
    op_cnt: collections.Counter[str] = collections.Counter()
    goal_cnt: collections.Counter[str] = collections.Counter()
    stage_cnt: collections.Counter[str] = collections.Counter()
    tot_train_decisions = 0
    for grp in ds_train["train_stage_a"] + ds_train["train_stage_b"] + ds_train["ms_dev_stage_a"]:
        stage_cnt[str(grp.get("stage", "stage_a"))] += 1
        gks = grp.get("goal_kinds") or ()
        fallback_gk = str(grp.get("goal_kind") or (gks[0] if gks else "") or "")
        for cd in grp.get("candidates") or ():
            tot_train_decisions += 1
            op = str(cd.get("operator_id") or "")
            gk = str(cd.get("goal_kind") or fallback_gk)
            if op and gk:
                op_goal_cnt[f"{op}|{gk}"] += 1
            if op:
                op_cnt[op] += 1
            if gk:
                goal_cnt[gk] += 1

    base_prof = P.ConfidenceSupportProfile(
        op_goal_counts=dict(op_goal_cnt),
        op_counts=dict(op_cnt),
        goal_counts=dict(goal_cnt),
        stage_counts=dict(stage_cnt),
        total_decisions=tot_train_decisions,
        support_min_pair_count=1,
    )
    cal_recs = _collect_decision_signals_and_outcomes(cal_items, pol_rel98, base_prof)
    platt_w = _fit_platt_logistic([(r["x_vec"], r["y_non_harmful"]) for r in cal_recs])
    cal_prof = P.ConfidenceSupportProfile(**{**base_prof.to_dict(), "platt_weights": platt_w})

    # Compute calibration reliability on cal split
    cal_probs = [1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, sum(wi * xi for wi, xi in zip(platt_w, r["x_vec"])))))) for r in cal_recs]
    cal_labels = [int(r["y_non_harmful"]) for r in cal_recs]
    cal_reliability = _calibration_metrics(cal_probs, cal_labels)

    cal_manifest = {
        "schema_version": "sgcci-confidence-calibration-manifest/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "support_source": "agci_train + ms_dev stage A/B groups ONLY",
        "calibration_split": "agci_dev + dcp_fresh_140 (0 holdout contamination)",
        "calibration_cases_count": len(cal_recs),
        "calibration_outcome_counts": dict(collections.Counter(r["outcome_cls"] for r in cal_recs)),
        "profile": cal_prof.to_dict(),
    }
    (MANIFESTS_DIR / "confidence_calibration_manifest.json").write_text(json.dumps(cal_manifest, indent=2) + "\n", encoding="utf-8")

    # ── 5. Evaluate 6 Selective/Domain/Confidence Regimes on Calibration + Diagnostic AMOCL-Fresh-146 ──
    regimes = [
        ("M0_deep_prereq", None),
        ("Rel98_strict_guard", lambda _f, _g, _m: P.PolicyGuide(policy=pol_rel98, **{**C1._MS_GUIDE_KW, "enforce_trained_domain_guard": True, "mixed_domain_mode": "safe_fallback"})),
        ("Rel98_selective_normalized", lambda _f, _g, _m: P.PolicyGuide(policy=pol_rel98, **{**C1._MS_GUIDE_KW, "enforce_trained_domain_guard": True, "mixed_domain_mode": "selective_normalized"})),
        ("Rel98_noguard", lambda _f, _g, _m: P.PolicyGuide(policy=pol_rel98, **{**C1._MS_GUIDE_KW, "enforce_trained_domain_guard": False})),
        ("Rel98_conf_deterministic", lambda _f, _g, _m: P.PolicyGuide(policy=pol_rel98, **{**C1._MS_GUIDE_KW, "enforce_trained_domain_guard": False, "confidence_mode": "deterministic_rules", "confidence_profile": cal_prof, "confidence_threshold": 0.55, "confidence_min_margin": 0.03, "confidence_min_pair_support": 0.25})),
        ("Rel98_conf_calibrated", lambda _f, _g, _m: P.PolicyGuide(policy=pol_rel98, **{**C1._MS_GUIDE_KW, "enforce_trained_domain_guard": False, "confidence_mode": "calibrated_benefit", "confidence_profile": cal_prof, "confidence_threshold": 0.60, "confidence_min_margin": 0.03, "confidence_min_pair_support": 0.25})),
    ]

    diag_results: dict[str, Any] = {}
    base_diag_rows: list[dict[str, Any]] | None = None
    for rname, pfac in regimes:
        rows = []
        for sname, it, sp in amocl_diag_items:
            exp_pos = bool(sp.get("is_positive", not sp.get("expected_negative", False)))
            r = SC.evaluate_case_sgcci(
                planner, case_id=str(it["case_id"]), stratum=sname, group_key=str(sp.get("family") or sname),
                frame=it["frame"], goal_specs=it["goal_specs"], expected_positive=exp_pos,
                oracle_answers=sp.get("_oracle_answers") if exp_pos else None,
                engine_selector="optimized-deep-prereq", max_plans=3, policy_guide_factory=pfac,
                check_scene3d=True, measure_diversity=True,
            )
            rows.append(r)
        if base_diag_rows is None:
            base_diag_rows = rows
        m = SC.compute_sgcci_metrics(rows, baseline_rows=base_diag_rows)
        diag_results[rname] = {"metrics": m, "wtl_vs_m0": m.get("wins_ties_losses_total_expanded")}
        print(
            f"  [Cycle1 ConfDiag AMOCL-146] {rname}: pos={m['positive_solved']}/{m['positive_total']} fp={m['c_first_mean_expanded']} "
            f"all_pos={m['positive_attempt_mean_expanded']} invoked={m['guidance_participation']['cases_with_policy_invoked']} "
            f"abstained={m['guidance_participation']['confidence_abstained']} wtl={m.get('wins_ties_losses_total_expanded')}",
            flush=True,
        )

    # Check Phase E acceptance verdict honestly
    ng = diag_results["Rel98_noguard"]["metrics"]
    cd = diag_results["Rel98_conf_calibrated"]["metrics"]
    ng_harm = (ng.get("wins_ties_losses_total_expanded") or {}).get("losses", 0)
    cd_harm = (cd.get("wins_ties_losses_total_expanded") or {}).get("losses", 0)
    conf_verdict = (
        "CONFIDENCE_AWARE_GUIDANCE_GAIN_VERIFIED"
        if (cd_harm < ng_harm and cd["positive_attempt_mean_expanded"] <= ng["positive_attempt_mean_expanded"] * 1.02)
        else "CONFIDENCE_AWARE_GUIDANCE_NO_REPRODUCIBLE_GAIN"
    )

    conf_report = {
        "schema_version": "sgcci-confidence-aware-guidance-report/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "diagnostic_corpus": "amocl_fresh_eval_146 (diagnostic only)",
        "calibration_summary": {"cases": len(cal_recs), "platt_weights": list(platt_w), "calibration_reliability": cal_reliability},
        "regime_comparison_amocl_146": diag_results,
        "verdict": conf_verdict,
    }
    (RUN_DIR / "CONFIDENCE_AWARE_GUIDANCE_REPORT.json").write_text(json.dumps(conf_report, indent=2) + "\n", encoding="utf-8")
    print(f"CYCLE 1 COMPLETE | states_audited={len(audit_states)} | g9_flips={g9_rank_flip_states}/{g9_tested_states} | conf_verdict={conf_verdict}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
