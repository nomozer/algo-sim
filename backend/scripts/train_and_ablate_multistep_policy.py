# -*- coding: utf-8 -*-
"""Cycle 2 (Phase E, F, H3, G6): Representation, Value Supervision,
Data-Matched Correction, Multi-Goal Prereq Sharing & Adaptive Gate Ablation.

STRICT SPLIT DISCIPLINE:
- Operates ONLY on `ms_dev` (123 problems / 109 counterfactual groups / 313 preference pairs),
  `dev_v6` (DEV-family problems only), and DEV-family segregated historical groups (`VC79` / `VC57`
  audit is reported read-only; EVAL families are NEVER added to any training arm).
- NEVER accesses `ms_final_eval` or `ms_structural_holdout` for training, feature selection,
  corrective mining, or hyperparameter tuning.
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

import collections
from dataclasses import replace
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
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(BACKEND_DIR / "scripts") not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR / "scripts"))

import audit_historical_v6_evidence as AUD  # noqa: E402
import build_multistep_hard_dataset as DS  # noqa: E402
import construction_policy_pipeline as PIPE  # noqa: E402
import run_model2_v6_campaign as V6  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import (  # noqa: E402
    DynamicConstructionPlanner,
    SearchBudget,
    _apply_candidate_step,
    _compute_heuristic,
)
from app.simulation.construction.graph import trace_dependencies  # noqa: E402
from app.simulation.construction.state import make_initial_search_state  # noqa: E402
from app.simulation.geometry import metric as M  # noqa: E402

RUN_DIR = resolve_script_out_dir(f"learnable-multi-step-construction-intelligence", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
TMP_ROOT = Path(r"D:\tmp\axo-session2-ms-intel")
SPLITS_PATH = TMP_ROOT / "splits/ms_splits.json"
DEV_DATASET_PATH = TMP_ROOT / "datasets/ms_dev_counterfactual.json"
CANDIDATE_ARTIFACT_PATH = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-ms-v1-candidate.json"


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _reconstruct_state_for_group(prob: dict[str, Any], grp: dict[str, Any]):
    fr, gs = DS._item_problem_spec_to_input(prob)
    cur = make_initial_search_state(fr)
    with M.using(fr.chart_metric):
        for s_i, act in enumerate(grp.get("action_path_to_state") or ()):
            _, cands = DS._mine_state_cands(cur, fr, gs)
            match = None
            for c in cands:
                if c.get("operator_id") == act.get("operator_id") and c.get("inputs") == act.get("inputs"):
                    if not act.get("overrides") or c.get("overrides") == act.get("overrides"):
                        match = c
                        break
            if match is None:
                raise RuntimeError(f"Failed to replay action {act} on {prob['problem_id']}")
            nxt = _apply_candidate_step(
                cur,
                fr,
                operator_id=match["operator_id"],
                input_id_map=match["inputs"],
                output_label_overrides=match.get("overrides"),
                params=match.get("params"),
                pending_resolved_id=match.get("pending_id"),
                origin=match.get("origin", "AUXILIARY_CONSTRUCTION"),
                learner_hint="",
                step_seq=s_i + 1,
            )
            if nxt is None:
                raise RuntimeError(f"Null transition on {prob['problem_id']} step {s_i}")
            cur = nxt
    return fr, gs, cur


def _extract_ms_dev_v3(splits: dict[str, Any], ds: dict[str, Any]) -> tuple[list[dict[str, Any]], float]:
    prob_by_id = {p["problem_id"]: p for p in splits["ms_dev"]}
    max_v2_reextract_diff = 0.0
    groups_out: list[dict[str, Any]] = []
    for grp in ds["groups"]:
        prob = prob_by_id[grp["problem_id"]]
        fr, gs, cur = _reconstruct_state_for_group(prob, grp)
        with M.using(fr.chart_metric):
            unmet, cands = DS._mine_state_cands(cur, fr, gs)
            h = _compute_heuristic(cur, gs)
            feats_v3 = P.candidate_features_v3_batch(cur, fr.chart_metric, gs, unmet, cands, state_heuristic=h)
        if len(feats_v3) != len(grp["candidates"]):
            raise RuntimeError(f"Candidate count mismatch on {grp['problem_id']} depth={grp['depth']}")
        c_out = []
        for idx, (c_rec, f_v3) in enumerate(zip(grp["candidates"], feats_v3)):
            stored_v2 = c_rec["features_v2"]
            for a, b in zip(stored_v2, f_v3[: P.V2_FEATURE_DIM]):
                max_v2_reextract_diff = max(max_v2_reextract_diff, abs(float(a) - float(b)))
            c_out.append({**c_rec, "features_v3": f_v3})
        groups_out.append({**grp, "candidates": c_out})
    return groups_out, max_v2_reextract_diff


def _collision_audit(groups: list[dict[str, Any]], cols: list[int], *, feat_key: str, pref_mode: str = "ms") -> dict[str, Any]:
    """Classify colliding candidate pairs within decision groups (`Phase E4`)."""
    col_pairs = 0
    same_outcome_benign = 0
    symmetry_same_op_equal_cost = 0
    outcome_conflict = 0
    same_op_conflict = 0
    cross_op_conflict = 0
    cost_only_conflict = 0
    bayes_correct = 0
    bayes_total = 0
    conflict_examples: list[dict[str, Any]] = []

    for g in groups:
        cs = g["candidates"]
        buckets: dict[tuple[float, ...], list[int]] = collections.defaultdict(list)
        for i, c in enumerate(cs):
            vec = tuple(round(float(c[feat_key][k]), 6) for k in cols)
            buckets[vec].append(i)
        bayes_total += 1
        # Expected Bayes top-1 under uniform tie-breaking within top-bucket
        if pref_mode == "ms":
            best_pos = max(
                buckets.values(),
                key=lambda idxs: sum(1.0 for k in idxs if cs[k]["outcome_class"] == "VERIFIED_PREFERRED_ACTION") / len(idxs),
            )
            bayes_correct += sum(1.0 for k in best_pos if cs[k]["outcome_class"] == "VERIFIED_PREFERRED_ACTION") / len(best_pos)
        else:
            best_pos = max(
                buckets.values(),
                key=lambda idxs: sum(1.0 for k in idxs if cs[k]["label"] == "PREFERRED_VERIFIED") / len(idxs),
            )
            bayes_correct += sum(1.0 for k in best_pos if cs[k]["label"] == "PREFERRED_VERIFIED") / len(best_pos)

        for i in range(len(cs)):
            vi = tuple(round(float(cs[i][feat_key][k]), 6) for k in cols)
            for j in range(i + 1, len(cs)):
                vj = tuple(round(float(cs[j][feat_key][k]), 6) for k in cols)
                if vi != vj:
                    continue
                col_pairs += 1
                if pref_mode == "ms":
                    ci, cj = cs[i]["outcome_class"], cs[j]["outcome_class"]
                    oi, oj = cs[i].get("scalar_obj"), cs[j].get("scalar_obj")
                    pref_i = ci == "VERIFIED_PREFERRED_ACTION"
                    pref_j = cj == "VERIFIED_PREFERRED_ACTION"
                    same_class = ci == cj and (oi is None or oj is None or abs(float(oi) - float(oj)) <= 1e-6)
                else:
                    pref_i = cs[i]["label"] == "PREFERRED_VERIFIED"
                    pref_j = cs[j]["label"] == "PREFERRED_VERIFIED"
                    same_class = pref_i == pref_j
                    oi, oj = cs[i].get("cost_to_go"), cs[j].get("cost_to_go")

                if same_class:
                    if cs[i]["operator_id"] == cs[j]["operator_id"]:
                        symmetry_same_op_equal_cost += 1
                    else:
                        same_outcome_benign += 1
                else:
                    if pref_i != pref_j:
                        outcome_conflict += 1
                        if cs[i]["operator_id"] == cs[j]["operator_id"]:
                            same_op_conflict += 1
                        else:
                            cross_op_conflict += 1
                        if len(conflict_examples) < 5:
                            conflict_examples.append({
                                "problem_id": g["problem_id"],
                                "depth": g.get("depth"),
                                "op_a": cs[i]["operator_id"],
                                "op_b": cs[j]["operator_id"],
                                "slots_a": cs[i].get("input_slots", {}),
                                "slots_b": cs[j].get("input_slots", {}),
                            })
                    else:
                        cost_only_conflict += 1

    return {
        "feature_dim": len(cols),
        "groups": bayes_total,
        "collision_pairs": col_pairs,
        "symmetry_same_op_equal_cost": symmetry_same_op_equal_cost,
        "same_outcome_benign": same_outcome_benign,
        "outcome_conflict_pairs": outcome_conflict,
        "same_op_binding_conflict_pairs": same_op_conflict,
        "cross_op_conflict_pairs": cross_op_conflict,
        "cost_only_conflict_pairs": cost_only_conflict,
        "bayes_top1_ceiling": round(bayes_correct / max(1, bayes_total), 6),
        "conflict_examples": conflict_examples,
    }


def _replay_vc57_v3(hist_dir: Path) -> list[dict[str, Any]]:
    """Replay historical VC79 groups in DynamicConstructionPlanner with V1, V2, and V3 features."""
    vc_path = hist_dir / "corrections" / "verified_corrections.jsonl"
    sp_path = hist_dir / "dataset" / "structured_problems.json"
    sp_map = {p["problem_id"]: p for p in json.loads(sp_path.read_text(encoding="utf-8"))["problems"]}
    vc_rows = [json.loads(ln) for ln in vc_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    planner = DynamicConstructionPlanner(mode="v2")

    cap_v3: dict[tuple[str, str], dict[str, list[float]]] = {}
    for pid in sorted({r["problem_id"] for r in vc_rows}):
        prob = sp_map.get(pid)
        if not prob or prob.get("custom_spec"):
            continue
        fr, goals = PIPE.problem_to_planner_input(prob)
        l3 = P.ExperienceLog(max_expansions=150, use_v3_features=True)
        planner.plan(
            frame=fr,
            goal_specs=goals,
            budget=SearchBudget(max_plans=4, max_depth=7, max_expanded_states=60, max_wall_clock_ms=800.0, **P.OPTIMIZED_S2_SEARCH_FLAGS),
            experience=l3,
        )
        for ex in l3.expansions:
            cap_v3.setdefault((pid, ex["state_sig"]), {c["action_id"]: c["features"] for c in ex["candidates"]})

    out: list[dict[str, Any]] = []
    for row in vc_rows:
        pid = row["problem_id"]
        m3 = cap_v3.get((pid, row["state_sig"]))
        if not m3:
            continue
        c3s = []
        ok = True
        for c in row["candidates"]:
            aid = c["action_id"]
            if aid not in m3:
                ok = False
                break
            c3s.append({**c, "features_v3": m3[aid]})
        if ok:
            prob = sp_map[pid]
            out.append({**row, "structural_family": prob.get("family", "unknown"), "candidates": c3s})
    return out


def _select_compact_v3_cols(ms_groups: list[dict[str, Any]]) -> tuple[list[int], dict[str, Any]]:
    """Select smallest informative V3 subset (< 130 dims) strictly on ms_dev."""
    all_vecs = [c["features_v3"] for g in ms_groups for c in g["candidates"]]
    n = len(all_vecs)
    means = [sum(v[k] for v in all_vecs) / n for k in range(P.V3_FEATURE_DIM)]
    stds = [math.sqrt(sum((v[k] - means[k]) ** 2 for v in all_vecs) / max(1, n)) for k in range(P.V3_FEATURE_DIM)]

    dropped: dict[str, str] = {}
    protected_v3_g5 = set(range(P._V3_G5_BASE, P.V3_FEATURE_DIM))
    kept: list[int] = []
    for idx, name in enumerate(P.V3_FEATURE_NAMES):
        # Note: hierarchical `cat=*` group priors are retained when non-constant on ms_dev
        # because ablation showed they improve unseen structural-family OOF Top-1 under L2 regularization.
        if stds[idx] <= 1e-12 and idx not in protected_v3_g5:
            dropped[name] = "zero_variance_on_ms_dev"
            continue
        kept.append(idx)

    # Guarantee strictly < 130 dims
    if len(kept) >= 130:
        for cand_drop in ("g3_top_pending_exact_match", "g3_inputs_share_derived_parent"):
            if cand_drop in P.V3_FEATURE_INDEX:
                ci = P.V3_FEATURE_INDEX[cand_drop]
                if ci in kept:
                    kept.remove(ci)
                    dropped[cand_drop] = "superseded_low_signal_v2_feature"

    return kept, {
        "v3_full_dim": P.V3_FEATURE_DIM,
        "v3_compact_dim": len(kept),
        "strict_target_lt_130": len(kept) < 130,
        "dropped_count": len(dropped),
        "dropped_features": dropped,
        "kept_feature_names": [P.V3_FEATURE_NAMES[i] for i in kept],
    }


def _sigmoid(x: float) -> float:
    if x >= 35.0:
        return 1.0 - 1e-15
    if x <= -35.0:
        return 1e-15
    return 1.0 / (1.0 + math.exp(-x))


def _fit_norm(vecs: list[list[float]], cols: list[int]) -> tuple[list[float], list[float]]:
    n = max(1, len(vecs))
    d = len(cols)
    mean = [sum(v[cols[j]] for v in vecs) / n for j in range(d)]
    std = []
    for j in range(d):
        c = cols[j]
        var = sum((v[c] - mean[j]) ** 2 for v in vecs) / n
        s = math.sqrt(var)
        std.append(s if s > 1e-8 else 1.0)
    return mean, std


def _norm_vec(raw_v: list[float], cols: list[int], mean: list[float], std: list[float]) -> list[float]:
    return [(raw_v[cols[j]] - mean[j]) / std[j] for j in range(len(cols))]


def _make_pair_examples(
    groups: list[dict[str, Any]],
    *,
    mode: str,
    seed: int,
    extra_pairs: list[tuple[list[float], list[float], float]] | None = None,
) -> tuple[list[tuple[list[float], list[float], float]], list[tuple[list[float], float, bool]]]:
    """Build weighted preference pairs + optional value-regression targets (`cost_to_go` / censored)."""
    pairs: list[tuple[list[float], list[float], float]] = []
    val_targets: list[tuple[list[float], float, bool]] = []  # (feat, target_util, is_censored_bound)
    for g in groups:
        cs = g["candidates"]
        if mode == "imitation":
            # Only compare oracle best vs siblings with unit weight (no counterfactual margin)
            pref_idxs = [i for i, c in enumerate(cs) if c["outcome_class"] == "VERIFIED_PREFERRED_ACTION"]
            other_idxs = [i for i, c in enumerate(cs) if c["outcome_class"] != "VERIFIED_PREFERRED_ACTION"]
            for pi in pref_idxs:
                for oi in other_idxs:
                    pairs.append((cs[pi]["features_v3"], cs[oi]["features_v3"], 1.0))
        else:
            for pr in g.get("preference_pairs") or ():
                pi, oi = pr["pref_idx"], pr["other_idx"]
                kind = pr.get("pair_evidence_kind", "VERIFIED_COST_DOMINANCE")
                margin = float(pr.get("margin_obj") or 1.0)
                if kind == "VERIFIED_VS_PROVEN_DEAD_END":
                    wt = 1.5
                elif kind == "CENSORED_EFFORT_BOUND_DOMINANCE":
                    wt = 0.75
                else:
                    wt = min(2.0, 0.75 + 0.35 * max(0.0, margin))
                pairs.append((cs[pi]["features_v3"], cs[oi]["features_v3"], wt))
        if mode == "cost_value":
            best_obj = min((float(c["scalar_obj"]) for c in cs if c.get("scalar_obj") is not None), default=1.0)
            for c in cs:
                if c.get("scalar_obj") is not None:
                    # Utility = -log1p(scalar_obj - best_obj) in [-2.5, 0]
                    util = -math.log1p(max(0.0, float(c["scalar_obj"]) - best_obj))
                    val_targets.append((c["features_v3"], util, False))
                elif c["outcome_class"] == "BUDGET_EXHAUSTED_CONTINUATION":
                    # Censored: true continuation cost >= best_obj + 1.0 -> util <= -log1p(1.0)
                    bound_util = -math.log1p(1.0)
                    val_targets.append((c["features_v3"], bound_util, True))
    if extra_pairs:
        pairs.extend(extra_pairs)
    rng = random.Random(seed)
    rng.shuffle(pairs)
    rng.shuffle(val_targets)
    return pairs, val_targets


def _train_linear_policy(
    raw_vecs: list[list[float]],
    cols: list[int],
    pairs: list[tuple[list[float], list[float], float]],
    *,
    val_targets: list[tuple[list[float], float, bool]] = (),
    value_weight: float = 0.0,
    lr: float = 0.04,
    epochs: int = 36,
    l2: float = 1e-3,
    seed: int = 20261212,
    model_id: str = "axo-construction-policy-ms",
    model_version: str = "dev",
    feature_schema: str = P.POLICY_FEATURE_SCHEMA_V3,
) -> P.ConstructionPolicy:
    mean, std = _fit_norm(raw_vecs, cols)
    d = len(cols)
    w = [0.0] * d
    b = 0.0
    m_w = [0.0] * d
    v_w = [0.0] * d
    m_b = 0.0
    v_b = 0.0
    t_step = 0
    beta1, beta2, eps = 0.9, 0.999, 1e-8

    norm_pairs = [(_norm_vec(xp, cols, mean, std), _norm_vec(xo, cols, mean, std), wt) for xp, xo, wt in pairs]
    norm_vals = [(_norm_vec(xv, cols, mean, std), y, cens) for xv, y, cens in val_targets]
    rng = random.Random(seed)

    for _ep in range(epochs):
        idx_p = list(range(len(norm_pairs)))
        rng.shuffle(idx_p)
        for pi in idx_p:
            xp, xo, wt = norm_pairs[pi]
            diff = [xp[j] - xo[j] for j in range(d)]
            logit = sum(w[j] * diff[j] for j in range(d))
            p = _sigmoid(logit)
            g_scale = wt * (p - 1.0)
            t_step += 1
            b1_corr = 1.0 - beta1**t_step
            b2_corr = 1.0 - beta2**t_step
            for j in range(d):
                gj = g_scale * diff[j] + l2 * w[j]
                m_w[j] = beta1 * m_w[j] + (1.0 - beta1) * gj
                v_w[j] = beta2 * v_w[j] + (1.0 - beta2) * (gj * gj)
                w[j] -= lr * (m_w[j] / b1_corr) / (math.sqrt(v_w[j] / b2_corr) + eps)

        if value_weight > 0.0 and norm_vals:
            idx_v = list(range(len(norm_vals)))
            rng.shuffle(idx_v)
            for vi in idx_v:
                xv, y_t, is_cens = norm_vals[vi]
                pred = b + sum(w[j] * xv[j] for j in range(d))
                err = pred - y_t
                if is_cens:
                    # Lower bound on cost => upper bound on utility: penalize only if pred > y_t
                    if err <= 0.0:
                        continue
                t_step += 1
                b1_corr = 1.0 - beta1**t_step
                b2_corr = 1.0 - beta2**t_step
                g_b = value_weight * err
                m_b = beta1 * m_b + (1.0 - beta1) * g_b
                v_b = beta2 * v_b + (1.0 - beta2) * (g_b * g_b)
                b -= lr * (m_b / b1_corr) / (math.sqrt(v_b / b2_corr) + eps)
                for j in range(d):
                    gj = value_weight * err * xv[j] + l2 * w[j]
                    m_w[j] = beta1 * m_w[j] + (1.0 - beta1) * gj
                    v_w[j] = beta2 * v_w[j] + (1.0 - beta2) * (gj * gj)
                    w[j] -= lr * (m_w[j] / b1_corr) / (math.sqrt(v_w[j] / b2_corr) + eps)

    art = {
        "schema_version": P.POLICY_ARTIFACT_SCHEMA,
        "model_id": model_id,
        "model_version": model_version,
        "feature_schema": feature_schema,
        "feature_names": [P.V3_FEATURE_NAMES[c] for c in cols],
        "operator_contract": P.operator_contract_hash() if feature_schema == P.POLICY_FEATURE_SCHEMA else P.operator_contract_hash_v2(),
        "architecture": {"hidden": 0},
        "normalization": {"mean": mean, "std": std},
        "weights": {"b": b, "w": w},
    }
    art["weights_sha256"] = P.weights_payload_sha256(art)
    P.validate_policy_artifact(art)
    return P.ConstructionPolicy(artifact=art, file_sha256=art["weights_sha256"])


def _train_mlp_policy(
    raw_vecs: list[list[float]],
    cols: list[int],
    pairs: list[tuple[list[float], list[float], float]],
    *,
    hidden: int = 16,
    lr: float = 0.02,
    epochs: int = 36,
    l2: float = 1e-3,
    seed: int = 20261212,
    model_id: str = "axo-construction-policy-ms-mlp",
    model_version: str = "dev",
) -> P.ConstructionPolicy:
    mean, std = _fit_norm(raw_vecs, cols)
    d = len(cols)
    rng = random.Random(seed)
    scale1 = math.sqrt(1.0 / max(1, d))
    W1 = [[rng.gauss(0.0, scale1) for _ in range(d)] for _ in range(hidden)]
    b1 = [0.0] * hidden
    w2 = [rng.gauss(0.0, math.sqrt(1.0 / max(1, hidden))) for _ in range(hidden)]
    b2 = 0.0

    mW1 = [[0.0] * d for _ in range(hidden)]
    vW1 = [[0.0] * d for _ in range(hidden)]
    mb1 = [0.0] * hidden
    vb1 = [0.0] * hidden
    mw2 = [0.0] * hidden
    vw2 = [0.0] * hidden

    norm_pairs = [(_norm_vec(xp, cols, mean, std), _norm_vec(xo, cols, mean, std), wt) for xp, xo, wt in pairs]
    t_step = 0
    b1c, b2c, eps = 0.9, 0.999, 1e-8

    def fwd(x: list[float]) -> tuple[list[float], float]:
        hs = [math.tanh(b1[h] + sum(W1[h][j] * x[j] for j in range(d))) for h in range(hidden)]
        s = b2 + sum(w2[h] * hs[h] for h in range(hidden))
        return hs, s

    for _ep in range(epochs):
        idxs = list(range(len(norm_pairs)))
        rng.shuffle(idxs)
        for pi in idxs:
            xp, xo, wt = norm_pairs[pi]
            hp, sp = fwd(xp)
            ho, so = fwd(xo)
            p = _sigmoid(sp - so)
            gs = wt * (p - 1.0)
            t_step += 1
            c1 = 1.0 - b1c**t_step
            c2 = 1.0 - b2c**t_step
            for h in range(hidden):
                gw2 = gs * (hp[h] - ho[h]) + l2 * w2[h]
                dp = gs * w2[h] * (1.0 - hp[h] * hp[h])
                do = -gs * w2[h] * (1.0 - ho[h] * ho[h])
                gb1 = dp + do
                mw2[h] = b1c * mw2[h] + (1.0 - b1c) * gw2
                vw2[h] = b2c * vw2[h] + (1.0 - b2c) * (gw2 * gw2)
                w2[h] -= lr * (mw2[h] / c1) / (math.sqrt(vw2[h] / c2) + eps)

                mb1[h] = b1c * mb1[h] + (1.0 - b1c) * gb1
                vb1[h] = b2c * vb1[h] + (1.0 - b2c) * (gb1 * gb1)
                b1[h] -= lr * (mb1[h] / c1) / (math.sqrt(vb1[h] / c2) + eps)

                row = W1[h]
                mr = mW1[h]
                vr = vW1[h]
                for j in range(d):
                    gw1 = dp * xp[j] + do * xo[j] + l2 * row[j]
                    mr[j] = b1c * mr[j] + (1.0 - b1c) * gw1
                    vr[j] = b2c * vr[j] + (1.0 - b2c) * (gw1 * gw1)
                    row[j] -= lr * (mr[j] / c1) / (math.sqrt(vr[j] / c2) + eps)

    art = {
        "schema_version": P.POLICY_ARTIFACT_SCHEMA,
        "model_id": model_id,
        "model_version": model_version,
        "feature_schema": P.POLICY_FEATURE_SCHEMA_V3,
        "feature_names": [P.V3_FEATURE_NAMES[c] for c in cols],
        "operator_contract": P.operator_contract_hash_v2(),
        "architecture": {"hidden": hidden},
        "normalization": {"mean": mean, "std": std},
        "weights": {"W1": W1, "b1": b1, "w2": w2, "b2": b2},
    }
    art["weights_sha256"] = P.weights_payload_sha256(art)
    P.validate_policy_artifact(art)
    return P.ConstructionPolicy(artifact=art, file_sha256=art["weights_sha256"])


def _score_groups(pol: P.ConstructionPolicy, groups: list[dict[str, Any]], cols: list[int], *, m0_fallback_only: bool = False) -> dict[str, Any]:
    top1_hits = 0
    m0_sub_hits = 0
    m0_sub_total = 0
    pair_ok = 0
    pair_tot = 0
    mrr_sum = 0.0
    chosen_obj_ratios: list[float] = []
    for g in groups:
        cs = g["candidates"]
        if m0_fallback_only:
            scores = [-float(i) for i in range(len(cs))]
        else:
            xs = [[float(c["features_v3"][k]) for k in cols] for c in cs]
            scores = pol.score(xs)
        ranked = sorted(range(len(cs)), key=lambda i: (-scores[i], i))
        best_i = ranked[0]
        pref_set = {i for i, c in enumerate(cs) if c["outcome_class"] == "VERIFIED_PREFERRED_ACTION"}
        if best_i in pref_set:
            top1_hits += 1
        if not g.get("m0_first_is_preferred", True):
            m0_sub_total += 1
            if best_i in pref_set:
                m0_sub_hits += 1
        for r_idx, cand_i in enumerate(ranked, start=1):
            if cand_i in pref_set:
                mrr_sum += 1.0 / r_idx
                break
        best_verified_obj = min((float(c["scalar_obj"]) for c in cs if c.get("scalar_obj") is not None), default=1.0)
        ch_obj = cs[best_i].get("scalar_obj")
        if ch_obj is not None and best_verified_obj > 0:
            chosen_obj_ratios.append(float(ch_obj) / best_verified_obj)
        for pr in g.get("preference_pairs") or ():
            pair_tot += 1
            if scores[pr["pref_idx"]] > scores[pr["other_idx"]]:
                pair_ok += 1
    n = max(1, len(groups))
    return {
        "groups": len(groups),
        "top1": round(top1_hits / n, 4),
        "hard_m0_suboptimal_groups": m0_sub_total,
        "hard_m0_suboptimal_top1": round(m0_sub_hits / max(1, m0_sub_total), 4),
        "pairwise_acc": round(pair_ok / max(1, pair_tot), 4),
        "mrr": round(mrr_sum / n, 4),
        "mean_chosen_obj_ratio": round(sum(chosen_obj_ratios) / max(1, len(chosen_obj_ratios)), 4),
    }


def _make_family_folds(groups: list[dict[str, Any]], k: int = 5) -> list[int]:
    """Assign each group an OOF fold id in [0..k-1] keeping all same-family groups together."""
    fam_counts = collections.Counter(g["structural_family"] for g in groups)
    bins = [0] * k
    fam_to_fold: dict[str, int] = {}
    for fam, cnt in sorted(fam_counts.items(), key=lambda kv: (-kv[1], kv[0])):
        f = min(range(k), key=lambda idx: (bins[idx], idx))
        fam_to_fold[fam] = f
        bins[f] += cnt
    return [fam_to_fold[g["structural_family"]] for g in groups]


def _run_closed_loop_ms_dev(
    ms_dev_probs: list[dict[str, Any]],
    *,
    policy: P.ConstructionPolicy | None,
    guide_kwargs: dict[str, Any] | None = None,
    enable_multigoal_prereq_sharing: bool = False,
) -> dict[str, Any]:
    planner = DynamicConstructionPlanner(mode="v2")
    gk = dict(guide_kwargs or {})
    solved = 0
    verified = 0
    fp_exps: list[int] = []
    tot_exps: list[int] = []
    cand_evals: list[int] = []
    op_counts: list[int] = []
    aux_counts: list[int] = []
    shared_aux_mg: list[int] = []
    shared_intermed_mg: list[int] = []
    latencies: list[float] = []
    pol_calls = 0
    pol_skipped = 0
    fused_ms = 0.0

    for prob in ms_dev_probs:
        fr, gs = DS._item_problem_spec_to_input(prob)
        guide = P.PolicyGuide(policy=policy, **gk) if policy is not None else None
        b = SearchBudget(
            max_plans=3,
            max_depth=7,
            max_expanded_states=180,
            max_candidate_operators=600,
            max_wall_clock_ms=2000.0,
            enable_multigoal_prereq_sharing=enable_multigoal_prereq_sharing,
            **P.OPTIMIZED_S2_SEARCH_FLAGS,
        )
        t0 = time.perf_counter()
        if guide is not None:
            res = P.plan_with_policy_fallback(planner, policy_guide=guide, frame=fr, goal_specs=gs, budget=b)
        else:
            res = planner.plan(frame=fr, goal_specs=gs, budget=b)
        dt = (time.perf_counter() - t0) * 1000.0
        latencies.append(dt)
        st = res.telemetry or {}
        if res.status == "GOAL_VERIFIED" and res.best_plan is not None:
            solved += 1
            verified += 1
            op_counts.append(len(res.best_plan.proof_graph.nodes))
            aux_counts.append(sum(1 for o in res.best_plan.proof_graph.objects.values() if o.origin == "AUXILIARY_CONSTRUCTION"))
            if len(gs) >= 2:
                pg = res.best_plan.proof_graph
                aux_nodes = {
                    o.supporting_node_id
                    for o in pg.objects.values()
                    if o.origin == "AUXILIARY_CONSTRUCTION" and o.supporting_node_id
                }
                non_given_nodes = {nd.node_id for nd in pg.nodes if nd.node_type != "GIVEN" and nd.node_id not in set(pg.goal_node_ids)}
                nid_hits_aux: collections.Counter[str] = collections.Counter()
                nid_hits_intermed: collections.Counter[str] = collections.Counter()
                for gid in pg.goal_node_ids:
                    for cnid in set(trace_dependencies(pg, (gid,))):
                        if cnid in aux_nodes:
                            nid_hits_aux[cnid] += 1
                        if cnid in non_given_nodes:
                            nid_hits_intermed[cnid] += 1
                shared_aux_mg.append(sum(1 for c in nid_hits_aux.values() if c >= 2))
                shared_intermed_mg.append(sum(1 for c in nid_hits_intermed.values() if c >= 2))
        fp = st.get("first_plan_expanded_states") or st.get("expanded_states") or 0
        fp_exps.append(int(fp))
        tot_exps.append(int(st.get("expanded_states") or 0))
        cand_evals.append(int(st.get("candidate_operators_evaluated") or 0))
        if guide is not None:
            pol_calls += guide.calls
            pol_skipped += guide.skipped_calls
            fused_ms += guide.fused_extract_and_score_ms_total

    s_lat = sorted(latencies)
    p95 = s_lat[min(len(s_lat) - 1, int(0.95 * (len(s_lat) - 1)))] if s_lat else 0.0
    p50 = statistics.median(s_lat) if s_lat else 0.0
    return {
        "n": len(ms_dev_probs),
        "solved": solved,
        "verified": verified,
        "fp_exp_sum": sum(fp_exps),
        "fp_exp_mean": round(sum(fp_exps) / max(1, len(fp_exps)), 4),
        "tot_exp_sum": sum(tot_exps),
        "cand_eval_sum": sum(cand_evals),
        "mean_ops": round(sum(op_counts) / max(1, len(op_counts)), 4),
        "mean_aux": round(sum(aux_counts) / max(1, len(aux_counts)), 4),
        "mg_shared_aux_sum": sum(shared_aux_mg),
        "mg_shared_intermed_nodes_sum": sum(shared_intermed_mg),
        "p50_ms": round(p50, 3),
        "p95_ms": round(p95, 3),
        "policy_calls": pol_calls,
        "policy_skipped_calls": pol_skipped,
        "fused_policy_ms_total": round(fused_ms, 3),
    }


def _mine_policy_error_corrections(
    ms_groups: list[dict[str, Any]],
    folds: list[int],
    pol_l3_by_fold: list[P.ConstructionPolicy],
    compact_cols: list[int],
    dev_v6_probs: list[dict[str, Any]],
    ms_dev_probs: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Mine verified corrective preference groups strictly from DEV problems (`ms_dev` + `dev_v6`)."""
    v6_pol = P.load_policy_artifact(
        BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-v6-candidate.json"
    )
    v6_cols = [P.V3_FEATURE_INDEX[n] for n in v6_pol.artifact["feature_names"]]

    ms_error_records: list[dict[str, Any]] = []
    for g, f_id in zip(ms_groups, folds):
        cs = g["candidates"]
        scores_v6 = v6_pol.score([[c["features_v3"][k] for k in v6_cols] for c in cs])
        scores_l3 = pol_l3_by_fold[f_id].score([[c["features_v3"][k] for k in compact_cols] for c in cs])
        pref_set = {i for i, c in enumerate(cs) if c["outcome_class"] == "VERIFIED_PREFERRED_ACTION"}
        best_v6 = max(range(len(cs)), key=lambda i: (scores_v6[i], -i))
        best_l3 = max(range(len(cs)), key=lambda i: (scores_l3[i], -i))
        if best_v6 not in pref_set or best_l3 not in pref_set:
            pairs_here = []
            for pr in g.get("preference_pairs") or ():
                if pr["other_idx"] in (best_v6, best_l3) and pr["pref_idx"] in pref_set:
                    margin = float(pr.get("margin_obj") or 1.0)
                    pairs_here.append((cs[pr["pref_idx"]]["features_v3"], cs[pr["other_idx"]]["features_v3"], min(2.2, 1.0 + 0.4 * margin)))
            if pairs_here:
                ms_error_records.append({
                    "problem_id": g["problem_id"],
                    "structural_family": g["structural_family"],
                    "fold": f_id,
                    "source": "ms_dev_policy_error",
                    "v6_err": best_v6 not in pref_set,
                    "l3_err": best_l3 not in pref_set,
                    "pairs": pairs_here,
                })

    # Also mine dev_v6 states (strictly DEV families, zero overlap with ms_final_eval/ms_structural_holdout)
    ms_pids = {p["problem_id"] for p in ms_dev_probs}
    dev_v6_extra: list[dict[str, Any]] = []
    seen_state_sigs: set[str] = set()
    for prob in dev_v6_probs:
        pid = prob["problem_id"]
        if pid in ms_pids or prob.get("family") in DS.EVAL_FAMILIES:
            continue
        fr, gs = DS._item_problem_spec_to_input(prob)
        cur = make_initial_search_state(fr)
        with M.using(fr.chart_metric):
            unmet, cands = DS._mine_state_cands(cur, fr, gs)
            if len(cands) < 2:
                continue
            ss = cur.canonical_state_signature()
            if ss in seen_state_sigs:
                continue
            h = _compute_heuristic(cur, gs)
            feats_v3 = P.candidate_features_v3_batch(cur, fr.chart_metric, gs, unmet, cands, state_heuristic=h)
        scores_v6 = v6_pol.score([[fv[k] for k in v6_cols] for fv in feats_v3])
        # Rollout top-scored V6 candidate + top 4 alternatives under compatible budget
        order_eval = sorted(set([max(range(len(cands)), key=lambda i: (scores_v6[i], -i))] + list(range(min(4, len(cands))))))
        rolls: dict[int, float] = {}
        with M.using(fr.chart_metric):
            for ci in order_eval:
                sc = cands[ci]
                nx = _apply_candidate_step(
                    cur, fr,
                    operator_id=sc["operator_id"], input_id_map=sc["inputs"],
                    output_label_overrides=sc.get("overrides"), params=sc.get("params"),
                    pending_resolved_id=sc.get("pending_id"), origin=sc.get("origin", "AUXILIARY_CONSTRUCTION"),
                    learner_hint="", step_seq=1,
                )
                if nx is None:
                    continue
                rr = DS._rollout_child_bounded(cur, nx, fr, gs, max_expansions=48, max_cand_ops=160, max_depth=7)
                if rr["solved"]:
                    rolls[ci] = DS._scalar_objective(rr["math_cost"], rr["search_cost"], "primary")
        if len(rolls) >= 2:
            best_i = min(rolls, key=lambda i: (rolls[i], i))
            v6_i = max(range(len(cands)), key=lambda i: (scores_v6[i], -i))
            if v6_i in rolls and rolls[v6_i] > rolls[best_i] + 0.15:
                seen_state_sigs.add(ss)
                dev_v6_extra.append({
                    "problem_id": pid,
                    "structural_family": prob.get("family", "dev_v6"),
                    "source": "dev_v6_policy_error",
                    "pairs": [(feats_v3[best_i], feats_v3[v6_i], min(2.0, 1.0 + 0.35 * (rolls[v6_i] - rolls[best_i])))],
                })
    return ms_error_records, dev_v6_extra


