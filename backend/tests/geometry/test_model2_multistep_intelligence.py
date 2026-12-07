# -*- coding: utf-8 -*-
"""Learning-specific regressions (`Phase K2`), V5 mixed-domain fallback hardening,
V3 dense-vs-sparse parity, geometric invariances, VC57 conflict closure,
per-search PolicyGuide cache isolation, multi-goal reuse & adaptive gate tests."""
from __future__ import annotations

from fractions import Fraction
import json
import math
from pathlib import Path

import pytest

from app.simulation.construction import objects as OBJ
from app.simulation.construction import policy as P
from app.simulation.construction.operators import GoalSpec
from app.simulation.construction.planner import (
    DynamicConstructionPlanner,
    SearchBudget,
    _apply_candidate_step,
    _collect_typed_views,
    _compute_heuristic,
    _generate_candidates,
)
from app.simulation.construction.state import (
    InitialGeometryFrame,
    PendingConstruction,
    build_initial_frame,
    make_initial_search_state,
)
from app.simulation.construction.verifier import verify_full_proof_and_scene
from app.simulation.geometry import exact as E
from app.simulation.geometry import metric as M
from app.simulation.geometry import section as S

REPO_ROOT = Path(__file__).resolve().parents[3]
V5_PATH = REPO_ROOT / "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json"
V6_PATH = REPO_ROOT / "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v6-candidate.json"
MS_CAND_PATH = REPO_ROOT / "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-ms-v1-candidate.json"


PROSP75_PATH = REPO_ROOT / "docs/evaluation/geometry/runs/local-native-finalization-learned-policy-adoption/PROSPECTIVE_75_CONSTRUCTION_BENCHMARK.json"


def _load_p75_frame(cid: str) -> tuple[InitialGeometryFrame, tuple[GoalSpec, ...]]:
    raw = json.loads(PROSP75_PATH.read_text(encoding="utf-8"))
    cases = {c["case_id"]: c for c in (raw.get("problems") or raw.get("cases") or raw)}
    c = cases[cid]
    pends = [
        PendingConstruction(p["req_id"], p["operator_id"], p["output_label"], dict(p["input_refs"]), dict(p.get("params") or {}))
        for p in (c.get("pending") or ())
    ]
    fr = build_initial_frame(
        case_id=c["case_id"],
        problem_text=c["problem_text"],
        solid_spec=c["solid_spec"],
        chart_premises=c["chart_premises"],
        pending_constructions=pends,
        length_unit=c.get("length_unit", "a"),
    )
    gs = tuple(GoalSpec(g["goal_kind"], dict(g["operands"]), g.get("length_unit", "a")) for g in c["goal_specs"])
    return fr, gs


def _sample_cuboid_frame() -> tuple[InitialGeometryFrame, tuple[GoalSpec, ...]]:
    return _load_p75_frame("P75_06_skew_cuboid")


def _sample_reg_sq_pyramid_frame() -> tuple[InitialGeometryFrame, tuple[GoalSpec, ...]]:
    return _load_p75_frame("P75_47_mg_rtri")


