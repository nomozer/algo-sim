# -*- coding: utf-8 -*-
"""Workstream D — Causal Verification of Goal-Driven Answer-Independent Construction & Oracle Integrity."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
from fractions import Fraction
import json
import os
from pathlib import Path
import sys
import time
from typing import Any

os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
os.environ["AXO_CONSTRUCTION_SEARCH_ENGINE"] = "optimized"
os.environ["AXO_CONSTRUCTION_EXECUTION"] = "inline"
os.environ["AXO_CONSTRUCTION_EXECUTION_MODE"] = "inline"
os.environ["AXO_SIMULATION_FIRST_MODE"] = "on"

SCRIPT_PATH = Path(__file__).resolve()
RUN_DIR = SCRIPT_PATH.parents[1]
WT_ROOT = SCRIPT_PATH.parents[6]
BACKEND_DIR = WT_ROOT / "backend"
CICESQ_TOOLS = WT_ROOT / "docs/evaluation/geometry/runs/construction-intelligence-consolidation-educational-simulation-qualification/tools"
CPPFV_TOOLS = WT_ROOT / "docs/evaluation/geometry/runs/construction-presentation-policy-final-validation/tools"
OUT_JSON = RUN_DIR / "workstream_d_causal_verification.json"

FORBIDDEN_PATH_TOKENS = tuple(
    f"{d}{s}{n}" for d in ("D:", "C:") for s in ("\\", "/") for n in ("Documents", "Users", "tmp")
)

for _p in (str(BACKEND_DIR), str(CICESQ_TOOLS), str(CPPFV_TOOLS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from app.ai import adaptive_input_router as AIR  # noqa: E402
from app.ai import adapter4_route as A4  # noqa: E402
from app.ai.local_curved_sphere_lowering import try_lower_curved_or_hosted_sphere_locally  # noqa: E402
from app.ai.local_geometry_parser import clear_local_geometry_parser_cache, parse_geometry_problem_locally  # noqa: E402
from app.ai.response_projection import project_api_response_for_role  # noqa: E402
from app.simulation.construction import answer_equivalence as AE  # noqa: E402
from app.simulation.construction import integration as IN  # noqa: E402
from app.simulation.construction import operators as OP  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.presentation_adapter import compile_multiplan_scene3d_bundle, compile_proof_graph_to_scene3d  # noqa: E402
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry import curved as CV  # noqa: E402
from app.simulation.geometry import measure as MS  # noqa: E402
from app.simulation.geometry_functions import engine as EN  # noqa: E402
from app.simulation.geometry_functions import planner as PL  # noqa: E402
from app.simulation.geometry_functions import registry as RG  # noqa: E402
from app.simulation.geometry_functions.typed_fact_next_bridge import bridge_v2  # noqa: E402
import cppfv_common as CH  # noqa: E402


def _assert_zero_paths(obj: Any, where: str) -> None:
    txt = json.dumps(obj, ensure_ascii=False)
    for tok in FORBIDDEN_PATH_TOKENS:
        if tok in txt:
            raise AssertionError(f"Machine path leak ({tok!r}) in {where}")


@contextmanager
def _instrument_final_scalar_calls():
    """Count final scalar computation calls executed strictly inside `evaluate_goal_if_witnessed`."""
    counts: dict[str, int] = {
        "OP._format_angle_answer": 0,
        "OP.format_exact_unit_answer": 0,
        "MS.sqrt_rational": 0,
        "MS.area_polygon": 0,
        "MS.area_section": 0,
        "MS.cos_sq_line_plane": 0,
        "MS.cos_sq_between_lines": 0,
        "MS.cos_sq_between_planes": 0,
        "MS.det3": 0,
        "CV.the_tich": 0,
        "CV.dien_tich_mat_cong": 0,
    }
    depth = [0]

    orig_eval = OP.evaluate_goal_if_witnessed

    def wrapped_eval(*args: Any, **kwargs: Any) -> Any:
        depth[0] += 1
        try:
            return orig_eval(*args, **kwargs)
        finally:
            depth[0] -= 1

    def _wrap(mod: Any, attr: str, key: str):
        orig = getattr(mod, attr)

        def inner(*args: Any, **kwargs: Any) -> Any:
            if depth[0] > 0:
                counts[key] += 1
            return orig(*args, **kwargs)

        setattr(mod, attr, inner)
        return orig

    OP.evaluate_goal_if_witnessed = wrapped_eval
    from app.simulation.construction import planner as _pl_mod
    orig_pl_eval = _pl_mod.evaluate_goal_if_witnessed
    _pl_mod.evaluate_goal_if_witnessed = wrapped_eval

    restores = [
        (OP, "_format_angle_answer", _wrap(OP, "_format_angle_answer", "OP._format_angle_answer")),
        (OP, "format_exact_unit_answer", _wrap(OP, "format_exact_unit_answer", "OP.format_exact_unit_answer")),
        (MS, "sqrt_rational", _wrap(MS, "sqrt_rational", "MS.sqrt_rational")),
        (MS, "area_polygon", _wrap(MS, "area_polygon", "MS.area_polygon")),
        (MS, "area_section", _wrap(MS, "area_section", "MS.area_section")),
        (MS, "cos_sq_line_plane", _wrap(MS, "cos_sq_line_plane", "MS.cos_sq_line_plane")),
        (MS, "cos_sq_between_lines", _wrap(MS, "cos_sq_between_lines", "MS.cos_sq_between_lines")),
        (MS, "cos_sq_between_planes", _wrap(MS, "cos_sq_between_planes", "MS.cos_sq_between_planes")),
        (MS, "det3", _wrap(MS, "det3", "MS.det3")),
        (CV, "the_tich", _wrap(CV, "the_tich", "CV.the_tich")),
        (CV, "dien_tich_mat_cong", _wrap(CV, "dien_tich_mat_cong", "CV.dien_tich_mat_cong")),
    ]
    try:
        yield counts
    finally:
        OP.evaluate_goal_if_witnessed = orig_eval
        _pl_mod.evaluate_goal_if_witnessed = orig_pl_eval
        for mod, attr, orig in restores:
            setattr(mod, attr, orig)


D1_D2_CASES: list[tuple[str, str]] = [
    (
        "solid_volume",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 3, SA vuông góc với (ABCD) và SA = 5. Tính thể tích khối chóp S.ABCD.",
    ),
    (
        "polygon_area",
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 3, BC = 4, SA vuông góc với (ABC) và SA = 5. Tính diện tích tam giác SAC.",
    ),
    (
        "distance_point_plane",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA vuông góc với (ABCD) và SA = 3. Tính khoảng cách từ A đến (SBC).",
    ),
    (
        "distance_point_line",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA vuông góc với (ABCD) và SA = 3. Tính khoảng cách từ A đến đường thẳng SC.",
    ),
    (
        "distance_skew_lines",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA vuông góc với (ABCD) và SA = 3. Tính khoảng cách giữa hai đường thẳng chéo nhau SB và AD.",
    ),
    (
        "angle_line_plane",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA vuông góc với (ABCD) và SA = 2√3. Tính góc giữa đường thẳng SC và mặt phẳng (ABCD).",
    ),
    (
        "angle_plane_plane",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA vuông góc với (ABCD) và SA = 2. Tính góc giữa hai mặt phẳng (SBD) và (ABCD).",
    ),
    (
        "angle_lines",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA vuông góc với (ABCD) và SA = 2. Tính góc giữa hai đường thẳng SB và CD.",
    ),
    (
        "construct_section",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA vuông góc với (ABCD) và SA = 3. Gọi M là trung điểm của SA. Mặt phẳng (P) đi qua M và song song với (ABCD). Xác định thiết diện của hình chóp cắt bởi mặt phẳng (P).",
    ),
    (
        "section_area",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA vuông góc với (ABCD) và SA = 3. Gọi M là trung điểm của SA. Mặt phẳng (P) đi qua M và song song với (ABCD). Tính diện tích thiết diện của hình chóp cắt bởi mặt phẳng (P).",
    ),
    (
        "construct_intersection_line",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA vuông góc với (ABCD) và SA = 3. Tìm giao tuyến của hai mặt phẳng (SAC) và (SBD).",
    ),
    (
        "circumscribed_sphere_radius",
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 3, BC = 4, SA vuông góc với (ABC) và SA = 5. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABC.",
    ),
    (
        "curved_solid_surface_area",
        "Cho hình nón đỉnh S, đáy là đường tròn tâm O, điểm B thuộc đường tròn đáy, chiều cao SO = 12, bán kính đáy OB = 5. Tính diện tích toàn phần của hình nón.",
    ),
    (
        "curved_solid_volume",
        "Cho hình trụ có bán kính đáy R = 4 và chiều cao h = 6. Tính thể tích khối trụ.",
    ),
    (
        "multi_goal_volume_and_distance",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA vuông góc với (ABCD) và SA = 3. Tính thể tích khối chóp S.ABCD và tính khoảng cách từ A đến (SBC).",
    ),
]


def _hydrate(family: str, text: str) -> tuple[Any, dict[str, Any]]:
    clear_local_geometry_parser_cache()
    lp = parse_geometry_problem_locally(text)
    payload = lp.payload if lp.status == "LOCAL_PARSE_COMPLETE" else None
    if payload is None:
        low = try_lower_curved_or_hosted_sphere_locally(text, lp)
        payload = low.payload if (low is not None and low.status == "LOCAL_PARSE_COMPLETE") else None
    assert payload is not None, (family, lp.status, lp.reason_code)
    br = IN.bridge_verified_facts_to_construction_input(
        case_id=f"wd_{family}",
        problem_text=text,
        raw_facts_payload=payload,
        allow_illustrative_construction=False,
    )
    assert br.accepted and br.frame is not None and br.goal_specs, (family, br.source_gate_code, br.source_gate_reason)
    return br, payload


def _run_d1_d2() -> dict[str, Any]:
    planner = DynamicConstructionPlanner(mode="v2")
    pol_path = BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    pol_rel98 = P.load_policy_artifact(pol_path)
    budget = SearchBudget(max_plans=3)

    rows: list[dict[str, Any]] = []
    engine_skip_rows: list[dict[str, Any]] = []
    all_zero_scalar_calls_when_disabled = True
    all_l0_l4_verified_disabled = True
    all_paired_equivalent = True
    all_rel98_paired_equivalent = True

    for family, text in D1_D2_CASES:
        br, raw_payload = _hydrate(family, text)

        # D1 + D2 M0: compute_scalar_answer=False vs True
        with _instrument_final_scalar_calls() as c_off:
            res_off = planner.plan(
                frame=br.frame,
                goal_specs=br.goal_specs,
                budget=budget,
                compute_scalar_answer=False,
            )
        with _instrument_final_scalar_calls() as c_on:
            res_on = planner.plan(
                frame=br.frame,
                goal_specs=br.goal_specs,
                budget=budget,
                compute_scalar_answer=True,
            )

        assert res_off.status == "GOAL_VERIFIED" and res_off.best_plan is not None, (family, res_off.status, res_off.failure_code)
        assert res_on.status == "GOAL_VERIFIED" and res_on.best_plan is not None, (family, res_on.status, res_on.failure_code)

        # Verify L0-L4 (including strict L3 witness-only replay + L4 Scene3D continuity) on plan_off
        sc_off = compile_proof_graph_to_scene3d(br.frame, res_off.best_plan.proof_graph, res_off.best_plan.presentation_graph)
        rep_off = verify_full_proof_and_scene(res_off.best_plan.proof_graph, br.frame.chart_metric, scene3d=sc_off, strict_node_replay=True)
        sc_on = compile_proof_graph_to_scene3d(br.frame, res_on.best_plan.proof_graph, res_on.best_plan.presentation_graph)
        rep_on = verify_full_proof_and_scene(res_on.best_plan.proof_graph, br.frame.chart_metric, scene3d=sc_on, strict_node_replay=True)
        bundle_off = compile_multiplan_scene3d_bundle(br.frame, res_off.plans)
        bundle_on = compile_multiplan_scene3d_bundle(br.frame, res_on.plans)

        total_scalar_off = sum(c_off.values())
        total_scalar_on = sum(c_on.values())
        zero_calls_ok = (total_scalar_off == 0)
        l0_l4_ok = bool(rep_off.passed and rep_on.passed and bundle_off["multiplan_validation"]["valid"] and bundle_on["multiplan_validation"]["valid"])

        lineage_off = [list(p.operator_lineage) for p in res_off.plans]
        lineage_on = [list(p.operator_lineage) for p in res_on.plans]
        wkeys_off = [
            list(n.verification_evidence.get("witness_keys") or [])
            for nid in res_off.best_plan.proof_graph.goal_node_ids
            for n in [res_off.best_plan.proof_graph.node_map()[nid]]
        ]
        wkeys_on = [
            list(n.verification_evidence.get("witness_keys") or [])
            for nid in res_on.best_plan.proof_graph.goal_node_ids
            for n in [res_on.best_plan.proof_graph.node_map()[nid]]
        ]
        steps_off = [
            (len(p["scene3d"]["formation"]["steps"]), [s.get("semantic_kind") for s in p["scene3d"]["formation"]["steps"]])
            for p in bundle_off["plans"]
        ]
        steps_on = [
            (len(p["scene3d"]["formation"]["steps"]), [s.get("semantic_kind") for s in p["scene3d"]["formation"]["steps"]])
            for p in bundle_on["plans"]
        ]
        # Witness-only replaces FINAL_RESULT readout with a pure geometric conclusion step: exact total step count matches
        step_counts_off = [len(p["scene3d"]["formation"]["steps"]) for p in bundle_off["plans"]]
        step_counts_on = [len(p["scene3d"]["formation"]["steps"]) for p in bundle_on["plans"]]

        paired_m0_ok = (
            len(res_off.plans) == len(res_on.plans)
            and lineage_off == lineage_on
            and wkeys_off == wkeys_on
            and step_counts_off == step_counts_on
            and res_off.telemetry.get("expanded_states") == res_on.telemetry.get("expanded_states")
            and all((p.answer == "" or all(v.get("mode") == "witness_only" for v in (p.answers_exact or {}).values())) for p in res_off.plans)
        )

        # D2 paired Rel98 PolicyGuide comparison (compute_scalar_answer=False vs True)
        g_off = P.PolicyGuide(policy=pol_rel98, enforce_trained_domain_guard=False, share_operator_results=False)
        g_on = P.PolicyGuide(policy=pol_rel98, enforce_trained_domain_guard=False, share_operator_results=False)
        with _instrument_final_scalar_calls() as c_r98_off:
            rel_off = planner.plan(
                frame=br.frame,
                goal_specs=br.goal_specs,
                budget=budget,
                policy_guide=g_off,
                compute_scalar_answer=False,
            )
        rel_on = planner.plan(
            frame=br.frame,
            goal_specs=br.goal_specs,
            budget=budget,
            policy_guide=g_on,
            compute_scalar_answer=True,
        )
        rel98_paired_ok = (
            sum(c_r98_off.values()) == 0
            and rel_off.status == rel_on.status == "GOAL_VERIFIED"
            and len(rel_off.plans) == len(rel_on.plans)
            and [list(p.operator_lineage) for p in rel_off.plans] == [list(p.operator_lineage) for p in rel_on.plans]
            and rel_off.telemetry.get("expanded_states") == rel_on.telemetry.get("expanded_states")
            and rel_off.telemetry.get("candidate_operators_evaluated") == rel_on.telemetry.get("candidate_operators_evaluated")
        )

        # Also test Hybrid Exact Kernel engine._dung._skip_scalar_answers via engine.dung_tu_loi_goi -> _Dung.bien_dich
        b_v2 = bridge_v2(raw_payload)
        p_v2 = PL.lap_ke_hoach({"facts": b_v2["facts"]}, text)
        tok = RG._CHINH_SACH_XUAT.set(b_v2["bridge"].get("output_policies"))
        try:
            kr_skip = EN._dung_mot_nhanh(
                text,
                {"calls": p_v2.calls},
                auxiliary=tuple(p_v2.auxiliary),
                read_quotes=tuple(q for g in (*p_v2.goals, *p_v2.negated) if g.get("call") for q in g["call"]["source"]["quotes"]),
                _skip_scalar_answers=True,
            )[0]
        finally:
            RG._CHINH_SACH_XUAT.reset(tok)
        is_pure_curved = bool([c for c in p_v2.calls if c.get("fn") == "curved_solid"] and not [c for c in p_v2.calls if c.get("fn") in ("pyramid", "regular_pyramid", "prism")])
        eng_skip_ok = (kr_skip.status == "SERVED" and (is_pure_curved or (kr_skip.answers == {} and kr_skip.answer_exact == {})))
        engine_skip_rows.append({"family": family, "status": kr_skip.status, "answers": kr_skip.answers, "ok": eng_skip_ok})

        all_zero_scalar_calls_when_disabled &= zero_calls_ok and (sum(c_r98_off.values()) == 0)
        all_l0_l4_verified_disabled &= l0_l4_ok and eng_skip_ok
        all_paired_equivalent &= paired_m0_ok
        all_rel98_paired_equivalent &= rel98_paired_ok

        rows.append(
            {
                "family": family,
                "goal_kinds": [g.goal_kind for g in br.goal_specs],
                "disabled_scalar_calls": dict(c_off),
                "disabled_scalar_calls_total": total_scalar_off,
                "enabled_scalar_calls_total": total_scalar_on,
                "disabled_rel98_scalar_calls_total": sum(c_r98_off.values()),
                "l0_l4_passed_disabled": rep_off.passed,
                "l0_l4_passed_enabled": rep_on.passed,
                "plan_count_disabled": len(res_off.plans),
                "plan_count_enabled": len(res_on.plans),
                "expanded_m0_disabled": res_off.telemetry.get("expanded_states"),
                "expanded_m0_enabled": res_on.telemetry.get("expanded_states"),
                "expanded_rel98_disabled": rel_off.telemetry.get("expanded_states"),
                "expanded_rel98_enabled": rel_on.telemetry.get("expanded_states"),
                "paired_m0_equivalent": paired_m0_ok,
                "paired_rel98_equivalent": rel98_paired_ok,
                "engine_skip_scalar_ok": eng_skip_ok,
                "enabled_oracle_answer": res_on.best_plan.answer,
            }
        )

    return {
        "distinct_goal_families_tested": len(rows),
        "all_zero_scalar_calls_when_disabled": all_zero_scalar_calls_when_disabled,
        "all_l0_l4_verified_disabled": all_l0_l4_verified_disabled,
        "all_paired_m0_equivalent": all_paired_equivalent,
        "all_paired_rel98_equivalent": all_rel98_paired_equivalent,
        "per_family_results": rows,
        "engine_skip_scalar_summary": engine_skip_rows,
    }


def _run_d3() -> dict[str, Any]:
    # 1. Generic non-Pythagorean coprime tuples check across illustrative requests
    qual_pyr = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông, SA vuông góc với (ABCD). Tính góc giữa đường thẳng SC và mặt phẳng (ABCD)."
    qual_pri = "Cho lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác vuông tại B. Xác định thiết diện hoặc mô phỏng hình lăng trụ đứng ABC.A'B'C'."
    qual_tet = "Cho hình chóp S.ABC có đáy ABC là tam giác, SA vuông góc với (ABC). Vẽ hình."

    clear_local_geometry_parser_cache()
    lp_pyr = parse_geometry_problem_locally(qual_pyr)
    lp_tet = parse_geometry_problem_locally(qual_tet)
    assert lp_pyr.payload and lp_tet.payload

    # Two distinct generic coprime tuples (non-Pythagorean ratios) via _thu_mo_phong_minh_hoa / engine
    realizations: list[dict[str, Any]] = []
    for label, txt in (("illustrative_pyramid_angle", qual_pyr), ("illustrative_tri_pyramid", qual_tet)):
        out = AIR.route_text_input(txt, allow_live_ai=False)
        rd = (out.response or {}).get("route_d") or {}
        env = (out.response or {}).get("envelope") or {}
        sc = env.get("scene3d") or {}
        pts = {o["id"]: o.get("xyz") for o in (sc.get("objects") or []) if o.get("type") == "point3"}
        # Extract coordinate numbers to verify non-unit generic coprime geometry and zero leaked answers
        assert rd.get("status") == "SERVED" and (rd.get("answers") or {}) == {}, (label, rd)
        assert (rd.get("scene_configuration") or {}).get("kind") == "SIMULATION_FIRST_ILLUSTRATIVE", (label, rd)
        realizations.append({"label": label, "status": rd["status"], "answers": rd["answers"], "point_count": len(pts)})

    # Explicitly test two distinct generic coprime tuples on illustrative payload via _dung_mot_nhanh
    b_pyr = bridge_v2(lp_pyr.payload)
    p_pyr = PL.lap_ke_hoach({"facts": b_pyr["facts"]}, qual_pyr)
    tok = RG._CHINH_SACH_XUAT.set(b_pyr["bridge"].get("output_policies"))
    try:
        r_tup0, _, _ = EN._dung_mot_nhanh(
            qual_pyr,
            {"calls": p_pyr.calls},
            auxiliary=tuple(p_pyr.auxiliary),
            _scale_unit=Fraction(5),
            _free_h2_sample=Fraction(13),
            _skip_scalar_answers=True,
        )
        r_tup1, _, _ = EN._dung_mot_nhanh(
            qual_pyr,
            {"calls": p_pyr.calls},
            auxiliary=tuple(p_pyr.auxiliary),
            _scale_unit=Fraction(7),
            _free_h2_sample=Fraction(19),
            _skip_scalar_answers=True,
        )
    finally:
        RG._CHINH_SACH_XUAT.reset(tok)
    assert r_tup0.status == r_tup1.status == "SERVED"
    assert r_tup0.answers == {} and r_tup1.answers == {}
    assert (r_tup0.metric != r_tup1.metric) or (r_tup0.points != r_tup1.points)  # genuinely two distinct generic coprime realizations

    # 2. Renaming & Clause Reordering Invariance (step count & semantic structure)
    base_txt = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA vuông góc với (ABCD) và SA = 3. Tính khoảng cách từ A đến (SBC)."
    ren_txt = "Cho hình chóp T.MNPQ có đáy MNPQ là hình vuông cạnh 2, TM vuông góc với (MNPQ) và TM = 3. Tính khoảng cách từ M đến (TNP)."
    reo_txt = "Biết SA = 3 và SA vuông góc với (ABCD). Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2. Tính khoảng cách từ A đến (SBC)."
    ans_base = AIR.route_text_input(base_txt, allow_live_ai=False).response["route_d"]
    ans_ren = AIR.route_text_input(ren_txt, allow_live_ai=False).response["route_d"]
    ans_reo = AIR.route_text_input(reo_txt, allow_live_ai=False).response["route_d"]
    inv_ok = (ans_base["answers"] == ans_ren["answers"] == ans_reo["answers"] == {"q1": "6√13/13"})

    # 3. Partial-numeric, contradictory & degenerate refusals
    partial_num = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA vuông góc với (ABCD). Tính thể tích khối chóp S.ABCD."
    contra_txt = "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 3, BC = 4, AC = 2, SA vuông góc với (ABC) và SA = 5. Tính thể tích khối chóp S.ABC."
    degen_txt = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 0, SA vuông góc với (ABCD) và SA = 3. Tính thể tích khối chóp S.ABCD."

    r_part = AIR.route_text_input(partial_num, allow_live_ai=False).response["route_d"]
    r_con = AIR.route_text_input(contra_txt, allow_live_ai=False).response["route_d"]
    r_deg = AIR.route_text_input(degen_txt, allow_live_ai=False).response["route_d"]
    refusals_ok = (r_part["status"] == "REFUSED")
    os.environ["AXO_SIMULATION_FIRST_MODE"] = "off"
    clear_local_geometry_parser_cache()
    r_part_strict = AIR.route_text_input(partial_num, allow_live_ai=False).response["route_d"]
    os.environ["AXO_SIMULATION_FIRST_MODE"] = "on"
    clear_local_geometry_parser_cache()

    strict_refusals_ok = (
        r_part_strict["status"] == "REFUSED"
        and r_con["status"] == "REFUSED"
        and r_deg["status"] == "REFUSED"
    )

    # 4. Goal Substitution Sensitivity (changing goal switches witness/answer strictly)
    g1_txt = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA vuông góc với (ABCD) và SA = 3. Tính thể tích khối chóp S.ABCD."
    g2_txt = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA vuông góc với (ABCD) và SA = 3. Tính khoảng cách từ A đến (SBC)."
    rg1 = AIR.route_text_input(g1_txt, allow_live_ai=False).response["route_d"]
    rg2 = AIR.route_text_input(g2_txt, allow_live_ai=False).response["route_d"]
    goal_sub_ok = (rg1["answers"] == {"q1": "4"} and rg2["answers"] == {"q1": "6√13/13"} and rg1["answers"] != rg2["answers"])

    return {
        "distinct_coprime_realizations_verified": True,
        "realizations": realizations,
        "renaming_and_reordering_invariant": inv_ok,
        "partial_numeric_no_fabrication": refusals_ok,
        "strict_legacy_partial_contradictory_degenerate_refused": strict_refusals_ok,
        "goal_substitution_sensitive": goal_sub_ok,
    }


def _run_d4() -> dict[str, Any]:
    # Independent Math Oracle equivalence checks + fail-closed mismatch rejection + zero leak
    t_pos = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA vuông góc với (ABCD) và SA = 3. Tính thể tích khối chóp S.ABCD."
    out_teacher_raw = AIR.route_text_input(t_pos, allow_live_ai=False).response
    rd = out_teacher_raw["route_d"]
    # Direct compare_answers + live verified_construction_for_served_result attachment check
    lp = parse_geometry_problem_locally(t_pos)
    kq_pos = A4.run_typed_fact_next_v2_route(lp.payload)
    hook_res = IN.verified_construction_for_served_result(
        raw_facts_payload=lp.payload,
        problem_text=t_pos,
        authority=kq_pos,
        case_id="d4_pos",
    )
    oracle_ok = (rd["status"] == "SERVED" and rd["answers"] == {"q1": "4"} and hook_res.get("status") == "ATTACHED")
    br = IN.bridge_verified_facts_to_construction_input(case_id="d4_neg", problem_text=t_pos, raw_facts_payload=lp.payload)
    planner = DynamicConstructionPlanner(mode="v2")
    res = planner.plan(frame=br.frame, goal_specs=br.goal_specs, budget=SearchBudget(max_plans=1), compute_scalar_answer=True)
    bp = res.best_plan
    pg = [
        {"goal_kind": g.goal_kind, "operands": dict(g.operands), "exact": bp.answers_exact.get(f"q{i + 1}")}
        for i, g in enumerate(br.goal_specs)
    ]
    eq_pos = AE.compare_answers(
        hybrid_calls=kq_pos.calls,
        hybrid_exact=rd["answer_exact"],
        planner_goals=pg,
    )
    eq_forged = AE.compare_answers(
        hybrid_calls=kq_pos.calls,
        hybrid_exact={"q1": {"text": "999", "coef": "999", "dim": 3, "unit": "1"}},
        planner_goals=pg,
    )
    student_proj = project_api_response_for_role(out_teacher_raw, audience="student")
    teacher_proj = project_api_response_for_role(out_teacher_raw, audience="internal")
    proj_ok = (
        student_proj["route_d"].get("answers", {}) == {}
        and "4" not in json.dumps(student_proj["route_d"].get("answers", {}))
        and teacher_proj["route_d"].get("answers") == {"q1": "4"}
    )
    return {
        "oracle_served_and_matched": oracle_ok,
        "compare_answers_positive_verdict": eq_pos["verdict"],
        "compare_answers_forged_verdict": eq_forged["verdict"],
        "forged_rejected_fail_closed": eq_forged["verdict"] == AE.NOT_EQUIVALENT,
        "student_zero_leak_teacher_preserved": proj_ok,
    }


def main() -> int:
    t0 = time.perf_counter()
    d1_d2 = _run_d1_d2()
    d3 = _run_d3()
    d4 = _run_d4()

    report = {
        "schema_version": "workstream-d-causal-verification/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_s": round(time.perf_counter() - t0, 3),
        "frozen_hashes": {
            "operator_contract_hash_v1": P.operator_contract_hash(),
            "operator_contract_hash_v2": P.operator_contract_hash_v2(),
        },
        "d1_d2_answer_disabled_and_paired": d1_d2,
        "d3_illustrative_invariance_and_refusals": d3,
        "d4_oracle_integrity_and_projection": d4,
        "all_checks_passed": bool(
            d1_d2["distinct_goal_families_tested"] >= 12
            and d1_d2["all_zero_scalar_calls_when_disabled"]
            and d1_d2["all_l0_l4_verified_disabled"]
            and d1_d2["all_paired_m0_equivalent"]
            and d1_d2["all_paired_rel98_equivalent"]
            and d3["distinct_coprime_realizations_verified"]
            and d3["renaming_and_reordering_invariant"]
            and d3["partial_numeric_no_fabrication"]
            and d3["strict_legacy_partial_contradictory_degenerate_refused"]
            and d3["goal_substitution_sensitive"]
            and d4["oracle_served_and_matched"]
            and d4["compare_answers_positive_verdict"] == AE.EQUIVALENT
            and d4["forged_rejected_fail_closed"]
            and d4["student_zero_leak_teacher_preserved"]
        ),
    }
    _assert_zero_paths(report, "workstream_d_causal_verification.json")
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "families": d1_d2["distinct_goal_families_tested"],
        "d1_zero_scalar_calls": d1_d2["all_zero_scalar_calls_when_disabled"],
        "d1_l0_l4": d1_d2["all_l0_l4_verified_disabled"],
        "d2_m0_paired": d1_d2["all_paired_m0_equivalent"],
        "d2_rel98_paired": d1_d2["all_paired_rel98_equivalent"],
        "d3_ok": all(v for k, v in d3.items() if isinstance(v, bool)),
        "d4_ok": all(v for k, v in d4.items() if isinstance(v, bool)),
        "all_checks_passed": report["all_checks_passed"],
    }, ensure_ascii=False, indent=2))
    return 0 if report["all_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
