# -*- coding: utf-8 -*-
"""CRPF Regression & Generalization Tests: Point Provenance, Construction Reasoning & Pedagogical Fidelity."""
from __future__ import annotations

from fractions import Fraction
from pathlib import Path
import re
import sys
from typing import Any

WT_ROOT = Path(__file__).resolve().parents[2]
UCP_TOOLS = (
    WT_ROOT
    / "backend" / "scripts" / "eval_tools" / "presentation" / "ucp" / "tools"
)
if str(UCP_TOOLS) not in sys.path:
    sys.path.insert(0, str(UCP_TOOLS))

import ucp_common as U  # noqa: E402
import ucp_rubric_and_cases as UR  # noqa: E402
from app.simulation.construction import (  # noqa: E402
    bridge as B,
    policy as P,
    presentation_adapter as PA,
    state as S,
)
from app.simulation.construction.planner import (  # noqa: E402
    DynamicConstructionPlanner,
    GoalSpec,
    SearchBudget,
)
from app.simulation.construction.vacl.edit_bridge import (  # noqa: E402
    build_edit_context_from_plan_result,
    inspect_step_editability,
)
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry import exact as E  # noqa: E402
from app.simulation.geometry_functions.construction_continuity import (  # noqa: E402
    validate_construction_continuity,
)

BANNED_PROSE_PHRASES = (
    "Chứng nhận điểm",
    "đại lượng mục tiêu",
    "điều kiện trực giao",
    "mặt phẳng quy chiếu",
)


def _rename_geom_text(
    txt: str,
    vmap: dict[str, str],
    *,
    plane_map: dict[str, str] | None = None,
    dim_map: dict[str, str] | None = None,
) -> str:
    out = txt
    if plane_map:
        for old_p, new_p in sorted(plane_map.items(), key=lambda kv: -len(kv[0])):
            out = out.replace(old_p, new_p)
    tokens = sorted(vmap.keys(), key=lambda s: -len(s))
    if tokens:
        t_alt = "|".join(re.escape(t) for t in tokens)
        vpat = re.compile(t_alt)
        geom_re = re.compile(rf"(?<![A-Za-zÀ-ỹ])(?:{t_alt})(?:(?:\.)?(?:{t_alt}))*(?![A-Za-zÀ-ỹ])")
        out = geom_re.sub(lambda m: vpat.sub(lambda mm: vmap[mm.group(0)], m.group(0)), out)
    if dim_map:
        for old_d, new_d in sorted(dim_map.items(), key=lambda kv: -len(kv[0])):
            out = out.replace(old_d, new_d)
    return out