def _transform_frame(
    fr: InitialGeometryFrame,
    *,
    rename_map: dict[str, str] | None = None,
    mat_p: tuple[tuple[Fraction, Fraction, Fraction], ...] | None = None,
    mat_cov: tuple[tuple[Fraction, Fraction, Fraction], ...] | None = None,
    shift: E.Vec3 | None = None,
    new_metric: M.Metric | None = None,
) -> InitialGeometryFrame:
    rm = rename_map or {}

    def rn(x):
        if isinstance(x, str) and x in rm:
            return rm[x]
        if isinstance(x, tuple):
            return tuple(rn(y) for y in x)
        return x

    def mm(m, v: E.Vec3) -> E.Vec3:
        if m is None:
            return v
        return E.Vec3(
            m[0][0] * v.x + m[0][1] * v.y + m[0][2] * v.z,
            m[1][0] * v.x + m[1][1] * v.y + m[1][2] * v.z,
            m[2][0] * v.x + m[2][1] * v.y + m[2][2] * v.z,
        )

    def xform_pt(p: E.Vec3) -> E.Vec3:
        v = p
        if shift is not None:
            v = E.Vec3(v.x + shift.x, v.y + shift.y, v.z + shift.z)
        return mm(mat_p, v)

    pts = {rn(k): xform_pt(v) for k, v in fr.points.items()}
    lines = {k: E.Line3(point=xform_pt(v.point), direction=mm(mat_p, v.direction)) for k, v in fr.lines.items()}
    segs = {k: E.Segment3(point_a=xform_pt(v.point_a), point_b=xform_pt(v.point_b)) for k, v in fr.segments.items()}
    planes = {k: E.Plane3(point=xform_pt(v.point), normal=mm(mat_cov if mat_cov is not None else mat_p, v.normal)) for k, v in fr.planes.items()}
    poly = fr.polyhedron
    if poly is not None:
        poly = type(poly)(vertices=tuple(xform_pt(v) for v in poly.vertices), faces=poly.faces)

    ck_map: dict[str, str] = {}
    for k, v in fr.points.items():
        ck_map[OBJ.canonical_point_key(v)] = OBJ.canonical_point_key(pts[rn(k)])
    for k, v in fr.lines.items():
        ck_map[OBJ.canonical_line_key(v)] = OBJ.canonical_line_key(lines[k])
    for k, v in fr.segments.items():
        ck_map[OBJ.canonical_segment_key(v)] = OBJ.canonical_segment_key(segs[k])
    for k, v in fr.planes.items():
        ck_map[OBJ.canonical_plane_key(v)] = OBJ.canonical_plane_key(planes[k])

    def map_rel(x):
        if isinstance(x, str):
            return ck_map.get(x, rn(x))
        if isinstance(x, tuple):
            return tuple(map_rel(y) for y in x)
        return x

    gm = new_metric if new_metric is not None else fr.chart_metric
    return InitialGeometryFrame(
        case_id=fr.case_id,
        problem_text=fr.problem_text,
        length_unit=fr.length_unit,
        chart_metric=gm,
        chart_metric_strs=tuple(tuple(str(x) for x in row) for row in gm.g),
        points=pts,
        lines=lines,
        segments=segs,
        planes=planes,
        polyhedron=poly,
        given_relations=tuple(map_rel(r) for r in fr.given_relations),
        source_fact_refs=dict(fr.source_fact_refs),
        pending_constructions=fr.pending_constructions,
        spheres=fr.spheres,
        curved_solids=fr.curved_solids,
    )


def test_v5_mixed_domain_switches_cleanly_to_m0() -> None:
    v5_pol = P.load_policy_artifact(V5_PATH)
    guide = P.PolicyGuide(policy=v5_pol, beta=0.5, first_plan_only=True, stall_expansions=24)
    fr, gs = _sample_cuboid_frame()
    st = make_initial_search_state(fr)
    mixed_goals = (*gs, GoalSpec("inscribed_sphere_radius", {"solid": "S"}, "a"))
    fake_cands = [
        {"operator_id": "op.project_point_to_line", "inputs": {"point": "A'", "line": "ln_B_D"}, "goal_kind": "distance_point_line", "origin": "AUXILIARY_CONSTRUCTION"},
        {"operator_id": "op.inscribed_sphere_polyhedron", "inputs": {"solid": "s_0"}, "goal_kind": "inscribed_sphere_radius", "origin": "DERIVED_OBJECT"},
    ]
    offs = guide.offsets_for_candidates(st, fr.chart_metric, mixed_goals, list(mixed_goals), fake_cands, state_heuristic=1.0)
    assert offs is None
    assert guide.disabled_reason == "SWITCH_TO_M0_OUT_OF_V1_DOMAIN"
    assert guide.skip_reasons.get("out_of_v1_action_domain", 0) >= 1


