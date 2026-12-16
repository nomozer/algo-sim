# -*- coding: utf-8 -*-
"""Cycle 2: Multi-Goal Prerequisite Closure, Adaptive Symbolic Selector & Conditional Model 2 Learning."""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import random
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
import dcp_eval_core as DC  # noqa: E402
import evaluate_phase_f_model2_adoption as PF  # noqa: E402
import run_adaptive_cycle0_repro_and_option_b as C0  # noqa: E402
import run_agci_cycle1_symbolic_and_quality as C1  # noqa: E402
import run_agci_cycle2_representation_and_learning as C2  # noqa: E402
import run_model2_multistep_eval as EV  # noqa: E402
import train_and_ablate_multistep_policy as TR  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402

assert str(Path(P.__file__).resolve()).startswith(str(REPO_ROOT)), f"Wrong worktree import: {P.__file__}"

RUN_DIR = resolve_script_out_dir(f"deep-compositional-planning-geometry-failure-closure", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
MANIFESTS_DIR = RUN_DIR / "manifests"
TMP_ROOT = Path(r"D:\tmp\axo-session2-deep-compositional")
DCP_CKPT_DIR = TMP_ROOT / "checkpoints"
DCP_DS_PATH = TMP_ROOT / "datasets/dcp_train_v4_counterfactual.json"

_COMPOSITIONAL_GOAL_KINDS = frozenset({
    "angle_line_plane",
    "angle_plane_plane",
    "distance_skew_lines",
    "distance_planes",
    "section_area",
    "construct_section",
    "circumscribed_sphere_radius",
    "circumscribed_sphere_surface_area",
    "circumscribed_sphere_volume",
    "inscribed_sphere_radius",
    "inscribed_sphere_surface_area",
    "inscribed_sphere_volume",
})


def adaptive_symbolic_selector(frame: Any, goal_specs: tuple[Any, ...]) -> str:
    """Domain-invariant symbolic engine selector (ZERO case IDs, vertex labels, or oracle input)."""
    n_pend = len(getattr(frame, "pending_constructions", ()) or ())
    if n_pend >= 4:
        return "optimized-deep-prereq"
    if len(goal_specs) >= 2 or n_pend >= 1 or any(gs.goal_kind in _COMPOSITIONAL_GOAL_KINDS for gs in goal_specs):
        return "optimized-prereq"
    return "optimized"


def _eval_unbiased(
    planner: DynamicConstructionPlanner,
    items: list[dict[str, Any]],
    *,
    engine_selector: Any,
    raw_specs: dict[str, dict[str, Any]] | None = None,
    policy_obj: P.ConstructionPolicy | None = None,
    guide_kw: dict[str, Any] | None = None,
    baseline_rows: list[dict[str, Any]] | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    rows: list[dict[str, Any]] = []
    for it in items:
        cid = it["case_id"]
        exp_pos = bool(it.get("expected_positive", it.get("is_positive", True)))
        sp = raw_specs.get(cid) if raw_specs else None
        ora = sp.get("_oracle_answers") if sp else None
        eng = engine_selector(it["frame"], it["goal_specs"]) if callable(engine_selector) else str(engine_selector)
        budget = SearchBudget(
            max_plans=3,
            max_depth=8,
            max_expanded_states=250,
            max_candidate_operators=600,
            max_wall_clock_ms=2000.0,
            **P.SEARCH_ENGINES[eng],
        )
        t0 = time.perf_counter()
        if policy_obj is not None:
            pg_guide = P.PolicyGuide(policy=policy_obj, **(guide_kw or {}))
            res = P.plan_with_policy_fallback(
                planner,
                policy_guide=pg_guide,
                share_deadline=True,
                frame=it["frame"],
                goal_specs=it["goal_specs"],
                budget=budget,
            )
        else:
            res = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=budget)
        wall_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        rep = DC.verify_all_returned_plans(it["frame"], it["goal_specs"], res, oracle_answers=ora, check_scene3d=True)
        fb_meta = res.telemetry.get("policy_fallback") or {}
        total_exp = int(res.telemetry.get("expanded_states") or 0) + int(fb_meta.get("guided_expanded_states") or 0)
        rows.append(
            {
                "case_id": cid,
                "expected_positive": exp_pos,
                "engine_used": eng,
                "status": res.status,
                "failure_code": res.failure_code,
                "solved_valid": res.status == "GOAL_VERIFIED" and bool(rep["all_valid"]) and rep["plans_valid"] >= 1,
                "expanded_states": total_exp,
                "candidate_ops": int(res.telemetry.get("candidate_operators_evaluated") or 0),
                "first_plan_expanded": res.telemetry.get("first_plan_expanded_states"),
                "wall_ms": wall_ms,
                "plans_returned": rep["plans_returned"],
                "plans_replayed": rep["plans_replayed"],
                "plans_valid": rep["plans_valid"],
                "plans_failed": rep["plans_failed"],
            }
        )
    metrics = DC.compute_unbiased_arm_metrics(rows, baseline_rows=baseline_rows)
    return metrics, rows


def _train_dcp_checkpoint(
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
    seed: int = 20261231,
) -> dict[str, Any]:
    """Train & write candidate checkpoint strictly inside `D:\\tmp\\axo-session2-deep-compositional\\checkpoints`."""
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
        b1, b2, eps, l2 = 0.9, 0.999, 1e-8, 1e-3
        for _ in range(epochs):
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
        b1c, b2c, eps, l2 = 0.9, 0.999, 1e-8, 1e-3
        for _ in range(epochs):
            idxs = list(range(len(norm_pairs)))
            rng.shuffle(idxs)
            for pi in idxs:
                xp, xo, wt = norm_pairs[pi]
                hp = [math.tanh(b1v[h] + sum(W1[h][j] * xp[j] for j in range(d))) for h in range(hidden)]
                ho = [math.tanh(b1v[h] + sum(W1[h][j] * xo[j] for j in range(d))) for h in range(hidden)]
                sp = b2v + sum(w2[h] * hp[h] for h in range(hidden))
                so = b2v + sum(w2[h] * ho[h] for h in range(hidden))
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
        "model_id": f"axo-dcp-{tag}",
        "model_version": "dcp-c2",
        "feature_schema": schema_name,
        "feature_names": [full_names[c] for c in cols],
        "operator_contract": P.operator_contract_hash_v2(),
        "architecture": {"hidden": hidden},
        "normalization": {"mean": mean, "std": std},
        "weights": weights_dict,
    }
    art["weights_sha256"] = P.weights_payload_sha256(art)
    P.validate_policy_artifact(art)
    out_p = DCP_CKPT_DIR / f"{tag}.json"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    raw_bytes = (json.dumps(art, indent=2) + "\n").encode("utf-8")
    out_p.write_bytes(raw_bytes)
    return {
        "status": "VERIFIED",
        "path": str(out_p),
        "model_id": art["model_id"],
        "feature_schema": art["feature_schema"],
        "feature_dim": len(art["feature_names"]),
        "weights_sha256": art["weights_sha256"],
        "file_sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "operator_contract": art["operator_contract"],
        "hidden": hidden,
    }