def _transform_frame_and_goals(
    case_id: str,
    frame: S.InitialGeometryFrame,
    goal_specs: tuple[GoalSpec, ...],
    *,
    vmap: dict[str, str],
    plane_map: dict[str, str] | None = None,
    scale_num: int = 1,
    scale_den: int = 1,
    dim_map: dict[str, str] | None = None,
    pending_override: tuple[S.PendingConstruction, ...] | None = None,
) -> tuple[S.InitialGeometryFrame, tuple[GoalSpec, ...]]:
    pmap = dict(plane_map or {})
    inv_scale = Fraction(scale_num, scale_den)
    ext_map = {**vmap, **pmap}

    def _map_id(oid: str) -> str:
        if oid in ext_map:
            return ext_map[oid]
        for pref in ("day_", "mat_"):
            if oid.startswith(pref):
                return pref + _rename_geom_text(oid[len(pref) :], vmap)
        for pref in ("seg_", "edge_", "ln_"):
            if oid.startswith(pref):
                return pref + "_".join(ext_map.get(p, p) for p in oid[len(pref) :].split("_"))
        if oid.startswith("pl_"):
            rest = oid[3:]
            return "pl_" + ext_map.get(rest, _rename_geom_text(rest, vmap))
        return _rename_geom_text(oid, ext_map)

    def _scale_pt(p: E.Point3) -> E.Point3:
        return E.Point3(p.x * inv_scale, p.y * inv_scale, p.z * inv_scale) if inv_scale != 1 else E.Point3(p.x, p.y, p.z)

    def _scale_vec(v: E.Vec3) -> E.Vec3:
        return E.Vec3(v.x * inv_scale, v.y * inv_scale, v.z * inv_scale) if inv_scale != 1 else E.Vec3(v.x, v.y, v.z)

    new_points = {_map_id(k): _scale_pt(v) for k, v in frame.points.items()}
    new_lines = {_map_id(k): E.Line3(point=_scale_pt(ln.point), direction=ln.direction) for k, ln in frame.lines.items()}
    new_segs = {
        _map_id(k): E.Segment3(point_a=_scale_pt(sg.point_a), point_b=_scale_pt(sg.point_b))
        for k, sg in frame.segments.items()
    }
    new_planes = {_map_id(k): E.Plane3(point=_scale_pt(pl.point), normal=pl.normal) for k, pl in frame.planes.items()}
    new_poly = (
        type(frame.polyhedron)(vertices=tuple(_scale_vec(v) for v in frame.polyhedron.vertices), faces=frame.polyhedron.faces)
        if frame.polyhedron is not None
        else None
    )

    if pending_override is not None:
        new_pending = pending_override
    else:
        p_list = []
        for pc in frame.pending_constructions:
            new_in = {
                ik: (_map_id(iv) if isinstance(iv, str) else ([_map_id(str(x)) for x in iv] if isinstance(iv, list) else iv))
                for ik, iv in pc.input_refs.items()
            }
            p_list.append(
                S.PendingConstruction(
                    req_id=pc.req_id,
                    operator_id=pc.operator_id,
                    output_label=_map_id(pc.output_label),
                    input_refs=new_in,
                    params=dict(pc.params),
                    source_fact_ref=pc.source_fact_ref,
                    description=_rename_geom_text(pc.description, ext_map, plane_map=pmap, dim_map=dim_map),
                )
            )
        new_pending = tuple(p_list)

    g_list = []
    for g in goal_specs:
        new_ops = {}
        for ok, ov in g.operands.items():
            if ok in ("section_id", "derived_id", "numerator_role", "section_kind", "curved_solid"):
                new_ops[ok] = ov
            elif ok in ("solid", "solid_ref"):
                new_ops[ok] = _rename_geom_text(str(ov), vmap)
            elif isinstance(ov, str):
                new_ops[ok] = _map_id(ov)
            elif isinstance(ov, list):
                new_ops[ok] = [_map_id(str(x)) for x in ov]
            else:
                new_ops[ok] = ov
        g_list.append(GoalSpec(goal_kind=g.goal_kind, operands=new_ops, length_unit=g.length_unit))

    new_fr = S.InitialGeometryFrame(
        case_id=case_id,
        problem_text=_rename_geom_text(frame.problem_text, ext_map, plane_map=pmap, dim_map=dim_map),
        length_unit=frame.length_unit,
        chart_metric=frame.chart_metric,
        chart_metric_strs=frame.chart_metric_strs,
        points=new_points,
        lines=new_lines,
        segments=new_segs,
        planes=new_planes,
        polyhedron=new_poly,
        given_relations=tuple((rk, tuple(_map_id(a) for a in args), flag) for rk, args, flag in frame.given_relations),
        source_fact_refs={_map_id(k): v for k, v in frame.source_fact_refs.items()},
        pending_constructions=new_pending,
    )
    if getattr(frame, "curved_solids", None):
        object.__setattr__(
            new_fr,
            "curved_solids",
            {
                k: type(cw)(
                    kind=cw.kind,
                    anchor=_scale_vec(cw.anchor),
                    apex_or_top=_scale_vec(cw.apex_or_top) if cw.apex_or_top is not None else None,
                    radius_sq=(cw.radius_sq * inv_scale * inv_scale) if cw.radius_sq is not None else None,
                    height_sq=(cw.height_sq * inv_scale * inv_scale) if cw.height_sq is not None else None,
                )
                for k, cw in frame.curved_solids.items()
            },
        )
    if getattr(frame, "spheres", None):
        object.__setattr__(
            new_fr,
            "spheres",
            {
                k: type(sp)(
                    center=_scale_vec(sp.center),
                    radius_sq=sp.radius_sq * inv_scale * inv_scale,
                    rim_point=_scale_vec(sp.rim_point) if getattr(sp, "rim_point", None) is not None else None,
                    vertex_count=getattr(sp, "vertex_count", 0),
                    sphere_kind=getattr(sp, "sphere_kind", "given"),
                )
                for k, sp in frame.spheres.items()
            },
        )
    if getattr(frame, "circles", None):
        object.__setattr__(new_fr, "circles", dict(frame.circles))
    return new_fr, tuple(g_list)