def test_v3_dense_vs_fast_parity_and_per_search_cache_isolation() -> None:
    assert MS_CAND_PATH.is_file()
    cand_pol = P.load_policy_artifact(MS_CAND_PATH)
    cols = cand_pol._v2_cols
    assert cand_pol._is_v3 and len(cols) < 130

    fr1, gs1 = _sample_cuboid_frame()
    fr2, gs2 = _sample_reg_sq_pyramid_frame()
    max_diff = 0.0
    for fr, gs in ((fr1, gs1), (fr2, gs2)):
        st = make_initial_search_state(fr)
        with M.using(fr.chart_metric):
            for si in range(4):
                if not st.pending:
                    break
                tc = _generate_candidates(st, fr, gs[0], mode="v2", typed_views=_collect_typed_views(st))
                st = _apply_candidate_step(
                    st,
                    fr,
                    operator_id=tc[0]["operator_id"],
                    input_id_map=tc[0]["inputs"],
                    output_label_overrides=tc[0].get("overrides"),
                    params=tc[0].get("params"),
                    pending_resolved_id=tc[0].get("pending_id"),
                    origin=tc[0].get("origin", "AUXILIARY_CONSTRUCTION"),
                    learner_hint="",
                    step_seq=si + 1,
                )
                assert st is not None
            tv = _collect_typed_views(st)
            cands = _generate_candidates(st, fr, gs[0], mode="v2", typed_views=tv)
            assert len(cands) >= 2
            h = _compute_heuristic(st, gs)
            feats = P.candidate_features_v3_batch(st, fr.chart_metric, gs, list(gs), cands, state_heuristic=h, active_cols=cols)
            s_dense = cand_pol.score(feats)
            g_dense = P.PolicyGuide(policy=cand_pol, beta=0.75, fast_linear_scoring=False)
            g_fast = P.PolicyGuide(policy=cand_pol, beta=0.75, fast_linear_scoring=True)
            s_fast = cand_pol.score_candidates_fast(
                st, fr.chart_metric, gs, list(gs), cands,
                state_heuristic=h, topo_cache=g_fast._state_topo_cache, goal_target_cache=g_fast._goal_target_cache,
            )
            for a, b in zip(s_dense, s_fast):
                max_diff = max(max_diff, abs(a - b))
            offs_d = g_dense.offsets_for_candidates(st, fr.chart_metric, gs, list(gs), cands, state_heuristic=h)
            offs_f = g_fast.offsets_for_candidates(st, fr.chart_metric, gs, list(gs), cands, state_heuristic=h)
            assert offs_d is not None and offs_f is not None
            for a, b in zip(offs_d, offs_f):
                max_diff = max(max_diff, abs(a - b))
            assert g_fast.fused_extract_and_score_ms_total > 0.0
            assert not cand_pol._state_topo_cache and not cand_pol._goal_target_cache
    assert max_diff < 1e-12