def main() -> int:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    MANIFESTS_DIR.mkdir(parents=True, exist_ok=True)
    DCP_CKPT_DIR.mkdir(parents=True, exist_ok=True)
    DCP_DS_PATH.parent.mkdir(parents=True, exist_ok=True)

    hist_manifest = json.loads((MANIFESTS_DIR / "historical_checkpoints_manifest.json").read_text(encoding="utf-8"))
    gate_doc = json.loads((MANIFESTS_DIR / "preregistered_dcp_gates.json").read_text(encoding="utf-8"))
    splits = json.loads(BG.SPLITS_OUT.read_text(encoding="utf-8"))
    ad_splits = json.loads(BG.AD_SPLITS_PATH.read_text(encoding="utf-8"))
    ms_splits = json.loads(C0.MS_SPLITS_PATH.read_text(encoding="utf-8"))
    ms_cf_doc = json.loads(C2.MS_DEV_CF_PATH.read_text(encoding="utf-8"))

    # Strictly load frozen baselines via manifest-locked SHA verification (never self-hashing)
    pol_ms = DC.load_locked_policy(hist_manifest["checkpoints"]["MS_V1"])
    pol_93d = DC.load_locked_policy(hist_manifest["checkpoints"]["DomainAware_93d"])

    planner = DynamicConstructionPlanner(mode="v2")

    # ── Part A: Multi-Goal & Adaptive Applicability Closure ─────────────────
    mg_raw = {sp["problem_id"]: sp for sp in splits["agci_eval_multigoal_holdout"]}
    deep_raw = {sp["problem_id"]: sp for sp in splits["agci_eval_deep_construction"]}
    dev_raw = {sp["problem_id"]: sp for sp in splits["agci_dev"]}

    cohorts_a: dict[str, tuple[list[dict[str, Any]], dict[str, dict[str, Any]] | None]] = {
        "agci_eval_multigoal_holdout": ([BG.hydrate_agci_spec(sp) for sp in splits["agci_eval_multigoal_holdout"]], mg_raw),
        "agci_eval_deep_construction": ([BG.hydrate_agci_spec(sp) for sp in splits["agci_eval_deep_construction"]], deep_raw),
        "agci_dev": ([BG.hydrate_agci_spec(sp) for sp in splits["agci_dev"]], dev_raw),
        "Prospective_75": ([{**it, "expected_positive": True} for it in PF._load_p75_items()], None),
        "S2_48": ([{**it, "expected_positive": bool(it.get("is_positive", True))} for it in PF._load_s2_items()], None),
        "ms_structural_holdout": ([{**it, "expected_positive": bool(it.get("expected_positive", it.get("is_positive", True)))} for it in EV._hydrate_ms(ms_splits["ms_structural_holdout"])], None),
        "ms_final_eval": ([{**it, "expected_positive": bool(it.get("expected_positive", it.get("is_positive", True)))} for it in EV._hydrate_ms(ms_splits["ms_final_eval"])], None),
    }

    reuse_trained = (
        "--reuse-trained" in sys.argv[1:]
        and (RUN_DIR / "MULTIGOAL_PREREQUISITE_REGRESSION_CLOSURE.json").is_file()
        and DCP_DS_PATH.is_file()
        and (MANIFESTS_DIR / "dcp_checkpoints_manifest.json").is_file()
    )

    if reuse_trained:
        mg_loaded = json.loads((RUN_DIR / "MULTIGOAL_PREREQUISITE_REGRESSION_CLOSURE.json").read_text(encoding="utf-8"))
        part_a_results = mg_loaded["cohorts"]
    else:
        part_a_results = {}
        for cname, (items, raw_map) in cohorts_a.items():
            m_opt, rows_opt = _eval_unbiased(planner, items, engine_selector="optimized", raw_specs=raw_map)
            m_pr, rows_pr = _eval_unbiased(planner, items, engine_selector="optimized-prereq", raw_specs=raw_map, baseline_rows=rows_opt)
            m_dp, rows_dp = _eval_unbiased(planner, items, engine_selector="optimized-deep-prereq", raw_specs=raw_map, baseline_rows=rows_opt)
            m_ad, rows_ad = _eval_unbiased(planner, items, engine_selector=adaptive_symbolic_selector, raw_specs=raw_map, baseline_rows=rows_opt)
            assert m_opt["plans_failed_total"] == 0 and m_pr["plans_failed_total"] == 0 and m_dp["plans_failed_total"] == 0 and m_ad["plans_failed_total"] == 0
            part_a_results[cname] = {
                "M0_optimized": m_opt,
                "M0_optimized_prereq": m_pr,
                "M0_optimized_deep_prereq": m_dp,
                "M0_adaptive_symbolic_selector": m_ad,
                "adaptive_engine_counts": {
                    eng: sum(1 for r in rows_ad if r["engine_used"] == eng)
                    for eng in sorted({r["engine_used"] for r in rows_ad})
                },
            }

        # Verify AGCI_MG_PR3 100% closure & 0 plan loss
        assert part_a_results["agci_eval_multigoal_holdout"]["M0_optimized_prereq"]["positive_solved"] == part_a_results["agci_eval_multigoal_holdout"]["M0_optimized_prereq"]["positive_total"]
        assert part_a_results["agci_eval_multigoal_holdout"]["M0_optimized_deep_prereq"]["positive_solved"] == part_a_results["agci_eval_multigoal_holdout"]["M0_optimized_deep_prereq"]["positive_total"]
        assert len(part_a_results["agci_eval_multigoal_holdout"]["M0_optimized_prereq"]["plans_lost_cases"]) == 0
        assert len(part_a_results["agci_eval_multigoal_holdout"]["M0_adaptive_symbolic_selector"]["plans_lost_cases"]) == 0
        assert part_a_results["Prospective_75"]["M0_adaptive_symbolic_selector"]["positive_solved"] == 75
        assert part_a_results["S2_48"]["M0_adaptive_symbolic_selector"]["positive_solved"] == 34
        assert part_a_results["S2_48"]["M0_adaptive_symbolic_selector"]["negative_refused"] == 14

        mg_report = {
            "schema_version": "dcp-multigoal-closure/1",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "selector_rule": {
                "pending_count_ge_4": "optimized-deep-prereq",
                "multigoal_or_compositional_or_pending_ge_1": "optimized-prereq",
                "otherwise": "optimized",
            },
            "cohorts": part_a_results,
            "verdict": "MULTIGOAL_REGRESSION_CLOSED_AND_ADAPTIVE_SELECTOR_VALIDATED",
        }
        (RUN_DIR / "MULTIGOAL_PREREQUISITE_REGRESSION_CLOSURE.json").write_text(
            json.dumps(mg_report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )

    # ── Part B: Strict Anti-Leakage Counterfactual Mining & Model 2 Training ─
    train_specs = list(splits["agci_train"])
    dev_specs = list(splits["agci_dev"])
    f5_audit = C2._run_f5_invariance_audit(train_specs, dev_specs)
    assert f5_audit["f5_all_invariances_passed"], f"F5 invariance failed: {f5_audit}"
    assert int(f5_audit["pre_execution_leak_count"]) == 0

    if reuse_trained:
        ds_loaded = json.loads(DCP_DS_PATH.read_text(encoding="utf-8"))
        train_groups = ds_loaded["train_groups"]
        tr_summary = ds_loaded["train_summary"]
        ms_dev_count = int(ds_loaded["ms_dev_groups_count"])
        total_train_groups = len(train_groups) + ms_dev_count
        dcp_manifest = json.loads((MANIFESTS_DIR / "dcp_checkpoints_manifest.json").read_text(encoding="utf-8"))
        ckpt_specs = dcp_manifest["checkpoints"]
        total_pref_pairs = sum(len(g.get("preference_pairs") or ()) for g in train_groups) + sum(len(g.get("preference_pairs") or ()) for g in ms_cf_doc.get("groups") or ())
    else:
        train_groups, tr_summary = C2._collect_counterfactual_groups_agci(train_specs, "agci_train")
        ms_dev_groups = C2._reextract_ms_dev_v4(ms_splits, ms_cf_doc)
        ms_dev_count = len(ms_dev_groups)
        DCP_DS_PATH.write_text(
            json.dumps({"train_groups": train_groups, "train_summary": tr_summary, "ms_dev_groups_count": ms_dev_count}, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

        cols_v4_rel = [P.V4_FEATURE_INDEX[n] for n in P.V4_RELATIONAL_FEATURE_NAMES]
        cols_v4_full = list(range(P.V4_FEATURE_DIM))
        train_pool = train_groups + ms_dev_groups
        total_train_groups = len(train_pool)
        raw_vecs_v4 = [c["features_v4"] for g in train_pool for c in g["candidates"]]
        pairs_pair, _ = C2._make_pairs_by_key(train_pool, feat_key="features_v4", mode="pair", seed=20261231)
        pairs_comp, vals_comp = C2._make_pairs_by_key(train_pool, feat_key="features_v4", mode="composite", seed=20261231)
        total_pref_pairs = len(pairs_pair)

        ckpt_specs = {
            "DCP_V4_rel88_linear_pair": _train_dcp_checkpoint(
                tag="dcp_v4_rel88_linear_pair",
                raw_vecs=raw_vecs_v4,
                cols=cols_v4_rel,
                schema_name=P.POLICY_FEATURE_SCHEMA_V4,
                full_names=P.V4_FEATURE_NAMES,
                pairs=pairs_pair,
                val_targets=[],
            ),
            "DCP_V4_full151_linear_pair": _train_dcp_checkpoint(
                tag="dcp_v4_full151_linear_pair",
                raw_vecs=raw_vecs_v4,
                cols=cols_v4_full,
                schema_name=P.POLICY_FEATURE_SCHEMA_V4,
                full_names=P.V4_FEATURE_NAMES,
                pairs=pairs_pair,
                val_targets=[],
            ),
            "DCP_V4_full151_linear_composite": _train_dcp_checkpoint(
                tag="dcp_v4_full151_linear_composite",
                raw_vecs=raw_vecs_v4,
                cols=cols_v4_full,
                schema_name=P.POLICY_FEATURE_SCHEMA_V4,
                full_names=P.V4_FEATURE_NAMES,
                pairs=pairs_comp,
                val_targets=vals_comp,
                value_weight=0.35,
            ),
            "DCP_V4_full151_mlp16_pair": _train_dcp_checkpoint(
                tag="dcp_v4_full151_mlp16_pair",
                raw_vecs=raw_vecs_v4,
                cols=cols_v4_full,
                schema_name=P.POLICY_FEATURE_SCHEMA_V4,
                full_names=P.V4_FEATURE_NAMES,
                pairs=pairs_pair,
                val_targets=[],
                hidden=16,
                lr=0.02,
            ),
        }

        dcp_manifest = {
            "schema_version": "dcp-checkpoints-manifest/1",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "checkpoints": ckpt_specs,
        }
        (MANIFESTS_DIR / "dcp_checkpoints_manifest.json").write_text(
            json.dumps(dcp_manifest, indent=2) + "\n", encoding="utf-8"
        )
    loaded_dcp = {name: DC.load_locked_policy(entry) for name, entry in ckpt_specs.items()}

    # Closed-loop dev + 4 forgetting controls evaluation using identical engine (`optimized-deep-prereq`)
    dev_items = cohorts_a["agci_dev"][0]
    p75_items = cohorts_a["Prospective_75"][0]
    s2_items = cohorts_a["S2_48"][0]
    ad_rep_items = [BG.hydrate_agci_spec(sp) for sp in ad_splits["ad_fresh_representative"]]
    ad_hard_items = [BG.hydrate_agci_spec(sp) for sp in ad_splits["ad_fresh_hard"]]

    m0_dev, rows_m0_dev = _eval_unbiased(planner, dev_items, engine_selector="optimized-deep-prereq", raw_specs=dev_raw)
    ms_dev_m, _ = _eval_unbiased(planner, dev_items, engine_selector="optimized-deep-prereq", raw_specs=dev_raw, policy_obj=pol_ms, guide_kw=C1._MS_GUIDE_KW, baseline_rows=rows_m0_dev)
    f93_dev_m, _ = _eval_unbiased(planner, dev_items, engine_selector="optimized-deep-prereq", raw_specs=dev_raw, policy_obj=pol_93d, guide_kw=C1._MS_GUIDE_KW, baseline_rows=rows_m0_dev)

    # Forgetting baseline rows under M0_optimized_deep_prereq
    m0_p75, rows_m0_p75 = _eval_unbiased(planner, p75_items, engine_selector="optimized-deep-prereq")
    m0_s2, rows_m0_s2 = _eval_unbiased(planner, s2_items, engine_selector="optimized-deep-prereq")
    m0_ad_rep, rows_m0_ad_rep = _eval_unbiased(planner, ad_rep_items, engine_selector="optimized-deep-prereq")
    m0_ad_hard, rows_m0_ad_hard = _eval_unbiased(planner, ad_hard_items, engine_selector="optimized-deep-prereq")

    forgetting_floors = {
        "P75": {"min_pos": m0_p75["positive_solved"], "min_neg": 0, "base_rows": rows_m0_p75},
        "S2_48": {"min_pos": m0_s2["positive_solved"], "min_neg": m0_s2["negative_refused"], "base_rows": rows_m0_s2},
        "ad_fresh_representative": {"min_pos": m0_ad_rep["positive_solved"], "min_neg": m0_ad_rep["negative_refused"], "base_rows": rows_m0_ad_rep},
        "ad_fresh_hard": {"min_pos": m0_ad_hard["positive_solved"], "min_neg": m0_ad_hard["negative_refused"], "base_rows": rows_m0_ad_hard},
    }

    ms_noguard_kw = {**C1._MS_GUIDE_KW, "enforce_trained_domain_guard": False}
    candidate_arms: dict[str, tuple[P.ConstructionPolicy, dict[str, Any]]] = {
        name: (
            pol,
            (C1._MS_GUIDE_KW if ckpt_specs[name]["hidden"] == 0 else {**C1._MS_GUIDE_KW, "fast_linear_scoring": False}),
        )
        for name, pol in loaded_dcp.items()
    }
    candidate_arms["DCP_V4_rel88_linear_pair_noguard"] = (loaded_dcp["DCP_V4_rel88_linear_pair"], ms_noguard_kw)

    gate_spec = gate_doc["development_selection_gate"]
    candidate_reports: dict[str, Any] = {}
    promoted_candidates: list[str] = []

    for arm_name, (pol_c, g_kw) in candidate_arms.items():
        c_dev_m, _ = _eval_unbiased(
            planner, dev_items, engine_selector="optimized-deep-prereq", raw_specs=dev_raw, policy_obj=pol_c, guide_kw=g_kw, baseline_rows=rows_m0_dev
        )
        c_p75, _ = _eval_unbiased(planner, p75_items, engine_selector="optimized-deep-prereq", policy_obj=pol_c, guide_kw=g_kw, baseline_rows=rows_m0_p75)
        c_s2, _ = _eval_unbiased(planner, s2_items, engine_selector="optimized-deep-prereq", policy_obj=pol_c, guide_kw=g_kw, baseline_rows=rows_m0_s2)
        c_ad_rep, _ = _eval_unbiased(planner, ad_rep_items, engine_selector="optimized-deep-prereq", policy_obj=pol_c, guide_kw=g_kw, baseline_rows=rows_m0_ad_rep)
        c_ad_hard, _ = _eval_unbiased(planner, ad_hard_items, engine_selector="optimized-deep-prereq", policy_obj=pol_c, guide_kw=g_kw, baseline_rows=rows_m0_ad_hard)

        forg_ctrl = {
            "P75": {**c_p75, "min_positive_solved": forgetting_floors["P75"]["min_pos"], "min_negative_refused": 0},
            "S2_48": {**c_s2, "min_positive_solved": forgetting_floors["S2_48"]["min_pos"], "min_negative_refused": forgetting_floors["S2_48"]["min_neg"]},
            "ad_fresh_representative": {**c_ad_rep, "min_positive_solved": forgetting_floors["ad_fresh_representative"]["min_pos"], "min_negative_refused": forgetting_floors["ad_fresh_representative"]["min_neg"]},
            "ad_fresh_hard": {**c_ad_hard, "min_positive_solved": forgetting_floors["ad_fresh_hard"]["min_pos"], "min_negative_refused": forgetting_floors["ad_fresh_hard"]["min_neg"]},
        }
        gate_res = DC.evaluate_promotion_gate(c_dev_m, m0_dev, ms_dev_m, f93_dev_m, forg_ctrl, f5_audit, gate_spec)
        if gate_res["promote"]:
            promoted_candidates.append(arm_name)
        candidate_reports[arm_name] = {
            "agci_dev": c_dev_m,
            "forgetting_controls": {"P75": c_p75, "S2_48": c_s2, "ad_fresh_representative": c_ad_rep, "ad_fresh_hard": c_ad_hard},
            "promotion_gate": gate_res,
        }

    if promoted_candidates:
        selected_model2_verdict = f"PROMOTE_OPT_IN_RESEARCH_PROFILE:{promoted_candidates[0]}"
    else:
        best_frozen = "DomainAware_93d" if f93_dev_m["all_attempt_mean_expanded"] <= ms_dev_m["all_attempt_mean_expanded"] else "MS_V1"
        selected_model2_verdict = f"NO_REPRODUCIBLE_LEARNING_GAIN ({best_frozen} remains preferred on frozen checkpoints)"

    ml_report = {
        "schema_version": "dcp-model2-learning-results/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "strict_train_dev_boundary": "ZERO_AGCI_EVAL_ROWS_IN_MINING_OR_TRAINING",
        "f5_invariance_audit": f5_audit,
        "counterfactual_collection": {
            "agci_train_summary": tr_summary,
            "ms_dev_groups_reextracted": ms_dev_count,
            "total_train_groups": total_train_groups,
            "total_preference_pairs": total_pref_pairs,
        },
        "agci_dev_baselines": {
            "M0_optimized_deep_prereq": m0_dev,
            "Frozen_MS_V1": ms_dev_m,
            "Frozen_DomainAware_93d": f93_dev_m,
        },
        "forgetting_m0_floors": {
            "P75": m0_p75,
            "S2_48": m0_s2,
            "ad_fresh_representative": m0_ad_rep,
            "ad_fresh_hard": m0_ad_hard,
        },
        "candidates": candidate_reports,
        "promoted_candidates": promoted_candidates,
        "verdict": selected_model2_verdict,
    }
    (RUN_DIR / "MODEL2_COMPOSITIONAL_LEARNING_RESULTS.json").write_text(
        json.dumps(ml_report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    print("CYCLE 2 COMPLETE:")
    print(f"  MG_PR3_eval_mg: prereq={part_a_results['agci_eval_multigoal_holdout']['M0_optimized_prereq']['positive_solved']}/{part_a_results['agci_eval_multigoal_holdout']['M0_optimized_prereq']['positive_total']} adaptive={part_a_results['agci_eval_multigoal_holdout']['M0_adaptive_symbolic_selector']['positive_solved']}")
    print(f"  Dev baselines: M0={m0_dev['all_attempt_mean_expanded']} MS_V1={ms_dev_m['all_attempt_mean_expanded']} 93d={f93_dev_m['all_attempt_mean_expanded']}")
    for cname, cr in candidate_reports.items():
        print(f"  {cname:36s}: exp={cr['agci_dev']['all_attempt_mean_expanded']} promote={cr['promotion_gate']['promote']} failed={cr['promotion_gate']['failed_checks']}")
    print(f"  VERDICT: {selected_model2_verdict}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