def build_12_generalization_cases() -> list[dict[str, Any]]:
    """Build 12 independent renamed, rescaled, and structurally varied generalization cases."""
    ucp_cases = {c["case_id"]: c for c in UR.build_22_acceptance_cases()}
    specs = [
        (
            "CRPF_GEN_01_RECT_PYR_RENAMED",
            "pyramid",
            "Hình chóp X.UVWT đáy chữ nhật — 3 đường vuông góc",
            "P75_01_dpp_rect_pyr",
            {"vmap": {"K": "X", "E": "U", "F": "V", "G": "W", "H": "T"}},
        ),
        (
            "CRPF_GEN_02_RTRI_PYR_ALP_RENAMED",
            "angle_distance",
            "Hình chóp Q.MNP đáy vuông tại N — góc đường-mặt",
            "P75_12_alp_rtri_pyr",
            {"vmap": {"K": "Q", "P": "M", "Q": "N", "R": "P"}},
        ),
        (
            "CRPF_GEN_03_SQ_PYR_DIH_RENAMED",
            "angle_distance",
            "Hình chóp T.WXYZ đáy vuông — tia nhị diện định hướng",
            "P75_17_dih_sq_pyr",
            {"vmap": {"T": "T", "E": "W", "F": "X", "G": "Y", "H": "Z"}},
        ),
        (
            "CRPF_GEN_04_SKEW_PYR_RENAMED",
            "angle_distance",
            "Hình chóp P.JKLM — đoạn vuông góc chung & đa phương án",
            "P75_07_skew_sq_pyr",
            {"vmap": {"K": "P", "E": "J", "F": "K", "G": "L", "H": "M"}},
        ),
        (
            "CRPF_GEN_05_RTRI_CIRCUM_RENAMED",
            "multi_goal",
            "Hình chóp V.DEF đáy vuông tại E — tâm ngoại tiếp & mặt cầu",
            "P75_47_mg_rtri",
            {"vmap": {"K": "V", "E": "D", "F": "E", "G": "F"}},
        ),
        (
            "CRPF_GEN_06_CONE_PAR_SEC_RENAMED",
            "curved_cone",
            "Hình nón đỉnh T tâm đáy P cắt (R) song song đáy — provenance & tâm P",
            "CPSEQ_CURVED_CONE_1",
            {
                "vmap": {"S": "T", "O": "P", "A": "U", "B": "V", "C": "W", "M": "D", "N": "E", "K": "F", "I": "J"},
                "plane_map": {"pl_Q": "pl_R", "(Q)": "(R)"},
            },
        ),
        (
            "CRPF_GEN_07_CYL_AXIAL_RENAMED",
            "curved_cylinder",
            "Hình trụ hai đáy I, I' & mặt cắt song song trục (UVW)",
            "CPSEQ_CURVED_CYL_1",
            {"vmap": {"O": "I", "Op": "Ip", "O'": "I'", "A": "U", "B": "V", "C": "W", "D": "Z"}},
        ),
        (
            "CRPF_GEN_08_PAR_SEC_RENAMED",
            "section",
            "Hình chóp P.QRTU — thiết diện song song đáy tuần tự",
            "S2_19_rightsq24_parallel_sec_M",
            {"vmap": {"S": "P", "A": "Q", "B": "R", "C": "T", "D": "U", "M": "K"}},
        ),
        (
            "CRPF_GEN_10_PRISM_DIHEDRAL_RENAMED",
            "prism_cuboid",
            "Lăng trụ tam giác đều PQR.P'Q'R' — nhị diện & giữ nguyên cạnh đề",
            "S2_17_prism_eqtri23_dihedral_ApBC_ABC",
            {"vmap": {"A'": "P'", "B'": "Q'", "C'": "R'", "A": "P", "B": "Q", "C": "R"}},
        ),
        (
            "CRPF_GEN_11_RATIO_POINT_TWO_THIRDS",
            "derived_point",
            "Điểm L chia đoạn SA theo tỉ số 2/3 & khoảng cách L đến CD",
            "P75_57_deep_ratio_dpl",
            {
                "vmap": {"T": "S", "M": "A", "N": "B", "P": "C", "Q": "D", "I": "L"},
                "dim_map": {"1/4": "2/3"},
                "pending_override": (
                    S.PendingConstruction(
                        req_id="req_ratio_1",
                        operator_id="op.divide_segment_ratio",
                        output_label="L",
                        input_refs={"a": "S", "b": "A"},
                        params={"ratio": "2/3"},
                        description="Điểm L chia SA theo tỉ số 2/3.",
                    ),
                ),
            },
        ),
        (
            "CRPF_GEN_12_SPHERE_SEC_RENAMED",
            "curved_sphere",
            "Mặt cầu tâm J bán kính 10 cắt (R) cách tâm d = 6",
            "SEC_SPHERE_AT_DIST",
            {
                "vmap": {"O": "J"},
                "plane_map": {"pl_P": "pl_R", "(P)": "(R)"},
                "scale_num": 2,
                "scale_den": 1,
                "dim_map": {"bán kính 5": "bán kính 10", "bằng 5": "bằng 10", "R = 5": "R = 10", "bằng 3": "bằng 6", "khoảng 3": "khoảng 6"},
            },
        ),
    ]

    out: list[dict[str, Any]] = []
    for cid, fam, lbl, src_cid, kw in specs:
        item = ucp_cases[src_cid]["item"]
        fr, gs = _transform_frame_and_goals(cid, item["frame"], item["goal_specs"], **kw)
        out.append({"case_id": cid, "family_bucket": fam, "label": lbl, "frame": fr, "goal_specs": gs})

    # Insert Case 9 (structural variant: interior base foot on BC in isosceles base pyramid S.ABC)
    pay9 = {
        "schema_version": "typed-fact-next/2",
        "problem_text": "Cho hình chóp S.ABC có AB = 5a, AC = 5a, BC = 6a, SA vuông góc với (ABC) và SA = 4a. Tính khoảng cách từ A đến mặt phẳng (SBC).",
        "length_unit": "a",
        "solids": [{"solid_id": "s1", "solid_type": "pyramid", "notation": "S.ABC", "quote": "Cho hình chóp S.ABC"}],
        "premises": [
            {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C"]}, "quote": "SA vuông góc với (ABC)", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["A", "B"], "value": "5a"}, "quote": "AB = 5a", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["A", "C"], "value": "5a"}, "quote": "AC = 5a", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["B", "C"], "value": "6a"}, "quote": "BC = 6a", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "4a"}, "quote": "SA = 4a", "solid_id": "s1"},
        ],
        "relations": [],
        "derived_sections": [],
        "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình chóp S.ABC"}],
        "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"point": "A", "plane": ["S", "B", "C"]}, "solid_id": "s1", "quote": "Tính khoảng cách từ A đến mặt phẳng (SBC)"}],
    }
    br9 = B.bridge_verified_facts_to_construction_input(
        case_id="CRPF_GEN_09_OBLIQUE_FOOT_INTERIOR",
        problem_text=pay9["problem_text"],
        raw_facts_payload=pay9,
    )
    assert br9.accepted and br9.frame is not None, f"Bridge failed for CRPF_GEN_09: {br9}"
    out.insert(
        8,
        {
            "case_id": "CRPF_GEN_09_OBLIQUE_FOOT_INTERIOR",
            "family_bucket": "pyramid",
            "label": "Hình chóp S.ABC đáy cân — chân đường vuông góc nằm trên trung điểm cạnh đáy",
            "frame": br9.frame,
            "goal_specs": br9.goal_specs,
        },
    )
    return out