def test_v3_g5_four_geometric_invariances() -> None:
    fr, gs = _sample_cuboid_frame()
    st0 = make_initial_search_state(fr)
    tv0 = _collect_typed_views(st0)
    with M.using(fr.chart_metric):
        c0 = _generate_candidates(st0, fr, gs[0], mode="v2", typed_views=tv0)
        f0 = P.candidate_features_v3_batch(st0, fr.chart_metric, gs, list(gs), c0, state_heuristic=_compute_heuristic(st0, gs))
    base = {(c["operator_id"], tuple(sorted((k, v) for k, v in c["inputs"].items()))): row[133:] for c, row in zip(c0, f0)}

    # 1. Vertex renaming
    rm = {k: f"Q_{i}" for i, k in enumerate(sorted(fr.points.keys()))}
    fr_r = _transform_frame(fr, rename_map=rm)
    gs_r = tuple(GoalSpec(g.goal_kind, {k: ([rm[x] for x in v] if isinstance(v, list) else rm.get(v, v)) for k, v in g.operands.items()}, g.length_unit) for g in gs)
    st_r = make_initial_search_state(fr_r)
    with M.using(fr_r.chart_metric):
        cr = _generate_candidates(st_r, fr_r, gs_r[0], mode="v2", typed_views=_collect_typed_views(st_r))
        fr_vecs = P.candidate_features_v3_batch(st_r, fr_r.chart_metric, gs_r, list(gs_r), cr, state_heuristic=_compute_heuristic(st_r, gs_r))
    inv_rm = {v: k for k, v in rm.items()}
    for c, row in zip(cr, fr_vecs):
        mi = tuple(sorted((k, inv_rm[v]) for k, v in c["inputs"].items() if v in inv_rm))
        key = (c["operator_id"], mi)
        if len(mi) == len(c["inputs"]) and key in base:
            assert max(abs(a - b) for a, b in zip(base[key], row[133:])) < 1e-12

    # 2. Translation, 3. Orthogonal rotation, 4. Non-orthogonal Gram shear
    rot_m = ((Fraction(3, 5), Fraction(-4, 5), Fraction(0)), (Fraction(4, 5), Fraction(3, 5), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1)))
    shear_a = ((Fraction(1), Fraction(1), Fraction(0)), (Fraction(0), Fraction(1), Fraction(1)), (Fraction(0), Fraction(0), Fraction(1)))
    shear_inv = ((Fraction(1), Fraction(-1), Fraction(1)), (Fraction(0), Fraction(1), Fraction(-1)), (Fraction(0), Fraction(0), Fraction(1)))
    shear_at = tuple(tuple(shear_a[j][i] for j in range(3)) for i in range(3))
    g_old = fr.chart_metric.g
    g_shear = tuple(tuple(sum(shear_a[p][i] * g_old[p][q] * shear_a[q][j] for p in range(3) for q in range(3)) for j in range(3)) for i in range(3))

    for fr_x in (
        _transform_frame(fr, shift=E.Vec3(Fraction(3), Fraction(-5), Fraction(7))),
        _transform_frame(fr, mat_p=rot_m),
        _transform_frame(fr, mat_p=shear_inv, mat_cov=shear_at, new_metric=M.Metric(g_shear)),
    ):
        st_x = make_initial_search_state(fr_x)
        with M.using(fr_x.chart_metric):
            cx = _generate_candidates(st_x, fr_x, gs[0], mode="v2", typed_views=_collect_typed_views(st_x))
            fx = P.candidate_features_v3_batch(st_x, fr_x.chart_metric, gs, list(gs), cx, state_heuristic=_compute_heuristic(st_x, gs))
        for c, row in zip(cx, fx):
            key = (c["operator_id"], tuple(sorted((k, v) for k, v in c["inputs"].items())))
            if key in base:
                assert max(abs(a - b) for a, b in zip(base[key], row[133:])) < 1e-12


