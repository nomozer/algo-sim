# -*- coding: utf-8 -*-
"""Consolidated Educational Presentation Quality Rubric & Representative Acceptance Cases.

Unifies the previously chained ECQ/UCP/CRPF presentation rubrics and acceptance case builders
into a single reusable module backed directly by `scripts.eval_tools.benchmark_workloads`.
"""
from __future__ import annotations

from fractions import Fraction
import importlib.util
import json
import re
from typing import Any

from app.simulation.construction import presentation_adapter as PA
from scripts.eval_tools import benchmark_workloads as BW

_RAW_MACHINE_DISPLAY_RE = re.compile(
    r"(?:circ_sec|csolid_main|solid_main|sph_main|csec_\d+|\bS_ax\b|\bT_ax\b|\bOp\b|\bpl_[A-Za-z0-9_]+\b|\bln_[A-Za-z0-9_]+\b|\b[a-z]+_[a-z0-9_]+\b)"
)
_GENERIC_INIT_TEXT = "Khởi tạo hình ban đầu từ giả thiết của đề bài."
_GENERIC_CURVED_PHRASES = (
    "Quan sát tâm, bán kính và các tiếp điểm của mặt cầu.",
    "Quan sát kích thước hình học của khối tròn xoay để suy ra đại lượng cần tìm.",
    "Hoàn thiện thiết diện mặt phẳng cắt khối tròn xoay để tính các đại lượng liên quan.",
)
_BOILERPLATE_RE = re.compile(
    r"(?:bước dựng kế thừa trực tiếp|các đỉnh và yếu tố xác định đối tượng đã có đủ|các đối tượng tham gia phép tính đã xác định chính xác|hệ quy chiếu|chứng chỉ đại số|trạng thái hình học hợp lệ của bước liền trước|Mặt phẳng được xác định duy nhất từ các điểm không thẳng hàng và quan hệ hình học đã kiểm tra)",
    re.IGNORECASE | re.UNICODE,
)
BANNED_CRPF_PHRASES = (
    "Chứng nhận điểm",
    "đại lượng mục tiêu",
    "điều kiện trực giao",
    "mặt phẳng quy chiếu",
)
_BANNED_CRPF_RE = re.compile("|".join(re.escape(p) for p in BANNED_CRPF_PHRASES))


def _fix_title_from_frame(case_id: str, label: str, frame: Any) -> str:
    """Ensure harness display title matches actual frame vertex labels."""
    pts = sorted(str(k) for k in (getattr(frame, "points", None) or ()))
    if case_id == "P75_31_proj_sq_foot" and set(pts) >= {"K", "E", "F", "G", "H"}:
        return "Hình chóp K.EFGH đáy vuông — hình chiếu & chân đường cao"
    if "S.ABCD" in label and not {"S", "A", "B", "C", "D"}.issubset(set(pts)):
        return label.replace("S.ABCD ", "").replace(" S.ABCD", "")
    return label