def _plan_and_compile(fr: S.InitialGeometryFrame, gs: tuple[GoalSpec, ...]):
    planner = DynamicConstructionPlanner(mode="v2")
    gf = U.guide_factory(U.REL98_PROFILE)
    bd = SearchBudget(**U.BUDGET_COMMON, **P.SEARCH_ENGINES["optimized"])
    pr = planner.plan(frame=fr, goal_specs=gs, budget=bd, policy_guide=gf())
    assert pr.status == "GOAL_VERIFIED" and pr.best_plan is not None, f"{fr.case_id} failed: {pr.status}"
    raw_bundle = PA.compile_multiplan_scene3d_bundle(fr, pr.plans)
    safe_bundle = PA.project_student_facing_construction_bundle(raw_bundle)
    raw0 = raw_bundle["plans"][0]["scene3d"]
    target_ans = {k: str(v) for p in pr.plans for k, v in (p.answers or {}).items() if v is not None}
    vr = verify_full_proof_and_scene(pr.best_plan.proof_graph, fr.chart_metric, scene3d=raw0, strict_node_replay=True)
    assert vr.passed, f"{fr.case_id} failed L4: {vr.failure_code} {vr.failure_detail}"
    assert validate_construction_continuity(raw0) == [], f"{fr.case_id} continuity errors"
    assert PA.validate_point_provenance_and_visibility(raw0)["valid"] is True, f"{fr.case_id} provenance failed"
    assert PA.validate_multiplan_switching(fr, pr.plans)["valid"] is True, f"{fr.case_id} multiplan switching failed"
    aud = PA.validate_projected_student_bundle(safe_bundle, target_answers=target_ans, given_texts=(fr.problem_text,))
    assert aud["valid"] is True, f"{fr.case_id} student leak audit failed: {aud}"
    ctx = build_edit_context_from_plan_result(
        problem_id=fr.case_id,
        problem_text=fr.problem_text,
        structural_family="geometry",
        frame=fr,
        goal_specs=gs,
        plan_result=pr,
    )
    first_step_id = str(ctx.presentation_graph.steps[0].step_id) if getattr(ctx.presentation_graph, "steps", None) else "pstep_0"
    assert inspect_step_editability(ctx, first_step_id) is not None, f"{fr.case_id} editability check failed"
    steps = list((raw0.get("formation") or {}).get("steps") or ())
    all_prose = "\n".join(
        str(st.get(k) or "")
        for st in steps
        for k in ("learner_text", "pedagogical_subtitle", "justification_text")
    )
    for phrase in BANNED_PROSE_PHRASES:
        assert phrase not in all_prose, f"{fr.case_id} contains banned phrase {phrase!r}: {all_prose}"
    return pr, raw_bundle, safe_bundle, raw0, steps