def test_v3_g5_resolves_right_angle_midpoint_conflict() -> None:
    pts = {"S": E.Point3.of(1, 1, 3), "A": E.Point3.of(2, 0, 0), "B": E.Point3.of(0, 0, 0), "C": E.Point3.of(0, 2, 0)}
    g_id = M.Metric(((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1))))
    poly = S.Polyhedron((pts["S"], pts["A"], pts["B"], pts["C"]), ((0, 1, 2), (0, 2, 3), (0, 3, 1), (1, 3, 2)))
    fr = InitialGeometryFrame(
        case_id="test_g5_midpoint_conflict",
        problem_text="Cho hình chóp S.ABC có đáy ABC vuông tại B",
        length_unit="a",
        chart_metric=g_id,
        chart_metric_strs=(("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1")),
        points=pts,
        lines={},
        segments={},
        planes={},
        polyhedron=poly,
        given_relations=(),
        source_fact_refs={"solid": ("s1",)},
        pending_constructions=(),
    )
    st = make_initial_search_state(fr)
    st = _apply_candidate_step(
        st,
        fr,
        operator_id="op.line_through_points",
        input_id_map={"a": "S", "b": "B"},
        output_label_overrides=None,
        params=None,
        pending_resolved_id=None,
        origin="AUXILIARY_CONSTRUCTION",
        learner_hint="",
        step_seq=1,
    )
    assert st is not None
    # Segment (A, C) subtends 90 deg at B=(0,0,0), whereas (A, B) does not subtend 90 deg at any non-endpoint given vertex
    cands = [
        {"operator_id": "op.midpoint_segment", "inputs": {"a": "A", "b": "C"}, "goal_kind": "circumscribed_sphere_radius", "origin": "AUXILIARY_CONSTRUCTION"},
        {"operator_id": "op.midpoint_segment", "inputs": {"a": "A", "b": "B"}, "goal_kind": "circumscribed_sphere_radius", "origin": "AUXILIARY_CONSTRUCTION"},
    ]
    gs = (GoalSpec("circumscribed_sphere_radius", {"solid": "S.ABC"}, "a"),)
    f = P.candidate_features_v3_batch(st, g_id, gs, list(gs), cands, state_heuristic=2.0)
    assert f[0][P.V3_FEATURE_INDEX["v3_seg_gram_right_angle_subtended_frac"]] > f[1][P.V3_FEATURE_INDEX["v3_seg_gram_right_angle_subtended_frac"]]


def test_multigoal_sharing_and_multistep_adaptive_gate() -> None:
    cand_pol = P.load_policy_artifact(MS_CAND_PATH)
    fr, gs = _sample_cuboid_frame()
    pl = DynamicConstructionPlanner(mode="v2")
    guide = P.PolicyGuide(
        policy=cand_pol,
        beta=0.75,
        first_plan_only=True,
        stall_expansions=36,
        fast_linear_scoring=True,
        skip_single_candidate=True,
        multistep_adaptive_gate=True,
        min_candidates=2,
        m0_ambiguity_margin=0.25,
    )
    b = SearchBudget(max_plans=3, max_depth=7, enable_multigoal_prereq_sharing=True, **P.OPTIMIZED_S2_SEARCH_FLAGS)
    res = P.plan_with_policy_fallback(pl, policy_guide=guide, frame=fr, goal_specs=gs, budget=b)
    assert res.status == "GOAL_VERIFIED" and res.best_plan is not None
    assert verify_full_proof_and_scene(res.best_plan.proof_graph, fr.chart_metric, strict_node_replay=True).passed
    assert guide.telemetry()["multistep_adaptive_gate"] is True