def build_22_acceptance_cases(*, fix_frame_titles: bool = True) -> list[dict[str, Any]]:
    """Build 22 representative acceptance cases (21 renderable + 1 honest MISSING_GOAL boundary)."""
    wl185, _ = BW.load_cicesq_workloads()
    wl_by_id = {c["case_id"]: c for c in wl185}
    curved_by_id = {c["case_id"]: c for c in BW.build_genuine_curved_multiaction_suite()}
    cgvis_pkg = json.loads(
        (BW.CGVIS_DIR / "fixtures/cgvis_verified_geometry_reference_package.json").read_text(encoding="utf-8")
    )
    cgvis_by_id = {r["case_id"]: r for r in cgvis_pkg["records"]}
    circ_p7 = json.loads(
        (BW.CIRC_DIR / "cycle4/fixtures/ss1_phase7_compatibility_fixtures.json").read_text(encoding="utf-8")
    )["phase7_dev_payloads"]

    val_lines = (BW.SS1_P10_STORAGE / "dataset/val_labels.jsonl").read_text(encoding="utf-8").splitlines()
    p10_mid_can = next(
        json.loads(ln)["canonical"]
        for ln in val_lines
        if json.loads(ln)["case_id"] == "P10V-tetrahedron-midpoint_construction-6"
    )

    def _from_wl(cid: str, fam: str, cat: str, label: str, *, before_after_tag: str | None = None) -> dict[str, Any]:
        c = wl_by_id[cid]
        return {
            "case_id": cid,
            "family_bucket": fam,
            "category": cat,
            "label": label,
            "kind": "workload",
            "item": c,
            "problem_text": str(c.get("problem_text") or c["frame"].problem_text),
            "render_in_browser": True,
            "before_after_tag": before_after_tag,
        }

    def _from_payload(
        cid: str,
        fam: str,
        cat: str,
        label: str,
        pay: dict[str, Any],
        *,
        expected_b7b: str = "GOAL_VERIFIED",
        before_after_tag: str | None = None,
    ) -> dict[str, Any]:
        return {
            "case_id": cid,
            "family_bucket": fam,
            "category": cat,
            "label": label,
            "kind": "typed_fact_next_v2",
            "payload": pay,
            "problem_text": str(pay["problem_text"]),
            "expected_b7b": expected_b7b,
            "render_in_browser": expected_b7b == "GOAL_VERIFIED",
            "before_after_tag": before_after_tag,
        }

    specs = [
        _from_wl("P75_01_dpp_rect_pyr", "pyramid", "01_pyramid_distance_pt_plane", "Chóp S.ABCD đáy chữ nhật — khoảng cách điểm-mặt", before_after_tag="pyramid"),
        _from_payload("CGVIS_REF_S1_TETRA_PARAPHRASE_VOL", "pyramid", "02_tetrahedron_perp_edge", "Tứ diện H.UVW cạnh HU vuông góc đáy — thể tích", cgvis_by_id["CGVIS_REF_S1_TETRA_PARAPHRASE_VOL"]["canonical_typed_fact_next_v2"]),
        _from_wl("P75_31_proj_sq_foot", "pyramid", "03_pyramid_projection", "Chóp đều S.ABCD — hình chiếu & chân đường cao"),
        _from_wl("P75_67_m0_cuboid_vol", "prism_cuboid", "04_cuboid_volume", "Hình hộp chữ nhật — thể tích"),
        _from_wl("P75_66_m0_cube_diag", "prism_cuboid", "05_cube_diagonal", "Hình lập phương — độ dài đường chéo"),
        _from_wl("S2_17_prism_eqtri23_dihedral_ApBC_ABC", "prism_cuboid", "06_right_prism_dihedral", "Lăng trụ tam giác đều — góc nhị diện"),
        _from_wl("P75_29_sec_cube_construct", "section", "07_section_cube_3pts", "Hình lập phương — thiết diện 3 điểm", before_after_tag="section"),
        _from_wl("S2_19_rightsq24_parallel_sec_M", "section", "08_section_parallel_plane", "Thiết diện song song mặt phẳng"),
        _from_payload("CGVIS_REF_S2_CONSTRAINED_SECTION", "section", "09_section_constrained", "Thiết diện qua điều kiện song song hai đường", cgvis_by_id["CGVIS_REF_S2_CONSTRAINED_SECTION"]["canonical_typed_fact_next_v2"]),
        _from_wl("P75_30_sec_prism_construct", "section", "10_section_prism", "Lăng trụ — thiết diện mặt phẳng"),
        _from_wl("P75_12_alp_rtri_pyr", "angle_distance", "11_angle_line_plane", "Góc giữa đường thẳng và mặt phẳng"),
        _from_wl("P75_17_dih_sq_pyr", "angle_distance", "12_angle_dihedral", "Góc nhị diện giữa hai mặt phẳng"),
        _from_wl("P75_07_skew_sq_pyr", "angle_distance", "13_skew_common_perp", "Đoạn vuông góc chung hai đường chéo nhau"),
        _from_payload("P7_D04", "derived_point", "14_described_points", "Điểm mô tả kết hợp (trung điểm + trọng tâm)", circ_p7["P7_D04"]["payload"]),
        _from_wl("P75_57_deep_ratio_dpl", "derived_point", "15_ratio_point_dpl", "Điểm chia tỉ số & khoảng cách điểm-đường"),
        _from_wl("P75_02_dpp_rtri_pyr", "multiplan", "16_multiplan_alternatives", "Đa phương án dựng hình khác chiến lược"),
        _from_wl("P75_47_mg_rtri", "multi_goal", "17_multi_goal_poly", "Bài toán đa mục tiêu (khoảng cách + góc + mặt cầu)"),
        _from_payload("CGVIS_REF_C3_CONE_AXIAL_AND_VOL", "curved_cone", "18_cone_axial_plane_vol", "Hình nón & mặt phẳng qua trục (Q) — thể tích", cgvis_by_id["CGVIS_REF_C3_CONE_AXIAL_AND_VOL"]["canonical_typed_fact_next_v2"], before_after_tag="cone"),
        {
            "case_id": "CPSEQ_CURVED_CONE_1",
            "family_bucket": "curved_cone",
            "category": "19_cone_parallel_section_subsolid",
            "label": "Hình nón cắt song song đáy & khối nón con",
            "kind": "workload",
            "item": curved_by_id["CPSEQ_CURVED_CONE_1"],
            "problem_text": str(curved_by_id["CPSEQ_CURVED_CONE_1"]["frame"].problem_text),
            "render_in_browser": True,
            "before_after_tag": None,
        },
        {
            "case_id": "CPSEQ_CURVED_CYL_1",
            "family_bucket": "curved_cylinder",
            "category": "20_cylinder_circular_section",
            "label": "Hình trụ & thiết diện tròn",
            "kind": "workload",
            "item": curved_by_id["CPSEQ_CURVED_CYL_1"],
            "problem_text": str(curved_by_id["CPSEQ_CURVED_CYL_1"]["frame"].problem_text),
            "render_in_browser": True,
            "before_after_tag": "cylinder",
        },
        _from_wl("SEC_SPHERE_AT_DIST", "curved_sphere", "21_sphere_plane_section", "Mặt cầu & thiết diện đường tròn (C)", before_after_tag="sphere"),
        _from_payload(
            "P10V-tetrahedron-midpoint_construction-6",
            "boundary_highlight_geometry",
            "22_pure_construction_boundary",
            "Mục tiêu dựng thuần túy highlight_geometry (biên phối hợp SS1+SS2 tại MISSING_GOAL)",
            p10_mid_can,
            expected_b7b="BRIDGE_REFUSED",
        ),
    ]
    if fix_frame_titles:
        for sp in specs:
            fr = (sp.get("item") or {}).get("frame")
            if fr is not None:
                sp["label"] = _fix_title_from_frame(str(sp["case_id"]), str(sp["label"]), fr)
    return specs