def test_crpf_22_ucpfsq_cases_provenance_and_pedagogical_fidelity() -> None:
    by_id: dict[str, tuple[Any, list[dict[str, Any]], dict[str, Any]]] = {}
    cases = UR.build_22_acceptance_cases()
    assert len(cases) == 22
    for sp in cases:
        cid = str(sp["case_id"])
        pt = str(sp["problem_text"])
        if sp["kind"] == "typed_fact_next_v2":
            br = B.bridge_verified_facts_to_construction_input(case_id=cid, problem_text=pt, raw_facts_payload=sp["payload"])
            assert br.accepted and br.frame is not None, f"{cid} bridge failed"
            fr, gs = br.frame, br.goal_specs
        else:
            fr, gs = sp["item"]["frame"], sp["item"]["goal_specs"]
        pr, _raw_b, _safe_b, raw0, steps = _plan_and_compile(fr, gs)
        by_id[cid] = (pr, steps, raw0)

    # 1. Cone point provenance & circumsphere wording
    _, cone_steps, cone_sc = by_id["CPSEQ_CURVED_CONE_1"]
    assert set(cone_steps[0]["created_ids"]) >= {"O", "circle_base_bottom"}
    assert "csolid_main" not in cone_steps[0]["visible_ids"]
    solid_idx = next(i for i, st in enumerate(cone_steps) if "csolid_main" in st["created_ids"])
    abc_idx = next(i for i, st in enumerate(cone_steps) if {"A", "B", "C"}.issubset(set(st["created_ids"])))
    plq_idx = next(i for i, st in enumerate(cone_steps) if "pl_Q" in st["created_ids"])
    csec_idx = next(i for i, st in enumerate(cone_steps) if "csec_1" in st["created_ids"])
    assert abc_idx > solid_idx
    assert plq_idx > abc_idx
    assert {"M", "N", "K"}.issubset(set(cone_steps[csec_idx]["created_ids"]))
    cone_text = "\n".join(
        f"{st.get('learner_text', '')}\n{st.get('pedagogical_subtitle', '')}\n{st.get('justification_text', '')}"
        for st in cone_steps
    )
    assert "đường tròn đáy" in cone_text and "cách đều các đỉnh" not in cone_text
    assert any("mặt cầu ngoại tiếp" in st["learner_text"].lower() for st in cone_steps)
    for pt_id in ("A", "B", "C", "M", "N", "K"):
        p_obj = next(o for o in cone_sc["objects"] if o["id"] == pt_id)
        pp = p_obj.get("point_provenance") or {}
        assert pp.get("category"), f"Missing point_provenance on {pt_id}"
        assert pp.get("is_free_representative") is (pt_id in ("A", "B", "C"))

    # 2. Cylinder point provenance, chord perp witness, zero '3a'/'5a'/'8a' leak & zero orphan D
    _, cyl_steps, cyl_sc = by_id["CPSEQ_CURVED_CYL_1"]
    cyl_solid_idx = next(i for i, st in enumerate(cyl_steps) if "csolid_main" in st["created_ids"])
    assert "D" not in {o["id"] for o in cyl_sc["objects"]}
    assert "D" in (cyl_sc.get("diagnostics") or {}).get("omitted_unnecessary_points", ())
    pl_abc_idx = next(i for i, st in enumerate(cyl_steps) if {"A", "B", "C", "pl_sec"}.issubset(set(st["created_ids"])))
    assert pl_abc_idx > cyl_solid_idx
    assert any("OH ⊥" in st["learner_text"] or "trung điểm dây cung AB" in st["learner_text"] for st in cyl_steps)
    assert any("OH ⊥ AB" in str(st.get("justification_text") or "") and "OO'" in str(st.get("justification_text") or "") for st in cyl_steps)
    assert all(tok not in st["learner_text"] for st in cyl_steps for tok in ("3a", "5a", "8a"))

    # 3. Sequential parallel traces (S2_19)
    _, s219_steps, s219_sc = by_id["S2_19_rightsq24_parallel_sec_M"]
    s219_lbl = {o["id"]: o.get("notation") for o in s219_sc["objects"]}
    h_step = next(i for i, st in enumerate(s219_steps) if any(s219_lbl.get(x) == "H" for x in st["created_ids"]))
    k_step = next(i for i, st in enumerate(s219_steps) if any(s219_lbl.get(x) == "K" for x in st["created_ids"]))
    i_step = next(i for i, st in enumerate(s219_steps) if any(s219_lbl.get(x) == "I" for x in st["created_ids"]))
    assert len({h_step, k_step, i_step}) == 3 and h_step < k_step < i_step

    # 4. 3-perp face-altitude decomposition + D4 source fidelity + right-triangle circumcenter
    _, p01_steps, _ = by_id["P75_01_dpp_rect_pyr"]
    assert "EF = 3a" in p01_steps[0]["learner_text"] and "EH = 5a" in p01_steps[0]["learner_text"]
    # the perpendicular face is the solid face itself: it is named, no extra plane sheet (RULES §5.11, design-system)
    assert any(st["learner_text"] == "Xét mặt (KEF)." for st in p01_steps)
    assert not any("mặt phẳng phụ (KEF)" in st["learner_text"] for st in p01_steps)
    _, p47_steps, _ = by_id["P75_47_mg_rtri"]
    p47_text = "\n".join(st["learner_text"] for st in p47_steps)
    assert "trung điểm" in p47_text and "IK" in p47_text and "IS" not in p47_text and "MS" not in p47_text

    # 5. Outward dihedral ray orientation & clean S2_17 & honest P75_07 & exact ratio
    _, p17_steps, _ = by_id["P75_17_dih_sq_pyr"]
    p17_text = "\n".join(st["learner_text"] for st in p17_steps)
    assert "tia FT" in p17_text and "tia FE" in p17_text and "∠TFE" in p17_text and "tia TF" not in p17_text
    _, s217_steps, _ = by_id["S2_17_prism_eqtri23_dihedral_ApBC_ABC"]
    s217_text = "\n".join(st["learner_text"] for st in s217_steps)
    assert "BC" in s217_text and "d'" not in s217_text
    _, p07_steps, _ = by_id["P75_07_skew_sq_pyr"]
    assert not any("thỏa điều kiện trực giao" in st["learner_text"] for st in p07_steps)
    _, p57_steps, _ = by_id["P75_57_deep_ratio_dpl"]
    assert any("(1/4)" in st["learner_text"] for st in p57_steps)