def test_phase_k2_all_14_learning_fault_injections(tmp_path: Path) -> None:
    base_art = json.loads(MS_CAND_PATH.read_text(encoding="utf-8"))

    # 1. Artifact checksum mismatch
    with pytest.raises(P.PolicyLoadError) as e1:
        P.load_policy_artifact(MS_CAND_PATH, expected_sha256="0" * 64)
    assert e1.value.code == "CHECKSUM_MISMATCH"

    # 2. Feature schema mismatch
    bad2 = dict(base_art, feature_schema="construction-policy-features/99")
    with pytest.raises(P.PolicyLoadError) as e2:
        P.validate_policy_artifact(bad2)
    assert e2.value.code == "INCOMPATIBLE_FEATURE_SCHEMA"

    # 3. Feature ordering / unknown feature name mismatch
    bad3 = dict(base_art, feature_names=["unknown_leak_col", *base_art["feature_names"][1:]])
    with pytest.raises(P.PolicyLoadError) as e3:
        P.validate_policy_artifact(bad3)
    assert e3.value.code == "INCOMPATIBLE_FEATURE_SCHEMA"

    # 4. Operator contract mismatch
    bad4 = dict(base_art, operator_contract="deadbeef" * 2)
    with pytest.raises(P.PolicyLoadError) as e4:
        P.validate_policy_artifact(bad4)
    assert e4.value.code == "INCOMPATIBLE_OPERATOR_CONTRACT"

    # 5 & 6. Mixed-domain actions under V1 + unknown operator in candidate under fallback
    v5_pol = P.load_policy_artifact(V5_PATH)
    g5 = P.PolicyGuide(policy=v5_pol)
    fr, gs = _sample_cuboid_frame()
    st = make_initial_search_state(fr)
    assert g5.offsets_for_candidates(st, fr.chart_metric, gs, list(gs), [{"operator_id": "op.unknown_fake", "inputs": {}}], state_heuristic=1.0) is None
    assert g5.disabled_reason == "SWITCH_TO_M0_OUT_OF_V1_DOMAIN"

    cand_pol = P.load_policy_artifact(MS_CAND_PATH)
    g_unk = P.PolicyGuide(policy=cand_pol, fast_linear_scoring=True)
    # Force an exception inside offsets_for_candidates with malformed candidate (missing inputs dict)
    assert g_unk.offsets_for_candidates(st, fr.chart_metric, gs, list(gs), [{"operator_id": "op.unknown_fake"}], state_heuristic=1.0) is None
    assert g_unk.failures >= 1 and g_unk.disabled_reason is not None

    # 7 & 8. Invalid candidate score length + NaN/Inf weights & scores
    g_len = P.PolicyGuide(policy=cand_pol)
    with pytest.raises(P.PolicyLoadError) as e7:
        g_len._scores_to_offsets([1.0], expected_len=2)
    assert e7.value.code == "UNKNOWN_ACTION_IDS"

    with pytest.raises(P.PolicyLoadError) as e8a:
        g_len._scores_to_offsets([float("nan"), 1.0], expected_len=2)
    assert e8a.value.code == "NON_FINITE_SCORES"

    bad8 = json.loads(json.dumps(base_art))
    bad8["weights"]["b"] = float("inf")
    # Also inject wrong checksum / non-finite weights check with matching weights_sha256 if finite failed:
    p_tmp = tmp_path / "nan_pol.json"
    bad8["weights"]["b"] = "NaN"
    p_tmp.write_text(json.dumps(bad8), encoding="utf-8")
    with pytest.raises(P.PolicyLoadError):
        P.load_policy_artifact(p_tmp)

    # 9. Empty candidate set
    g_emp = P.PolicyGuide(policy=cand_pol, fast_linear_scoring=True)
    assert g_emp.offsets_for_candidates(st, fr.chart_metric, gs, list(gs), [], state_heuristic=1.0) is None

    # 10 & 11. Single valid candidate skip & adaptive stall fallback end-to-end
    pl = DynamicConstructionPlanner(mode="v2")
    g_stall = P.PolicyGuide(policy=cand_pol, stall_expansions=1, skip_single_candidate=True, multistep_adaptive_gate=True, min_candidates=2)
    res_st = P.plan_with_policy_fallback(pl, policy_guide=g_stall, frame=fr, goal_specs=gs, budget=SearchBudget(max_plans=2, max_depth=7, **P.OPTIMIZED_S2_SEARCH_FLAGS))
    assert res_st.status == "GOAL_VERIFIED" and res_st.best_plan is not None

    # 12. Stale feature cache isolation between searches
    assert not cand_pol._state_topo_cache and not cand_pol._goal_target_cache

    # 13 & 14. Training/runtime separation & zero vertex/case-ID leakage in V3 manifest
    manifest = P.build_v3_feature_manifest()
    assert len(manifest) == P.V3_FEATURE_DIM
    forbidden_substrings = ("verified_answer", "cost_to_go", "scalar_obj", "budget_exhausted", "case_id", "problem_id", "vertex_name")
    for entry in manifest:
        nm = entry["name"].lower()
        assert not any(fs in nm for fs in forbidden_substrings), nm
