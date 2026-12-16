# -*- coding: utf-8 -*-
"""Workstream I: Pure-Stdlib Parity/Zero-Drift Check & Concrete Neuro-Symbolic Decision Traces."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import cinsl_common as CC  # noqa: E402


def main() -> None:
    dirs = CC.ensure_dirs()
    train_rcpt = json.loads((dirs["artifacts"] / "TRAINING_MANIFEST_AND_RECEIPTS.json").read_text(encoding="utf-8"))
    cand_rel = train_rcpt["selected_candidate"]["artifact_rel_path"]
    cand_path = CC.BACKEND_DIR / cand_rel
    cand_sha = train_rcpt["selected_candidate"]["artifact_sha256"]

    pol_neural = CC.POL.load_policy_artifact(cand_path, expected_sha256=cand_sha)
    pol_rel98 = CC.POL.load_policy_artifact(CC.BACKEND_DIR / CC.POL.UNIFIED_REL98_MODEL2_POLICY_PATH)
    pol_v5 = CC.POL.load_policy_artifact(CC.BACKEND_DIR / CC.POL.DEFAULT_MODEL2_POLICY_PATH)

    # 1. Verify exact score match vs mlp_forward (pure-stdlib zero drift across V5, Rel98, ResMLP16-Rel98)
    ds = json.loads((dirs["datasets"] / "cinsl_rel98_multipos_dataset.json").read_text(encoding="utf-8"))
    val_vecs_98 = [cd["features_98"] for g in ds["val_groups"] for cd in g["candidates"]]

    def _ref_forward(pol: Any, vec: list[float]) -> float:
        norm = pol.artifact["normalization"]
        mean, std = norm["mean"], norm["std"]
        xn = [(xi - mi) / si for xi, mi, si in zip(vec, mean, std)]
        return float(CC.POL.mlp_forward(pol.artifact["architecture"], pol.artifact["weights"], xn))

    max_rel98_drift = max(abs(a - _ref_forward(pol_rel98, v)) for a, v in zip(pol_rel98.score(val_vecs_98), val_vecs_98))
    max_neural_drift = max(abs(a - _ref_forward(pol_neural, v)) for a, v in zip(pol_neural.score(val_vecs_98), val_vecs_98))

    # V5 86D zero drift check
    dummy_v5 = [[float((i + j) % 5) * 0.25 for j in range(CC.POL.FEATURE_DIM)] for i in range(12)]
    max_v5_drift = max(abs(a - _ref_forward(pol_v5, v)) for a, v in zip(pol_v5.score(dummy_v5), dummy_v5))
    assert max_rel98_drift <= 1e-12 and max_neural_drift <= 1e-12 and max_v5_drift <= 1e-12

    # 2. Fault/NaN fallback safety test on PolicyGuide wrapping ResMLP16-Rel98
    class _NanWrap:
        artifact = pol_neural.artifact
        model_id = pol_neural.model_id
        _fast_hidden = 16
        def score(self, feats: list[list[float]]) -> list[float]:
            return [float("nan")] * len(feats)

    g_nan = CC.POL.PolicyGuide(policy=_NanWrap())
    nan_off = g_nan.offsets([[0.0] * 98])
    assert nan_off is None and g_nan.disabled_reason == "NON_FINITE_SCORES"

    # 3. Collect concrete decision traces across disjoint dev problems comparing M0 vs Rel98 vs ResMLP16-Rel98
    pools = CC.SRFRA.load_regression_pools()
    forb_ids = {str(x["case_id"]) for x in (list(pools["Holdout150"]) + CC.load_prospective_75() + CC.load_fresh56())}
    disjoint_dev = [c for c in pools["development_185"] if c.get("expected_positive", True) and str(c["case_id"]) not in forb_ids]

    pl = CC.DynamicConstructionPlanner(mode="v2")
    bd = CC.SearchBudget(**CC.CPPFV.BUDGET_COMMON, **CC.POL.SEARCH_ENGINES["optimized-s2-cinsl-symbolic"])
    gf_rel98 = CC.CPPFV.guide_factory(CC.CPPFV.REL98_PROFILE)
    gf_neural = CC.CPPFV.guide_factory("rel98_neural_candidate")

    decision_traces: list[dict[str, Any]] = []
    search_diffs: list[dict[str, Any]] = []
    for c in disjoint_dev:
        r_m0 = pl.plan(frame=c["frame"], goal_specs=c["goal_specs"], budget=bd, policy_guide=None)
        r_98 = pl.plan(frame=c["frame"], goal_specs=c["goal_specs"], budget=bd, policy_guide=gf_rel98())
        r_nn = pl.plan(frame=c["frame"], goal_specs=c["goal_specs"], budget=bd, policy_guide=gf_neural())
        e_m0 = r_m0.telemetry.get("expanded_states")
        e_98 = r_98.telemetry.get("expanded_states")
        e_nn = r_nn.telemetry.get("expanded_states")
        fp_m0 = r_m0.telemetry.get("first_plan_expanded_states")
        fp_98 = r_98.telemetry.get("first_plan_expanded_states")
        fp_nn = r_nn.telemetry.get("first_plan_expanded_states")
        if len({fp_m0, fp_98, fp_nn}) > 1 or len({e_m0, e_98, e_nn}) > 1:
            search_diffs.append({
                "case_id": c["case_id"],
                "goal_kinds": [g.goal_kind for g in c["goal_specs"]],
                "m0": {"fp": fp_m0, "exp": e_m0, "plans": len(r_m0.plans), "ops": list(r_m0.best_plan.operator_lineage) if r_m0.best_plan else []},
                "rel98_linear": {"fp": fp_98, "exp": e_98, "plans": len(r_98.plans), "ops": list(r_98.best_plan.operator_lineage) if r_98.best_plan else []},
                "resmlp16_neural": {"fp": fp_nn, "exp": e_nn, "plans": len(r_nn.plans), "ops": list(r_nn.best_plan.operator_lineage) if r_nn.best_plan else []},
                "answers_identical": (
                    (r_m0.best_plan.answer if r_m0.best_plan else None)
                    == (r_98.best_plan.answer if r_98.best_plan else None)
                    == (r_nn.best_plan.answer if r_nn.best_plan else None)
                ),
            })

    # Inspect state-level ranking differences on validation groups where Rel98 & ResMLP16 disagree on top-1
    for g in ds["val_groups"]:
        vecs = [cd["features_98"] for cd in g["candidates"]]
        s_lin = pol_rel98.score(vecs)
        s_nn = pol_neural.score(vecs)
        top_lin = max(range(len(s_lin)), key=lambda i: s_lin[i])
        top_nn = max(range(len(s_nn)), key=lambda i: s_nn[i])
        pos_set = {cd["idx"] for cd in g["candidates"] if cd.get("is_positive")}
        if top_lin != top_nn or (top_nn in pos_set and top_lin not in pos_set):
            decision_traces.append({
                "group_id": g["group_id"],
                "stage": g["stage"],
                "goal_kinds": g["goal_kinds"],
                "rel98_top1": {"idx": top_lin, "op": g["candidates"][top_lin]["operator_id"], "is_pos": top_lin in pos_set, "score": round(s_lin[top_lin], 4)},
                "resmlp16_top1": {"idx": top_nn, "op": g["candidates"][top_nn]["operator_id"], "is_pos": top_nn in pos_set, "score": round(s_nn[top_nn], 4)},
            })
        if len(decision_traces) >= 12:
            break

    report = {
        "schema_version": "cinsl-neuro-symbolic-decision-traces/1",
        "campaign_id": CC.RUN_ID,
        "zero_drift_verification": {
            "v5_shipped_max_abs_diff": max_v5_drift,
            "rel98_linear_max_abs_diff": max_rel98_drift,
            "resmlp16_neural_max_abs_diff": max_neural_drift,
            "nan_guard_reason": g_nan.disabled_reason,
            "v5_file_sha256_intact": CC.sha256_file(CC.BACKEND_DIR / CC.POL.DEFAULT_MODEL2_POLICY_PATH) == CC.POL.DEFAULT_MODEL2_POLICY_SHA256,
            "rel98_file_sha256_intact": CC.sha256_file(CC.BACKEND_DIR / CC.POL.UNIFIED_REL98_MODEL2_POLICY_PATH) == CC.POL.UNIFIED_REL98_MODEL2_POLICY_SHA256,
            "DEFAULT_MODEL2_POLICY_PROFILE": CC.POL.DEFAULT_MODEL2_POLICY_PROFILE,
        },
        "val_state_ranking_disagreements_sample": decision_traces,
        "disjoint_dev_search_trajectory_diffs_sample": search_diffs[:15],
    }
    out_p = dirs["artifacts"] / "NEURO_SYMBOLIC_DECISION_TRACES.json"
    CC.write_json_clean(out_p, report)
    print(json.dumps({
        "zero_drift": report["zero_drift_verification"],
        "val_disagreements": len(decision_traces),
        "search_diffs": len(search_diffs),
    }, indent=2))


if __name__ == "__main__":
    main()