def build_22_sample_envelopes() -> list[dict[str, Any]]:
    """Build lightweight UI envelopes for all official frontend samples (`geometry-samples` + `advanced-geometry-samples`)."""
    envelopes: list[dict[str, Any]] = []
    for fname in ("geometry-samples.json", "advanced-geometry-samples.json"):
        fp = BW.FRONTEND_DIR / "src" / "data" / fname
        data = json.loads(fp.read_text(encoding="utf-8"))
        for s in data.get("samples") or ():
            env = s.get("envelope") if isinstance(s.get("envelope"), dict) else {}
            sc = env.get("scene3d") or s.get("scene3d")
            if not isinstance(sc, dict):
                continue
            sid = str(s.get("id"))
            title = str(env.get("title") or s.get("title") or sid)
            pt = str(s.get("problemText") or s.get("prompt") or title)
            envelopes.append({
                "status": "ok",
                "simulation_id": str(env.get("simulation_id") or "generic.semantic_program"),
                "domain": "geometry",
                "visual_mode": str(env.get("visual_mode") or "3d"),
                "title": title,
                "description": f"Official Sample ({fname})",
                "problem_statement": pt,
                "config": env.get("config") or {"spec_version": "1.0", "title": title, "frames": []},
                "scene3d": sc,
                "alternative_plans": [],
                "ucp_meta": {
                    "case_id": sid,
                    "family_bucket": f"sample:{s.get('group') or s.get('category') or fname}",
                    "is_reference_sample": True,
                    "source_file": fname,
                    "forbidden_target_tokens": [],
                },
            })
    return envelopes