def test_crpf_12_generalization_cases() -> None:
    gen_cases = build_12_generalization_cases()
    assert len(gen_cases) == 12
    by_id: dict[str, tuple[Any, list[dict[str, Any]], dict[str, Any]]] = {}
    for sp in gen_cases:
        pr, _rb, _sb, raw0, steps = _plan_and_compile(sp["frame"], sp["goal_specs"])
        by_id[sp["case_id"]] = (pr, steps, raw0)

    # Check key non-hardcoded generalization invariants:
    p01_gen0 = by_id["CRPF_GEN_01_RECT_PYR_RENAMED"][1][0]["learner_text"]
    assert "UV = 3a" in p01_gen0 and "UT = 5a" in p01_gen0
    assert any(st["learner_text"] == "Xét mặt (XUV)." for st in by_id["CRPF_GEN_01_RECT_PYR_RENAMED"][1])

    g3_text = "\n".join(st["learner_text"] for st in by_id["CRPF_GEN_03_SQ_PYR_DIH_RENAMED"][1])
    assert "tia XT" in g3_text and "tia XW" in g3_text and "∠TXW" in g3_text

    g5_text = "\n".join(st["learner_text"] for st in by_id["CRPF_GEN_05_RTRI_CIRCUM_RENAMED"][1])
    assert "trung điểm" in g5_text and "S." not in g5_text

    # Case 6 & Case 7: dynamic center P / I, zero hardcoded 'tâm O'
    g6_steps = by_id["CRPF_GEN_06_CONE_PAR_SEC_RENAMED"][1]
    g6_text = "\n".join(st["learner_text"] for st in g6_steps)
    g6_full = "\n".join(
        f"{st.get('learner_text', '')}\n{st.get('pedagogical_subtitle', '')}\n{st.get('justification_text', '')}"
        for st in g6_steps
    )
    assert "tâm P" in g6_text and "tâm O" not in g6_text
    assert "đường tròn đáy" in g6_full and "cách đều các đỉnh" not in g6_full
    g6_solid = next(i for i, st in enumerate(g6_steps) if "csolid_main" in st["created_ids"])
    g6_uvw = next(i for i, st in enumerate(g6_steps) if {"U", "V", "W"}.issubset(set(st["created_ids"])))
    g6_csec = next(i for i, st in enumerate(g6_steps) if "csec_1" in st["created_ids"])
    assert g6_uvw > g6_solid and {"D", "E", "F"}.issubset(set(g6_steps[g6_csec]["created_ids"]))

    g7_steps = by_id["CRPF_GEN_07_CYL_AXIAL_RENAMED"][1]
    g7_text = "\n".join(st["learner_text"] for st in g7_steps)
    g7_full = "\n".join(
        f"{st.get('learner_text', '')}\n{st.get('pedagogical_subtitle', '')}\n{st.get('justification_text', '')}"
        for st in g7_steps
    )
    assert "tâm I" in g7_text and "tâm O" not in g7_text
    assert "⊥ UV" in g7_full

    # Case 9: interior foot 2-step 3-perpendiculars decomposition on S.ABC
    g9_steps = by_id["CRPF_GEN_09_OBLIQUE_FOOT_INTERIOR"][1]
    assert any("aux_base_foot_" in cid for st in g9_steps for cid in st["created_ids"])
    assert any("trung điểm" in st["learner_text"] and "BC" in st["learner_text"] and "BC ⊥ (SAM)" in str(st.get("pedagogical_subtitle") or "") for st in g9_steps)
    assert any("AH ⊥ SM" in st["learner_text"] and "AH ⊥ (SBC)" in str(st.get("pedagogical_subtitle") or "") for st in g9_steps)

    # Case 11: ratio 2/3
    assert any("(2/3)" in st["learner_text"] for st in by_id["CRPF_GEN_11_RATIO_POINT_TWO_THIRDS"][1])

    # Case 12: renamed standalone sphere J with cutting circle center != J
    g12_steps = by_id["CRPF_GEN_12_SPHERE_SEC_RENAMED"][1]
    g12_text = "\n".join(st["learner_text"] for st in g12_steps)
    assert "mặt cầu (S) tâm J" in g12_text and "tâm O" not in g12_text
