# -*- coding: utf-8 -*-
"""Cycle 2 tests: V5 schema/manifest, Stage A & Stage B context parity, invariances, artifact validation & planner wiring."""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import sys
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[3]
BACKEND = ROOT / "backend"
SCRIPTS = BACKEND / "scripts"
for p in (str(BACKEND), str(SCRIPTS)):
    if p not in sys.path:
        sys.path.insert(0, p)

import build_agci_benchmark_corpus as BG
import dcp_eval_core as DC
import run_agci_cycle1_symbolic_and_quality as C1
import run_agci_cycle2_representation_and_learning as C2
from app.simulation.construction import policy as P
from app.simulation.construction.planner import (
    DynamicConstructionPlanner,
    SearchBudget,
    _compute_heuristic,
)
from app.simulation.construction.state import make_initial_search_state

def _load_agci_splits() -> dict[str, Any]:
    root = os.environ.get("AXO_SESSION2_TMP_ROOT", "").strip()
    if not root:
        pytest.skip("Set AXO_SESSION2_TMP_ROOT to run external SS2 AGCI splits tests")
    path = Path(root) / "axo-session2-advanced-construction" / "splits" / "agci_splits.json"
    if not path.is_file():
        pytest.skip(f"External AGCI splits file not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def _make_probe_v5_artifact(*, cols: list[int], hidden: int = 0, tag: str = "probe") -> dict[str, Any]:
    d = len(cols)
    mean = [0.1 * ((i % 5) + 1) for i in range(d)]
    std = [0.7 + 0.1 * (i % 4) for i in range(d)]
    if hidden == 0:
        w = [0.04 * ((i % 9) - 4) + (0.05 if i == d - 1 else 0.0) for i in range(d)]
        # Make sure G7 cols have nonzero weights when present in cols
        full_set = {P.V5_FEATURE_INDEX[n] for n in P.V5_G7_NAMES}
        for li, ci in enumerate(cols):
            if ci in full_set:
                w[li] = 0.17 * ((li % 3) + 1)
        weights: dict[str, Any] = {"b": 0.125, "w": w}
    else:
        W1 = [[0.03 * (((r * 7 + c) % 11) - 5) for c in range(d)] for r in range(hidden)]
        b1 = [0.02 * (r - hidden // 2) for r in range(hidden)]
        w2 = [0.06 * ((r % 5) - 2) for r in range(hidden)]
        weights = {"W1": W1, "b1": b1, "w2": w2, "b2": -0.05}
    art: dict[str, Any] = {
        "schema_version": P.POLICY_ARTIFACT_SCHEMA,
        "model_id": f"v5-test-{tag}",
        "model_version": "0.0",
        "feature_schema": P.POLICY_FEATURE_SCHEMA_V5,
        "feature_names": [P.V5_FEATURE_NAMES[i] for i in cols],
        "operator_contract": P.operator_contract_hash_v2(),
        "trained_ops": sorted(P.OPERATOR_SPECS.keys()),
        "trained_goals": ["distance_point_plane", "angle_line_plane", "volume_polyhedron", "section_polygon"],
        "architecture": {"hidden": hidden},
        "normalization": {"mean": mean, "std": std},
        "weights": weights,
    }
    art["weights_sha256"] = P.weights_payload_sha256(art)
    return art


def test_v5_manifest_dimensions_and_artifact_validation() -> None:
    assert P.V5_FEATURE_DIM == 161
    assert len(P.V5_FEATURE_NAMES) == 161
    assert len(P.V5_RELATIONAL_FEATURE_NAMES) == 98
    manifest = P.build_v5_feature_manifest()
    assert len(manifest) == 161
    assert all(m["available_pre_execution"] is True for m in manifest)
    assert all(m["vertex_label_invariant"] is True for m in manifest)
    assert [m["name"] for m in manifest[P.V4_FEATURE_DIM:]] == list(P.V5_G7_NAMES)

    art_full = _make_probe_v5_artifact(cols=list(range(P.V5_FEATURE_DIM)), hidden=0, tag="full")
    art_rel = _make_probe_v5_artifact(cols=[P.V5_FEATURE_INDEX[n] for n in P.V5_RELATIONAL_FEATURE_NAMES], hidden=0, tag="rel")
    art_mlp = _make_probe_v5_artifact(cols=list(range(P.V5_FEATURE_DIM)), hidden=8, tag="mlp")
    P.validate_policy_artifact(art_full)
    P.validate_policy_artifact(art_rel)
    P.validate_policy_artifact(art_mlp)

    bad_contract = copy.deepcopy(art_full)
    bad_contract["operator_contract"] = "0000000000000000"
    bad_contract["weights_sha256"] = P.weights_payload_sha256(bad_contract)
    with pytest.raises(P.PolicyLoadError, match="INCOMPATIBLE_OPERATOR_CONTRACT"):
        P.validate_policy_artifact(bad_contract)

    bad_feat = copy.deepcopy(art_full)
    bad_feat["feature_names"][0] = "not_a_valid_feature"
    bad_feat["weights_sha256"] = P.weights_payload_sha256(bad_feat)
    with pytest.raises(P.PolicyLoadError, match="INCOMPATIBLE_FEATURE_SCHEMA"):
        P.validate_policy_artifact(bad_feat)

    bad_sha = copy.deepcopy(art_full)
    bad_sha["weights"]["b"] = 99.0
    with pytest.raises(P.PolicyLoadError, match="CHECKSUM_MISMATCH"):
        P.validate_policy_artifact(bad_sha)


@pytest.mark.external_evidence
def test_v5_fast_linear_and_mlp_parity_stage_a_and_stage_b() -> None:
    splits = _load_agci_splits()
    stage_contexts = [
        {
            "solutions_found": 0,
            "max_plans": 3,
            "expanded_states": 0,
            "max_expanded_states": 250,
            "accepted_op_counts": {},
            "accepted_method_families": (),
        },
        {
            "solutions_found": 1,
            "max_plans": 3,
            "expanded_states": 12,
            "max_expanded_states": 250,
            "accepted_op_counts": {"op.project_point_to_plane": 2, "op.midpoint_segment": 1},
            "accepted_method_families": ("skew_parallel_plane_transfer", "direct_projection_or_formula"),
        },
    ]

    full_cols = list(range(P.V5_FEATURE_DIM))
    rel_cols = [P.V5_FEATURE_INDEX[n] for n in P.V5_RELATIONAL_FEATURE_NAMES]
    pol_full = P.ConstructionPolicy(artifact=_make_probe_v5_artifact(cols=full_cols, hidden=0, tag="full"), file_sha256="t1")
    pol_rel = P.ConstructionPolicy(artifact=_make_probe_v5_artifact(cols=rel_cols, hidden=0, tag="rel"), file_sha256="t2")
    pol_mlp = P.ConstructionPolicy(artifact=_make_probe_v5_artifact(cols=full_cols, hidden=8, tag="mlp"), file_sha256="t3")

    tested = 0
    for sp in splits["agci_dev"]:
        if tested >= 6:
            break
        it = BG.hydrate_agci_spec(sp)
        fr, gs = it["frame"], it["goal_specs"]
        st = make_initial_search_state(fr)
        unmet, cands = C2._mine_cands_with_prereq(st, fr, gs)
        if len(cands) < 2:
            continue
        h_cur = _compute_heuristic(st, gs)
        for ctx in stage_contexts:
            feats_full = P.candidate_features_v5_batch(st, fr.chart_metric, gs, unmet, cands, state_heuristic=h_cur, stage_ctx=ctx)
            feats_rel = P.candidate_features_v5_batch(
                st, fr.chart_metric, gs, unmet, cands, state_heuristic=h_cur, active_cols=tuple(rel_cols), stage_ctx=ctx
            )
            for pol, cols, f_ref, fast_flag in (
                (pol_full, full_cols, feats_full, True),
                (pol_rel, rel_cols, feats_rel, True),
                (pol_mlp, full_cols, feats_full, False),
            ):
                s_dense = pol.score(f_ref)
                s_fast = pol.score_candidates_fast(st, fr.chart_metric, gs, unmet, cands, state_heuristic=h_cur, stage_ctx=ctx)
                assert max(abs(a - b) for a, b in zip(s_dense, s_fast)) <= 1e-9

                guide = P.PolicyGuide(
                    policy=pol,
                    beta=0.75,
                    fast_linear_scoring=fast_flag,
                    local_offset_only=True,
                    enforce_trained_domain_guard=False,
                )
                offs = guide.offsets_for_candidates(st, fr.chart_metric, gs, unmet, cands, state_heuristic=h_cur, stage_ctx=ctx)
                assert offs is not None
                ref_offs = guide.offsets(f_ref)
                assert max(abs(a - b) for a, b in zip(offs, ref_offs)) <= 1e-9
        tested += 1
    assert tested >= 4


@pytest.mark.external_evidence
def test_v5_invariances_stage_a_and_stage_b() -> None:
    splits = _load_agci_splits()
    stage_contexts = [
        None,
        {
            "solutions_found": 1,
            "max_plans": 3,
            "expanded_states": 9,
            "max_expanded_states": 250,
            "accepted_op_counts": {"op.intersect_planes": 1},
            "accepted_method_families": ("skew_common_perpendicular",),
        },
    ]
    checked = 0
    for sp in splits["agci_dev"]:
        if sp.get("spec_kind") not in ("custom_frame", "agci_custom"):
            continue
        it0 = BG.hydrate_agci_spec(sp)
        fr0, gs0 = it0["frame"], it0["goal_specs"]
        st0 = make_initial_search_state(fr0)
        unmet0, cands0 = C2._mine_cands_with_prereq(st0, fr0, gs0)
        if len(cands0) < 2:
            continue
        h0 = _compute_heuristic(st0, gs0)
        ren = C2._rename_state_and_cands(sp, cands0, fr0, gs0)
        it_sc = BG.hydrate_agci_spec(C1._scale_custom_frame_spec(sp, k=3))
        fr_sc, gs_sc = it_sc["frame"], it_sc["goal_specs"]
        st_sc = make_initial_search_state(fr_sc)
        unmet_sc, _ = C2._mine_cands_with_prereq(st_sc, fr_sc, gs_sc)
        h_sc = _compute_heuristic(st_sc, gs_sc)

        for ctx in stage_contexts:
            f0 = P.candidate_features_v5_batch(st0, fr0.chart_metric, gs0, unmet0, cands0, state_heuristic=h0, stage_ctx=ctx)
            f_sc = P.candidate_features_v5_batch(st_sc, fr_sc.chart_metric, gs_sc, unmet_sc, cands0, state_heuristic=h_sc, stage_ctx=ctx)
            assert max(abs(a - b) for r0, r1 in zip(f0, f_sc) for a, b in zip(r0, r1)) <= 1e-12

            perm = list(reversed(range(len(cands0))))
            f_perm = P.candidate_features_v5_batch(
                st0, fr0.chart_metric, gs0, unmet0, [cands0[i] for i in perm], state_heuristic=h0, stage_ctx=ctx
            )
            for pi, oi in enumerate(perm):
                assert max(abs(a - b) for a, b in zip(f_perm[pi], f0[oi])) <= 1e-12

            if ren is not None:
                fr_r, st_r, gs_r, cands_r = ren
                unmet_r, _ = C2._mine_cands_with_prereq(st_r, fr_r, gs_r)
                h_r = _compute_heuristic(st_r, gs_r)
                f_r = P.candidate_features_v5_batch(st_r, fr_r.chart_metric, gs_r, unmet_r, cands_r, state_heuristic=h_r, stage_ctx=ctx)
                assert max(abs(a - b) for r0, r1 in zip(f0, f_r) for a, b in zip(r0, r1)) <= 1e-12
        checked += 1
        if checked >= 5:
            break
    assert checked >= 3


@pytest.mark.external_evidence
def test_planner_passes_v5_stage_ctx_in_stage_a_and_stage_b() -> None:
    splits = _load_agci_splits()
    planner = DynamicConstructionPlanner(mode="v2")
    budget = SearchBudget(
        max_plans=3,
        max_depth=8,
        max_expanded_states=250,
        max_candidate_operators=600,
        max_wall_clock_ms=2000.0,
        **P.SEARCH_ENGINES["optimized-deep-prereq"],
    )
    pol_v5 = P.ConstructionPolicy(artifact=_make_probe_v5_artifact(cols=list(range(P.V5_FEATURE_DIM)), hidden=0, tag="e2e"), file_sha256="e2e")
    seen_ctxs: list[dict[str, Any]] = []
    tested_cases = 0
    matched = False

    class RecordingV5Guide(P.PolicyGuide):
        def offsets_for_candidates(self, state, chart_metric, goals, unmet_goals, cands, *, state_heuristic, goal_op_cache=None, n_siblings=None, state_sig=None, pts=None, stage_ctx=None):  # type: ignore[override]
            if stage_ctx is not None:
                seen_ctxs.append(dict(stage_ctx))
            return super().offsets_for_candidates(
                state, chart_metric, goals, unmet_goals, cands,
                state_heuristic=state_heuristic, goal_op_cache=goal_op_cache,
                n_siblings=n_siblings, state_sig=state_sig, pts=pts, stage_ctx=stage_ctx,
            )

    for sp in splits["agci_dev"]:
        it = BG.hydrate_agci_spec(sp)
        seen_ctxs.clear()
        guide = RecordingV5Guide(
            policy=pol_v5,
            beta=0.75,
            first_plan_only=False,
            fast_linear_scoring=True,
            local_offset_only=True,
            skip_single_candidate=False,
            calibrated_adaptive_gate=False,
            enforce_trained_domain_guard=False,
        )
        res_p = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=budget, policy_guide=guide)
        if res_p.status != "GOAL_VERIFIED" or len(res_p.plans) < 2:
            continue
        rep = DC.verify_all_returned_plans(
            it["frame"],
            it["goal_specs"],
            res_p,
            oracle_answers=it.get("oracle_answers"),
            check_scene3d=False,
        )
        assert rep["all_valid"] and rep["plans_failed"] == 0, rep
        tested_cases += 1
        if (
            any(c["solutions_found"] == 0 and c["accepted_op_counts"] == {} for c in seen_ctxs)
            and any(c["solutions_found"] >= 1 and len(c["accepted_op_counts"]) >= 1 for c in seen_ctxs)
            and guide.stage_a_calls >= 1
            and guide.stage_b_calls >= 1
        ):
            matched = True
            break

    assert tested_cases >= 1 and matched, f"No dev case triggered Stage A + Stage B V5 scoring (tested={tested_cases})"