def build_12_generalization_cases() -> list[dict[str, Any]]:
    """Load `build_12_generalization_cases` from `backend/tests/test_crpf_point_provenance_and_pedagogy.py`."""
    mod_path = BW.BACKEND_DIR / "tests" / "test_crpf_point_provenance_and_pedagogy.py"
    spec = importlib.util.spec_from_file_location("_crpf_gen_cases_mod", mod_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.build_12_generalization_cases()


def _collect_visible_strings_for_machine_scan(scene3d: dict[str, Any]) -> list[str]:
    out: list[str] = []
    for o in scene3d.get("objects") or ():
        for k in ("label", "display_label", "notation"):
            v = o.get(k)
            if isinstance(v, str) and v.strip():
                out.append(v.strip())
    for st in (scene3d.get("formation") or {}).get("steps") or ():
        for k in ("learner_text", "title"):
            v = st.get(k)
            if isinstance(v, str) and v.strip():
                out.append(v.strip())
    return out


def _check_monotonic_and_no_future(scene3d: dict[str, Any]) -> tuple[bool, list[str]]:
    steps = (scene3d.get("formation") or {}).get("steps") or []
    scene_ids = {str(o.get("id") or "") for o in (scene3d.get("objects") or ())}
    issues: list[str] = []
    prev_vis: set[str] = set()
    for idx, st in enumerate(steps):
        vis = [str(x) for x in (st.get("visible_ids") or ()) if str(x) in scene_ids]
        vis_set = set(vis)
        retired = {str(x) for x in (st.get("retired_ids") or ())}
        dropped = (prev_vis - vis_set) - retired
        if dropped:
            issues.append(f"step_{idx}:dropped={sorted(dropped)}")
        for rk in ("created_ids", "focus_ids"):
            for x in st.get(rk) or ():
                sx = str(x)
                if sx in scene_ids and sx not in vis_set and not any(
                    o.get("id") == sx and o.get("type") == "quantity" for o in (scene3d.get("objects") or ())
                ):
                    issues.append(f"step_{idx}:{rk}={sx}_not_in_visible_ids")
        prev_vis = vis_set
    return len(issues) == 0, issues


def score_scene_ucp_quality(
    *,
    case_id: str,
    problem_text: str,
    frame: Any,
    scene3d: dict[str, Any],
    student_zero_leak: bool,
    multiplan_valid: bool | None = None,
    editability_ok: bool | None = None,
) -> dict[str, Any]:
    """Educational & Visual Presentation Rubric (10 criteria, max 20)."""
    objs = list(scene3d.get("objects") or ())
    by_id = {str(o.get("id")): o for o in objs if o.get("id")}
    steps = list((scene3d.get("formation") or {}).get("steps") or ())
    events = list(scene3d.get("events") or ())
    n_steps = len(steps)

    step0_vis = set(str(x) for x in (steps[0].get("visible_ids") or ())) if steps else set()
    primary_solids = [o["id"] for o in objs if o["id"] in ("solid_main", "csolid_main", "sph_main") or o.get("type") in ("solid", "curved_solid")]
    solid_at_step0 = bool(step0_vis & set(primary_solids))
    close_idx = next((i for i, st in enumerate(steps) if set(st.get("created_ids") or ()) & set(primary_solids)), 0)
    is_standalone_sphere = any(by_id[s].get("curved_kind") == "ball" and by_id[s].get("origin") == "given" for s in primary_solids if s in by_id)
    has_sphere_ref_in_step0 = "sph_main__radius" in step0_vis and "sph_main" in step0_vis
    if is_standalone_sphere:
        c1 = 2 if (close_idx == 0 and has_sphere_ref_in_step0) else (1 if close_idx >= 1 else 0)
    elif solid_at_step0 and n_steps > 1:
        c1 = 0
    elif not solid_at_step0 and close_idx >= 2:
        c1 = 2
    else:
        c1 = 1

    mono_ok, mono_issues = _check_monotonic_and_no_future(scene3d)
    upright_ok = True
    solid_main = by_id.get("solid_main")
    if solid_main and isinstance(solid_main.get("faces"), list) and isinstance(solid_main.get("vertex_ids"), list):
        vids = solid_main["vertex_ids"]
        faces = solid_main["faces"]
        pts_z = {
            oid: float(Fraction(str(o["xyz"][2])))
            for oid, o in by_id.items()
            if o.get("type") == "point3" and isinstance(o.get("xyz"), list) and len(o["xyz"]) == 3
        }
        if faces and len(faces[0]) >= 3 and len(vids) <= 6:
            base_z_vals = [pts_z[vids[idx]] for idx in faces[0] if idx < len(vids) and vids[idx] in pts_z]
            non_base_z = [pts_z[vid] for i, vid in enumerate(vids) if i not in set(faces[0]) and vid in pts_z]
            if base_z_vals and non_base_z:
                if sum(non_base_z) / len(non_base_z) <= sum(base_z_vals) / len(base_z_vals) + 1e-4 and abs(max(base_z_vals) - min(base_z_vals)) < 1e-4:
                    upright_ok = False
    c2 = 2 if (mono_ok and upright_ok and (not solid_at_step0 or is_standalone_sphere)) else (1 if mono_ok else 0)

    frame_plane_ids = {pl for pl in (getattr(frame, "planes", None) or ()) if not str(pl).startswith(("day_", "mat_", "pl_base"))}
    missing_frame_planes = [pl for pl in frame_plane_ids if pl not in by_id]
    c3 = 2 if not missing_frame_planes else (1 if len(missing_frame_planes) < len(frame_plane_ids) else 0)

    has_sec = any(o.get("type") == "section" and (o.get("source") or {}).get("producing_operation_id") == "op.polyhedron_plane_section" for o in objs)
    sec_prog_entries = []
    for st in steps:
        gp = st.get("geometry_progress")
        if isinstance(gp, dict):
            sec_prog_entries.append(gp)
        elif isinstance(gp, list):
            sec_prog_entries.extend(item for item in gp if isinstance(item, dict))
    if not has_sec:
        has_curved_sec = any(o.get("surface_role") == "SECTION_REGION" or (o.get("type") == "circle3" and o.get("origin") == "derived") for o in objs)
        sec_steps = [st for st in steps if any(by_id.get(x, {}).get("surface_role") == "SECTION_REGION" or (by_id.get(x, {}).get("type") == "circle3" and by_id.get(x, {}).get("origin") == "derived") for x in (st.get("created_ids") or ()))]
        c4 = 2 if (not has_curved_sec or len(sec_steps) >= 1) else 1
    else:
        has_unclosed = any(ent.get("closed") is False for ent in sec_prog_entries)
        has_closed = any(ent.get("closed") is True for ent in sec_prog_entries)
        c4 = 2 if (len(sec_prog_entries) >= 2 and has_unclosed and has_closed) else (1 if sec_prog_entries else 0)

    step_texts = [str(st.get("learner_text") or "") for st in steps]
    all_prose = [
        *[str(st.get(k) or "") for st in steps for k in ("learner_text", "pedagogical_subtitle", "justification_text")],
        *[str(ev.get(k) or "") for ev in events for k in ("explanation", "pedagogical_subtitle", "justification_text")],
    ]
    generic_hits = [t for t in step_texts if t.strip() == _GENERIC_INIT_TEXT or any(gp in t for gp in _GENERIC_CURVED_PHRASES)]
    boiler_hits = [t for t in all_prose if t and _BOILERPLATE_RE.search(t)]
    c5 = 2 if (len(generic_hits) == 0 and len(boiler_hits) == 0 and all(len(t.strip()) >= 12 for t in step_texts)) else (1 if len(boiler_hits) == 0 else 0)

    vis_strings = _collect_visible_strings_for_machine_scan(scene3d)
    raw_hits = [{"text": vs, "tokens": _RAW_MACHINE_DISPLAY_RE.findall(vs)} for vs in vis_strings if _RAW_MACHINE_DISPLAY_RE.findall(vs)]
    c6 = 2 if len(raw_hits) == 0 else (1 if len(raw_hits) <= 2 else 0)

    obs_steps = [
        st for st in steps
        if st.get("presentation_role") == "OBSERVATION"
        or st.get("semantic_kind") in ("OBSERVATION", "FINAL_RESULT")
        or bool(st.get("readout_ids"))
    ]
    c7 = 2 if len(obs_steps) >= 1 and len(steps) >= 3 else (1 if obs_steps else 0)

    deltas_ok = True
    empty_deltas = []
    prev_v: set[str] = set()
    for i, st in enumerate(steps):
        cur_v = set(str(x) for x in (st.get("visible_ids") or ()))
        added = cur_v - prev_v
        has_hl = bool(st.get("highlighted_ids") or st.get("readout_ids") or st.get("geometry_progress"))
        if not added and not has_hl:
            deltas_ok = False
            empty_deltas.append(i)
        prev_v = cur_v
    c8 = 2 if deltas_ok else (1 if len(empty_deltas) <= 1 else 0)
    c9 = 2 if student_zero_leak else 0
    c10 = 2 if (editability_ok is True and multiplan_valid is not False) else (0 if (editability_ok is False or multiplan_valid is False) else 1)

    just_steps = [i for i, st in enumerate(steps) if str(st.get("justification_text") or "").strip()]
    scores = {
        "c1_progressive_solid_construction": c1,
        "c2_zero_premature_and_upright_geometry": c2,
        "c3_source_grounded_premise_visibility": c3,
        "c4_section_progression_clarity": c4,
        "c5_clean_vietnamese_no_boilerplate": c5,
        "c6_zero_internal_display_ids": c6,
        "c7_construction_vs_observation_clarity": c7,
        "c8_visual_delta_per_step": c8,
        "c9_student_safe_zero_answer_leak": c9,
        "c10_step_editor_and_multiplan_compat": c10,
    }
    return {
        "case_id": case_id,
        "step_count": n_steps,
        "solid_close_step_index": close_idx,
        "upright_pyramid_ok": upright_ok,
        "boilerplate_hits": boiler_hits,
        "selective_justification_steps": just_steps,
        "generic_phrase_hits": generic_hits,
        "raw_machine_display_hits": raw_hits[:10],
        "empty_delta_steps": empty_deltas,
        "mono_issues": mono_issues,
        "scores": scores,
        "total_score": sum(scores.values()),
        "max_score": 20,
    }


def score_scene_crpf_quality(
    *,
    case_id: str,
    problem_text: str,
    frame: Any,
    scene3d: dict[str, Any],
    student_zero_leak: bool,
    multiplan_valid: bool | None = None,
    editability_ok: bool | None = None,
) -> dict[str, Any]:
    """Run presentation rubric plus point-provenance and banned-jargon pedagogical checks."""
    base = score_scene_ucp_quality(
        case_id=case_id,
        problem_text=problem_text,
        frame=frame,
        scene3d=scene3d,
        student_zero_leak=student_zero_leak,
        multiplan_valid=multiplan_valid,
        editability_ok=editability_ok,
    )
    prov_rep = PA.validate_point_provenance_and_visibility(scene3d)
    steps = list((scene3d.get("formation") or {}).get("steps") or ())
    events = list(scene3d.get("events") or ())
    prose = [
        *[str(st.get(k) or "") for st in steps for k in ("learner_text", "pedagogical_subtitle", "justification_text")],
        *[str(ev.get(k) or "") for ev in events for k in ("explanation", "pedagogical_subtitle", "justification_text")],
    ]
    banned_hits = [p for p in prose if p and _BANNED_CRPF_RE.search(p)]
    if banned_hits:
        base["scores"]["c5_clean_vietnamese_no_boilerplate"] = 0
        base["total_score"] = sum(base["scores"].values())
    if not prov_rep["valid"]:
        base["scores"]["c2_zero_premature_and_upright_geometry"] = min(
            base["scores"]["c2_zero_premature_and_upright_geometry"], 1
        )
        base["total_score"] = sum(base["scores"].values())

    objs = list(scene3d.get("objects") or ())
    pts = [o for o in objs if o.get("type") == "point3"]
    base["crpf_checks"] = {
        "provenance_valid": bool(prov_rep["valid"]),
        "provenance_issue_count": int(prov_rep["issue_count"]),
        "provenance_issues": list(prov_rep["issues"]),
        "point_count": len(pts),
        "free_representative_points": [o["id"] for o in pts if (o.get("point_provenance") or {}).get("is_free_representative")],
        "uniquely_determined_points": [o["id"] for o in pts if o.get("point_provenance") and not (o.get("point_provenance") or {}).get("is_free_representative")],
        "banned_phrase_hits": banned_hits,
    }
    return base