def main() -> int:
    t0 = time.perf_counter()
    splits = json.loads(SPLITS_PATH.read_text(encoding="utf-8"))
    ds = json.loads(DEV_DATASET_PATH.read_text(encoding="utf-8"))
    ms_dev_probs: list[dict[str, Any]] = splits["ms_dev"]
    forbidden_ids = {p["problem_id"] for p in splits["ms_final_eval"]} | {p["problem_id"] for p in splits["ms_structural_holdout"]}
    assert not (forbidden_ids & {p["problem_id"] for p in ms_dev_probs})

    # 1. Re-extract V3 (141d) on all 109 ms_dev counterfactual groups + verify parity with stored V2
    ms_groups, max_v2_diff = _extract_ms_dev_v3(splits, ds)
    assert max_v2_diff < 1e-12, f"V2 parity mismatch on ms_dev: {max_v2_diff}"

    # Verify V1 29-op domain applicability vs V3 33-op domain
    v1_domain_groups = sum(
        1
        for g in ms_groups
        if all(c["operator_id"] in P.V1_OP_SET and (c.get("goal_kind") in (None, *P.V1_GOAL_SET)) for c in g["candidates"])
    )

    # 2. Replay VC57 with V3 & compare collision resolution across V1/V2_Base/V2_Compact/V2_Full/V3_Full
    hist_dir = Path(r"D:\tmp\axo-session2-model2-experience-learning")
    assert (hist_dir / "corrections/verified_corrections.jsonl").is_file(), hist_dir

    vc57_v3 = _replay_vc57_v3(hist_dir)
    v1_cols = [P.V3_FEATURE_INDEX[n] for n in P.FEATURE_NAMES]
    v2_base_cols = list(range(P._V2_G1_BASE))
    v6_ref = json.loads((BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-v6-candidate.json").read_text(encoding="utf-8"))
    v2_cmp_cols = [P.V3_FEATURE_INDEX[n] for n in v6_ref["feature_names"]]
    v2_full_cols = list(range(P.V2_FEATURE_DIM))
    v3_full_cols = list(range(P.V3_FEATURE_DIM))

    # 3. Select Compact V3 subset (< 130 dims) strictly on ms_dev
    v3_cmp_cols, v3_selection_info = _select_compact_v3_cols(ms_groups)
    assert v3_selection_info["strict_target_lt_130"], v3_selection_info

    vc57_col_audit = {
        "V1_86d": _collision_audit(vc57_v3, v1_cols, feat_key="features_v3", pref_mode="vc"),
        "V2_Base_104d": _collision_audit(vc57_v3, v2_base_cols, feat_key="features_v3", pref_mode="vc"),
        "V2_Compact_130d": _collision_audit(vc57_v3, v2_cmp_cols, feat_key="features_v3", pref_mode="vc"),
        "V2_Full_133d": _collision_audit(vc57_v3, v2_full_cols, feat_key="features_v3", pref_mode="vc"),
        "V3_Compact": _collision_audit(vc57_v3, v3_cmp_cols, feat_key="features_v3", pref_mode="vc"),
        "V3_Full_141d": _collision_audit(vc57_v3, v3_full_cols, feat_key="features_v3", pref_mode="vc"),
    }
    assert vc57_col_audit["V3_Full_141d"]["outcome_conflict_pairs"] == 0, vc57_col_audit["V3_Full_141d"]
    assert vc57_col_audit["V3_Compact"]["outcome_conflict_pairs"] == 0, vc57_col_audit["V3_Compact"]

    ms_col_audit = {
        "V1_86d": _collision_audit(ms_groups, v1_cols, feat_key="features_v3", pref_mode="ms"),
        "V2_Base_104d": _collision_audit(ms_groups, v2_base_cols, feat_key="features_v3", pref_mode="ms"),
        "V2_Compact_130d": _collision_audit(ms_groups, v2_cmp_cols, feat_key="features_v3", pref_mode="ms"),
        "V2_Full_133d": _collision_audit(ms_groups, v2_full_cols, feat_key="features_v3", pref_mode="ms"),
        "V3_Compact": _collision_audit(ms_groups, v3_cmp_cols, feat_key="features_v3", pref_mode="ms"),
        "V3_Full_141d": _collision_audit(ms_groups, v3_full_cols, feat_key="features_v3", pref_mode="ms"),
    }

    # 4. Phase E5-E6: Representation & Architecture 5-Fold Family-Grouped OOF CV on ms_dev
    folds = _make_family_folds(ms_groups, k=5)
    raw_vecs_all = [c["features_v3"] for g in ms_groups for c in g["candidates"]]

    rep_specs = [
        ("M0_ListOrder", None, 0),
        ("V1_86d_Linear", v1_cols, 0),
        ("V2_Base_104d_Linear", v2_base_cols, 0),
        ("V2_Compact_130d_Linear", v2_cmp_cols, 0),
        ("V2_Full_133d_Linear", v2_full_cols, 0),
        ("V3_Compact_Linear", v3_cmp_cols, 0),
        ("V3_Full_141d_Linear", v3_full_cols, 0),
        ("V3_Compact_MLP16", v3_cmp_cols, 16),
    ]

    rep_results: dict[str, Any] = {}
    for arm_name, cols, hid in rep_specs:
        if cols is None:
            rep_results[arm_name] = {
                "feature_dim": 0,
                "architecture": "deterministic_m0",
                "oof_5fold_family_grouped": _score_groups(None, ms_groups, [], m0_fallback_only=True),
                "closed_loop_ms_dev": _run_closed_loop_ms_dev(ms_dev_probs, policy=None),
            }
            continue

        oof_scores: dict[int, list[float]] = {}
        inf_t0 = time.perf_counter()
        n_scored = 0
        for f_id in range(5):
            tr_groups = [g for g, gf in zip(ms_groups, folds) if gf != f_id]
            va_indices = [idx for idx, gf in enumerate(folds) if gf == f_id]
            tr_vecs = [c["features_v3"] for g in tr_groups for c in g["candidates"]]
            tr_pairs, _ = _make_pair_examples(tr_groups, mode="counterfactual", seed=20261212 + f_id)
            if hid == 0:
                pol_f = _train_linear_policy(tr_vecs, cols, tr_pairs, lr=0.04, epochs=36, l2=1e-3, seed=20261212 + f_id)
            else:
                pol_f = _train_mlp_policy(tr_vecs, cols, tr_pairs, hidden=hid, lr=0.02, epochs=36, l2=1e-3, seed=20261212 + f_id)
            for idx in va_indices:
                xs = [[float(c["features_v3"][k]) for k in cols] for c in ms_groups[idx]["candidates"]]
                oof_scores[idx] = pol_f.score(xs)
                n_scored += len(xs)
        inf_ms_per_1k = (time.perf_counter() - inf_t0) * 1000.0 * 1000.0 / max(1, n_scored) if hid > 0 else 0.0

        # Compute OOF metrics directly from oof_scores
        t1 = h_t1 = h_tot = p_ok = p_tot = 0
        mrr_s = 0.0
        rat_s: list[float] = []
        for idx, g in enumerate(ms_groups):
            cs = g["candidates"]
            sc = oof_scores[idx]
            rk = sorted(range(len(cs)), key=lambda i: (-sc[i], i))
            ps = {i for i, c in enumerate(cs) if c["outcome_class"] == "VERIFIED_PREFERRED_ACTION"}
            if rk[0] in ps:
                t1 += 1
            if not g.get("m0_first_is_preferred", True):
                h_tot += 1
                if rk[0] in ps:
                    h_t1 += 1
            for r_i, ci in enumerate(rk, start=1):
                if ci in ps:
                    mrr_s += 1.0 / r_i
                    break
            b_obj = min((float(c["scalar_obj"]) for c in cs if c.get("scalar_obj") is not None), default=1.0)
            if cs[rk[0]].get("scalar_obj") is not None and b_obj > 0:
                rat_s.append(float(cs[rk[0]]["scalar_obj"]) / b_obj)
            for pr in g.get("preference_pairs") or ():
                p_tot += 1
                if sc[pr["pref_idx"]] > sc[pr["other_idx"]]:
                    p_ok += 1

        # Train full ms_dev model for in-sample closed-loop timing & search efficiency check
        full_pairs, _ = _make_pair_examples(ms_groups, mode="counterfactual", seed=20261212)
        if hid == 0:
            pol_full = _train_linear_policy(raw_vecs_all, cols, full_pairs, lr=0.04, epochs=36, l2=1e-3, seed=20261212)
        else:
            pol_full = _train_mlp_policy(raw_vecs_all, cols, full_pairs, hidden=hid, lr=0.02, epochs=36, l2=1e-3, seed=20261212)
        cl = _run_closed_loop_ms_dev(
            ms_dev_probs,
            policy=pol_full,
            guide_kwargs={"beta": 0.75, "first_plan_only": True, "stall_expansions": 36, "fast_linear_scoring": hid == 0, "skip_single_candidate": True},
        )
        rep_results[arm_name] = {
            "feature_dim": len(cols),
            "architecture": f"linear" if hid == 0 else f"mlp_tanh_{hid}",
            "oof_5fold_family_grouped": {
                "groups": len(ms_groups),
                "top1": round(t1 / len(ms_groups), 4),
                "hard_m0_suboptimal_groups": h_tot,
                "hard_m0_suboptimal_top1": round(h_t1 / max(1, h_tot), 4),
                "pairwise_acc": round(p_ok / max(1, p_tot), 4),
                "mrr": round(mrr_s / len(ms_groups), 4),
                "mean_chosen_obj_ratio": round(sum(rat_s) / max(1, len(rat_s)), 4),
            },
            "closed_loop_ms_dev": cl,
        }

    # 5. Phase F1-F5: Controlled Learning & Strict Data-Matched Correction Ablations (using V3_Compact_Linear)
    # Pre-train fold models of L3 to mine realistic out-of-fold policy errors without fold leakage
    l3_fold_pols: list[P.ConstructionPolicy] = []
    for f_id in range(5):
        tr_g = [g for g, gf in zip(ms_groups, folds) if gf != f_id]
        tr_v = [c["features_v3"] for g in tr_g for c in g["candidates"]]
        tr_p, _ = _make_pair_examples(tr_g, mode="counterfactual", seed=20261212 + f_id)
        l3_fold_pols.append(_train_linear_policy(tr_v, v3_cmp_cols, tr_p, lr=0.04, epochs=36, l2=1e-3, seed=20261212 + f_id))

    dev_v6_path = Path(r"D:\tmp\axo-session2-ms-intel")  # fallback load via V6 split helper
    sp_data = json.loads((hist_dir / "dataset" / "structured_problems.json").read_text(encoding="utf-8"))
    dev_v6_probs = [p for p in sp_data["problems"] if p.get("family") in DS.DEV_FAMILIES and p["problem_id"] not in forbidden_ids][:84]
    ms_err_recs, dev_v6_err_recs = _mine_policy_error_corrections(ms_groups, folds, l3_fold_pols, v3_cmp_cols, dev_v6_probs, ms_dev_probs)

    dev_v6_err_pairs = [pr for r in dev_v6_err_recs for pr in r["pairs"]]
    vc_dev_only = [g for g in vc57_v3 if g.get("structural_family") in DS.DEV_FAMILIES]
    vc_dev_pairs: list[tuple[list[float], list[float], float]] = []
    for g in vc_dev_only:
        cs = g["candidates"]
        prefs = [i for i, c in enumerate(cs) if c["label"] == "PREFERRED_VERIFIED"]
        others = [i for i, c in enumerate(cs) if c["label"] != "PREFERRED_VERIFIED"]
        for pi in prefs:
            for oi in others:
                vc_dev_pairs.append((cs[pi]["features_v3"], cs[oi]["features_v3"], 1.25))

    learning_arms: dict[str, Any] = {}
    for l_name in (
        "L1_Imitation_Trajectory",
        "L2_Imitation_Plus_DownstreamCost",
        "L3_Counterfactual_Pairwise_Base",
        "L4_Counterfactual_DataMatched_Control",
        "L5_Counterfactual_Plus_VerifiedCorrection",
        "L6_Counterfactual_Correction_Plus_DevReplay",
    ):
        oof_sc: dict[int, list[float]] = {}
        corr_pair_counts: list[int] = []
        base_pair_counts: list[int] = []
        for f_id in range(5):
            tr_g = [g for g, gf in zip(ms_groups, folds) if gf != f_id]
            va_i = [idx for idx, gf in enumerate(folds) if gf == f_id]
            tr_v = [c["features_v3"] for g in tr_g for c in g["candidates"]]

            if l_name == "L1_Imitation_Trajectory":
                tr_p, val_t = _make_pair_examples(tr_g, mode="imitation", seed=20261212 + f_id)
                vw = 0.0
            elif l_name == "L2_Imitation_Plus_DownstreamCost":
                tr_p, val_t = _make_pair_examples(tr_g, mode="cost_value", seed=20261212 + f_id)
                vw = 0.35
            elif l_name == "L3_Counterfactual_Pairwise_Base":
                tr_p, val_t = _make_pair_examples(tr_g, mode="counterfactual", seed=20261212 + f_id)
                vw = 0.0
            else:
                tr_p_base, val_t = _make_pair_examples(tr_g, mode="counterfactual", seed=20261212 + f_id)
                fold_corr = [pr for r in ms_err_recs if r["fold"] != f_id for pr in r["pairs"]] + dev_v6_err_pairs + vc_dev_pairs
                k_corr = len(fold_corr)
                corr_pair_counts.append(k_corr)
                base_pair_counts.append(len(tr_p_base))
                if l_name == "L4_Counterfactual_DataMatched_Control":
                    rng_dm = random.Random(20261212 + f_id)
                    extra = [rng_dm.choice(tr_p_base) for _ in range(k_corr)] if tr_p_base and k_corr > 0 else []
                elif l_name == "L5_Counterfactual_Plus_VerifiedCorrection":
                    extra = fold_corr
                else:  # L6: + DEV hard multi-goal replay pass
                    mg_hard = [g for g in tr_g if g.get("is_multi_goal") and not g.get("m0_first_is_preferred", True)]
                    mg_replay, _ = _make_pair_examples(mg_hard, mode="counterfactual", seed=20261300 + f_id)
                    extra = fold_corr + mg_replay
                tr_p, val_t = _make_pair_examples(tr_g, mode="counterfactual", seed=20261212 + f_id, extra_pairs=extra)
                vw = 0.0

            pol_f = _train_linear_policy(tr_v, v3_cmp_cols, tr_p, val_targets=val_t, value_weight=vw, lr=0.04, epochs=36, l2=1e-3, seed=20261212 + f_id)
            for idx in va_i:
                oof_sc[idx] = pol_f.score([[float(c["features_v3"][k]) for k in v3_cmp_cols] for c in ms_groups[idx]["candidates"]])

        t1 = h_t1 = h_tot = p_ok = p_tot = 0
        mrr_s = 0.0
        rat_s: list[float] = []
        for idx, g in enumerate(ms_groups):
            cs = g["candidates"]
            sc = oof_sc[idx]
            rk = sorted(range(len(cs)), key=lambda i: (-sc[i], i))
            ps = {i for i, c in enumerate(cs) if c["outcome_class"] == "VERIFIED_PREFERRED_ACTION"}
            if rk[0] in ps:
                t1 += 1
            if not g.get("m0_first_is_preferred", True):
                h_tot += 1
                if rk[0] in ps:
                    h_t1 += 1
            for r_i, ci in enumerate(rk, start=1):
                if ci in ps:
                    mrr_s += 1.0 / r_i
                    break
            b_obj = min((float(c["scalar_obj"]) for c in cs if c.get("scalar_obj") is not None), default=1.0)
            if cs[rk[0]].get("scalar_obj") is not None and b_obj > 0:
                rat_s.append(float(cs[rk[0]]["scalar_obj"]) / b_obj)
            for pr in g.get("preference_pairs") or ():
                p_tot += 1
                if sc[pr["pref_idx"]] > sc[pr["other_idx"]]:
                    p_ok += 1

        # Also train full-ms_dev model for this arm and measure closed-loop ms_dev
        all_corr = [pr for r in ms_err_recs for pr in r["pairs"]] + dev_v6_err_pairs + vc_dev_pairs
        base_full, val_full = _make_pair_examples(ms_groups, mode=("imitation" if l_name == "L1_Imitation_Trajectory" else "cost_value" if l_name == "L2_Imitation_Plus_DownstreamCost" else "counterfactual"), seed=20261212)
        vw_full = 0.35 if l_name == "L2_Imitation_Plus_DownstreamCost" else 0.0
        if l_name == "L4_Counterfactual_DataMatched_Control":
            rng_dm = random.Random(20261212)
            base_full = base_full + ([rng_dm.choice(base_full) for _ in range(len(all_corr))] if base_full and all_corr else [])
        elif l_name == "L5_Counterfactual_Plus_VerifiedCorrection":
            base_full = base_full + all_corr
        elif l_name == "L6_Counterfactual_Correction_Plus_DevReplay":
            mg_hard = [g for g in ms_groups if g.get("is_multi_goal") and not g.get("m0_first_is_preferred", True)]
            mg_replay, _ = _make_pair_examples(mg_hard, mode="counterfactual", seed=20261300)
            base_full = base_full + all_corr + mg_replay

        pol_arm_full = _train_linear_policy(raw_vecs_all, v3_cmp_cols, base_full, val_targets=val_full, value_weight=vw_full, lr=0.04, epochs=36, l2=1e-3, seed=20261212)
        cl_arm = _run_closed_loop_ms_dev(
            ms_dev_probs,
            policy=pol_arm_full,
            guide_kwargs={"beta": 0.75, "first_plan_only": True, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True},
        )
        learning_arms[l_name] = {
            "train_pairs_total": len(base_full),
            "oof_base_pairs_mean": round(sum(base_pair_counts) / max(1, len(base_pair_counts)), 1) if base_pair_counts else len(base_full),
            "oof_extra_pairs_mean": round(sum(corr_pair_counts) / max(1, len(corr_pair_counts)), 1) if corr_pair_counts else 0,
            "oof_5fold_family_grouped": {
                "groups": len(ms_groups),
                "top1": round(t1 / len(ms_groups), 4),
                "hard_m0_suboptimal_groups": h_tot,
                "hard_m0_suboptimal_top1": round(h_t1 / max(1, h_tot), 4),
                "pairwise_acc": round(p_ok / max(1, p_tot), 4),
                "mrr": round(mrr_s / len(ms_groups), 4),
                "mean_chosen_obj_ratio": round(sum(rat_s) / max(1, len(rat_s)), 4),
            },
            "closed_loop_ms_dev": cl_arm,
        }

    # Select best full ms_dev candidate artifact between L5 and L6 based on OOF hard_m0_suboptimal_top1 + closed-loop ms_dev fp_exp_sum
    best_arm = max(
        ("L5_Counterfactual_Plus_VerifiedCorrection", "L6_Counterfactual_Correction_Plus_DevReplay"),
        key=lambda k: (learning_arms[k]["oof_5fold_family_grouped"]["hard_m0_suboptimal_top1"], -learning_arms[k]["closed_loop_ms_dev"]["fp_exp_sum"]),
    )
    all_corr_final = [pr for r in ms_err_recs for pr in r["pairs"]] + dev_v6_err_pairs + vc_dev_pairs
    final_extra = list(all_corr_final)
    if best_arm == "L6_Counterfactual_Correction_Plus_DevReplay":
        mg_hard = [g for g in ms_groups if g.get("is_multi_goal") and not g.get("m0_first_is_preferred", True)]
        mg_replay, _ = _make_pair_examples(mg_hard, mode="counterfactual", seed=20261300)
        final_extra.extend(mg_replay)
    final_pairs, _ = _make_pair_examples(ms_groups, mode="counterfactual", seed=20261212, extra_pairs=final_extra)
    cand_pol = _train_linear_policy(
        raw_vecs_all,
        v3_cmp_cols,
        final_pairs,
        lr=0.04,
        epochs=36,
        l2=1e-3,
        seed=20261212,
        model_id="axo-construction-policy-ms",
        model_version="1-candidate",
        feature_schema=P.POLICY_FEATURE_SCHEMA_V3,
    )
    CANDIDATE_ARTIFACT_PATH.parent.mkdir(parents=True, exist_ok=True)
    CANDIDATE_ARTIFACT_PATH.write_text(json.dumps(cand_pol.artifact, indent=2), encoding="utf-8")
    cand_sha = _sha256_file(CANDIDATE_ARTIFACT_PATH)
    _ = P.load_policy_artifact(CANDIDATE_ARTIFACT_PATH, expected_sha256=cand_sha)

    # 6. Phase H3 + G6: Deterministic Multi-Goal Control & Adaptive Multi-Step Gate Calibration on ms_dev ONLY
    v5_pol = P.load_policy_artifact(BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json")
    v6_pol = P.load_policy_artifact(BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-v6-candidate.json")
    v5_kwargs = {"beta": 0.5, "first_plan_only": True, "stall_expansions": 24, "share_operator_results": True, "fast_linear_scoring": False, "skip_single_candidate": False}
    v6_kwargs = {"beta": 0.5, "first_plan_only": True, "stall_expansions": 24, "share_operator_results": True, "fast_linear_scoring": True, "skip_single_candidate": True}
    mg_gate_ablation = {
        "M0_Baseline": _run_closed_loop_ms_dev(ms_dev_probs, policy=None, enable_multigoal_prereq_sharing=False),
        "M0_Deterministic_MultigoalSharing": _run_closed_loop_ms_dev(ms_dev_probs, policy=None, enable_multigoal_prereq_sharing=True),
        "Adaptive_V5_ms_dev": _run_closed_loop_ms_dev(ms_dev_probs, policy=v5_pol, guide_kwargs=v5_kwargs),
        "Adaptive_V6_ms_dev": _run_closed_loop_ms_dev(ms_dev_probs, policy=v6_pol, guide_kwargs=v6_kwargs),
        "MS_V1_Ungated": _run_closed_loop_ms_dev(
            ms_dev_probs,
            policy=cand_pol,
            guide_kwargs={"beta": 0.75, "first_plan_only": True, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True},
        ),
        "MS_V1_LegacyAdaptivePostFilter": _run_closed_loop_ms_dev(
            ms_dev_probs,
            policy=cand_pol,
            guide_kwargs={"beta": 0.75, "first_plan_only": True, "stall_expansions": 24, "fast_linear_scoring": True, "skip_single_candidate": True, "adaptive_post_filter": True, "min_candidates": 2, "m0_ambiguity_margin": 0.15},
        ),
        "MS_V1_MultistepAdaptiveGate": _run_closed_loop_ms_dev(
            ms_dev_probs,
            policy=cand_pol,
            guide_kwargs={"beta": 0.75, "first_plan_only": True, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "multistep_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 0.25},
        ),
        "System_MultistepGate_Plus_MultigoalSharing": _run_closed_loop_ms_dev(
            ms_dev_probs,
            policy=cand_pol,
            guide_kwargs={"beta": 0.75, "first_plan_only": True, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "multistep_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 0.25},
            enable_multigoal_prereq_sharing=True,
        ),
    }

    # Verify Data-Matched Control diff
    l4_hard = learning_arms["L4_Counterfactual_DataMatched_Control"]["oof_5fold_family_grouped"]["hard_m0_suboptimal_top1"]
    l5_hard = learning_arms["L5_Counterfactual_Plus_VerifiedCorrection"]["oof_5fold_family_grouped"]["hard_m0_suboptimal_top1"]
    l4_fp = learning_arms["L4_Counterfactual_DataMatched_Control"]["closed_loop_ms_dev"]["fp_exp_sum"]
    l5_fp = learning_arms["L5_Counterfactual_Plus_VerifiedCorrection"]["closed_loop_ms_dev"]["fp_exp_sum"]
    corr_isolated_verdict = (
        "CORRECTION_GAIN_VERIFIED_BEYOND_DATA_MATCHED_CONTROL"
        if (l5_hard > l4_hard or l5_fp < l4_fp)
        else "NO_ISOLATED_CORRECTION_GAIN_OVER_DATA_MATCHED_CONTROL"
    )

    rep_report = {
        "schema_version": "model2-representation-and-value-ablation/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "split_boundary": "STRICTLY ms_dev (123 problems / 109 counterfactual groups) + read-only VC57 collision audit; ms_final_eval & ms_structural_holdout UNTOUCHED",
        "ms_dev_v2_reextract_max_abs_diff": max_v2_diff,
        "ms_dev_v1_domain_groups": v1_domain_groups,
        "ms_dev_total_groups": len(ms_groups),
        "compact_v3_selection": v3_selection_info,
        "vc57_collision_resolution": vc57_col_audit,
        "ms_dev_collision_taxonomy": ms_col_audit,
        "representation_and_architecture_ablation": rep_results,
    }
    learn_report = {
        "schema_version": "verified-learning-and-correction-results/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "split_boundary": "STRICTLY ms_dev (123) + DEV-family dev_v6 & VC_DEV_only; ZERO EVAL-family contamination",
        "corrective_mining_summary": {
            "ms_dev_policy_error_groups": len(ms_err_recs),
            "ms_dev_policy_error_pairs": sum(len(r["pairs"]) for r in ms_err_recs),
            "dev_v6_error_groups": len(dev_v6_err_recs),
            "dev_v6_error_pairs": len(dev_v6_err_pairs),
            "vc_dev_only_groups": len(vc_dev_only),
            "vc_dev_only_pairs": len(vc_dev_pairs),
        },
        "learning_arms_ablation": learning_arms,
        "data_matched_correction_isolation": {
            "l4_control_oof_hard_top1": l4_hard,
            "l5_correction_oof_hard_top1": l5_hard,
            "l4_control_ms_dev_fp_exp_sum": l4_fp,
            "l5_correction_ms_dev_fp_exp_sum": l5_fp,
            "verdict": corr_isolated_verdict,
        },
        "multigoal_and_adaptive_gate_ablation_ms_dev": mg_gate_ablation,
        "selected_research_candidate": {
            "selected_arm": best_arm,
            "artifact_path": str(CANDIDATE_ARTIFACT_PATH.relative_to(REPO_ROOT)).replace("\\", "/"),
            "model_id": cand_pol.model_id,
            "feature_schema": P.POLICY_FEATURE_SCHEMA_V3,
            "feature_dim": len(v3_cmp_cols),
            "artifact_bytes": CANDIDATE_ARTIFACT_PATH.stat().st_size,
            "artifact_sha256": cand_sha,
            "weights_sha256": cand_pol.artifact["weights_sha256"],
            "recommended_guide_kwargs": {
                "beta": 0.75,
                "first_plan_only": True,
                "stall_expansions": 36,
                "fast_linear_scoring": True,
                "skip_single_candidate": True,
                "multistep_adaptive_gate": True,
                "min_candidates": 2,
                "m0_ambiguity_margin": 0.25,
            },
        },
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }

    (RUN_DIR / "manifests").mkdir(parents=True, exist_ok=True)
    feat_manifest = {
        "schema_version": "ms-v1-feature-manifest/1",
        "feature_schema": P.POLICY_FEATURE_SCHEMA_V3,
        "full_v3_manifest": P.build_v3_feature_manifest(),
        "compact_v3_indices": v3_cmp_cols,
        "compact_v3_names": [P.V3_FEATURE_NAMES[i] for i in v3_cmp_cols],
        "compact_v3_dim": len(v3_cmp_cols),
    }
    (RUN_DIR / "manifests/ms_v1_feature_manifest.json").write_text(json.dumps(feat_manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    (RUN_DIR / "MODEL2_REPRESENTATION_AND_VALUE_ABLATION.json").write_text(json.dumps(rep_report, indent=2, ensure_ascii=False), encoding="utf-8")
    (RUN_DIR / "VERIFIED_LEARNING_AND_CORRECTION_RESULTS.json").write_text(json.dumps(learn_report, indent=2, ensure_ascii=False), encoding="utf-8")

    print(json.dumps({
        "v3_compact_dim": len(v3_cmp_cols),
        "vc57_v3_conflicts": vc57_col_audit["V3_Compact"]["outcome_conflict_pairs"],
        "rep_oof_hard_top1": {k: v["oof_5fold_family_grouped"]["hard_m0_suboptimal_top1"] for k, v in rep_results.items()},
        "learn_oof_hard_top1": {k: v["oof_5fold_family_grouped"]["hard_m0_suboptimal_top1"] for k, v in learning_arms.items()},
        "corr_verdict": corr_isolated_verdict,
        "mg_gate_ms_dev": {
            k: {
                "solved": v["solved"],
                "fp_exp_sum": v["fp_exp_sum"],
                "p50_ms": v["p50_ms"],
                "p95_ms": v["p95_ms"],
                "calls": v["policy_calls"],
                "skipped": v["policy_skipped_calls"],
                "shared_intermed": v["mg_shared_intermed_nodes_sum"],
            }
            for k, v in mg_gate_ablation.items()
        },
        "cand_sha256": cand_sha[:16],
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
