# -*- coding: utf-8 -*-
"""Representative Acceptance Cases & 10-Criterion (0-2) Educational Quality Rubric for ECQCLQ."""
from __future__ import annotations

import json
import re
from typing import Any

import ecq_common as E

_RAW_MACHINE_DISPLAY_RE = re.compile(
    r"(?:circ_sec|csolid_main|solid_main|sph_main|csec_\d+|\bS_ax\b|\bT_ax\b|\bOp\b|\bpl_[A-Za-z0-9_]+\b|\bln_[A-Za-z0-9_]+\b|\b[a-z]+_[a-z0-9_]+\b)"
)
_GENERIC_INIT_TEXT = "Khởi tạo hình ban đầu từ giả thiết của đề bài."
_GENERIC_CURVED_PHRASES = (
    "Quan sát tâm, bán kính và các tiếp điểm của mặt cầu.",
    "Quan sát kích thước hình học của khối tròn xoay để suy ra đại lượng cần tìm.",
    "Hoàn thiện thiết diện mặt phẳng cắt khối tròn xoay để tính các đại lượng liên quan.",
)


def build_22_acceptance_cases() -> list[dict[str, Any]]:
    """Build the 22 representative acceptance cases (21 renderable + 1 honest MISSING_GOAL boundary)."""
    sys_path_cpseq = str(E.CPSEQ_TOOLS)
    import sys
    if sys_path_cpseq not in sys.path:
        sys.path.insert(0, sys_path_cpseq)
    import run_cpseq_cycle2_model2 as M2  # noqa: E402

    wl185, _ = E.SV.C.S.load_cicesq_workloads()
    wl_by_id = {c["case_id"]: c for c in wl185}
    curved = M2._build_genuine_curved_multiaction_suite()
    curved_by_id = {c["case_id"]: c for c in curved}
    cgvis_pkg = json.loads((E.CGVIS_DIR / "fixtures/cgvis_verified_geometry_reference_package.json").read_text(encoding="utf-8"))
    cgvis_by_id = {r["case_id"]: r for r in cgvis_pkg["records"]}
    circ_p7 = json.loads((E.CIRC_DIR / "cycle4/fixtures/ss1_phase7_compatibility_fixtures.json").read_text(encoding="utf-8"))["phase7_dev_payloads"]

    val_lines = (E.SS1_P10_STORAGE / "dataset/val_labels.jsonl").read_text(encoding="utf-8").splitlines()
    p10_mid_can = next(json.loads(ln)["canonical"] for ln in val_lines if json.loads(ln)["case_id"] == "P10V-tetrahedron-midpoint_construction-6")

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

    def _from_payload(cid: str, fam: str, cat: str, label: str, pay: dict[str, Any], *, expected_b7b: str = "GOAL_VERIFIED", before_after_tag: str | None = None) -> dict[str, Any]:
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
    return specs


def load_reference_samples_summary() -> list[dict[str, Any]]:
    """Inspect all 22 official Axo samples in WT-01 frontend/src/data (read-only reference audit)."""
    out: list[dict[str, Any]] = []
    for fname in ("geometry-samples.json", "advanced-geometry-samples.json"):
        fp = E.REPO_ROOT / "frontend" / "src" / "data" / fname
        data = json.loads(fp.read_text(encoding="utf-8"))
        for s in data.get("samples") or ():
            env = s.get("envelope") if isinstance(s.get("envelope"), dict) else {}
            sc = env.get("scene3d") or s.get("scene3d") or {}
            objs = sc.get("objects") or []
            steps = ((sc.get("formation") or {}).get("steps") or [])
            roles_seq = [st.get("formation_roles") for st in steps if st.get("formation_roles")]
            has_progress = any(isinstance(st.get("geometry_progress"), dict) for st in steps)
            step0_vis = set(steps[0].get("visible_ids") or ()) if steps else set()
            solid_ids = {o.get("id") for o in objs if o.get("type") in ("solid", "curved_solid")}
            premature_solid = bool(steps and len(steps) > 1 and (step0_vis & solid_ids))
            texts = [str(st.get("learner_text") or st.get("title") or "") for st in steps]
            machine_hits = [t for t in texts if _RAW_MACHINE_DISPLAY_RE.search(t)]
            out.append({
                "source_file": fname,
                "id": str(s.get("id")),
                "title": str(env.get("title") or s.get("title") or s.get("id") or ""),
                "category": str(s.get("group") or s.get("category") or ""),
                "object_count": len(objs),
                "step_count": len(steps),
                "premature_solid_at_step0": premature_solid,
                "uses_geometry_progress": has_progress,
                "formation_roles_sequence": roles_seq[:8],
                "machine_token_hits_in_text": len(machine_hits),
                "sample_steps_preview": texts[:4],
                "scene3d": sc,
                "problem_statement": str(s.get("problemText") or s.get("prompt") or env.get("title") or ""),
            })
    return out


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
    steps = ((scene3d.get("formation") or {}).get("steps") or [])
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
            for x in (st.get(rk) or ()):
                sx = str(x)
                if sx in scene_ids and sx not in vis_set and not any(o.get("id") == sx and o.get("type") == "quantity" for o in (scene3d.get("objects") or ())):
                    issues.append(f"step_{idx}:{rk}={sx}_not_in_visible_ids")
        prev_vis = vis_set
    return len(issues) == 0, issues


def score_scene_educational_quality(
    *,
    case_id: str,
    problem_text: str,
    frame: Any,
    scene3d: dict[str, Any],
    student_zero_leak: bool,
    multiplan_valid: bool | None = None,
    editability_ok: bool | None = None,
) -> dict[str, Any]:
    """Objective 10-criterion (0-2 each, max 20) Educational Construction Quality Rubric."""
    objs = list(scene3d.get("objects") or ())
    by_id = {str(o.get("id")): o for o in objs if o.get("id")}
    steps = list((scene3d.get("formation") or {}).get("steps") or ())
    n_steps = len(steps)

    # 1. Progressive solid construction (0=dumped at step0, 1=partial split, 2=progressive base->height/edges->solid>=3 init steps or sphere>=2)
    step0_vis = set(str(x) for x in (steps[0].get("visible_ids") or ())) if steps else set()
    primary_solids = [o["id"] for o in objs if o["id"] in ("solid_main", "csolid_main", "sph_main") or o.get("type") in ("solid", "curved_solid")]
    solid_at_step0 = bool(step0_vis & set(primary_solids))
    close_idx = next((i for i, st in enumerate(steps) if set(st.get("created_ids") or ()) & set(primary_solids)), 0)
    is_sphere_only = any(by_id[s].get("curved_kind") == "ball" for s in primary_solids if s in by_id)
    if solid_at_step0 and n_steps > 1:
        c1 = 0
    elif not solid_at_step0 and ((is_sphere_only and close_idx >= 1) or (not is_sphere_only and close_idx >= 2)):
        c1 = 2
    else:
        c1 = 1

    # 2. Zero premature final solid / no future objects / monotonic visible_ids
    mono_ok, mono_issues = _check_monotonic_and_no_future(scene3d)
    if not solid_at_step0 and mono_ok:
        c2 = 2
    elif mono_ok:
        c2 = 1
    else:
        c2 = 0

    # 3. Source-grounded premise visibility (explicit cutting/axial frame planes appear cleanly without ungrounded invention)
    frame_plane_ids = {
        pl for pl in (getattr(frame, "planes", None) or ())
        if not str(pl).startswith(("day_", "mat_", "pl_base"))
    }
    missing_frame_planes = [pl for pl in frame_plane_ids if pl not in by_id]
    if not missing_frame_planes and (not frame_plane_ids or all(by_id[pl].get("origin") == "given" for pl in frame_plane_ids if pl in by_id)):
        c3 = 2
    elif len(missing_frame_planes) < len(frame_plane_ids):
        c3 = 1
    else:
        c3 = 0

    # 4. Section / derived geometry progression clarity
    has_sec = any(
        o.get("type") == "section"
        and (o.get("source") or {}).get("producing_operation_id") == "op.polyhedron_plane_section"
        for o in objs
    )
    sec_prog_entries: list[dict[str, Any]] = []
    for st in steps:
        gp = st.get("geometry_progress")
        if isinstance(gp, dict):
            sec_prog_entries.append(gp)
        elif isinstance(gp, list):
            sec_prog_entries.extend(item for item in gp if isinstance(item, dict))
    if not has_sec:
        has_curved_sec = any(o.get("surface_role") == "SECTION_REGION" or o.get("type") == "circle3" and o.get("origin") == "derived" for o in objs)
        sec_steps = [
            st for st in steps
            if any(
                by_id.get(x, {}).get("surface_role") == "SECTION_REGION"
                or (by_id.get(x, {}).get("type") == "circle3" and by_id.get(x, {}).get("origin") == "derived")
                for x in (st.get("created_ids") or ())
            )
        ]
        c4 = 2 if (not has_curved_sec or len(sec_steps) >= 1) else 1
    else:
        has_unclosed = any(ent.get("closed") is False for ent in sec_prog_entries)
        has_closed = any(ent.get("closed") is True for ent in sec_prog_entries)
        c4 = 2 if (len(sec_prog_entries) >= 2 and has_unclosed and has_closed) else (1 if sec_prog_entries else 0)

    # 5. Geometry-aware specific Vietnamese wording (no generic INIT/GOAL templates)
    step_texts = [str(st.get("learner_text") or "") for st in steps]
    generic_hits = [
        t for t in step_texts
        if t.strip() == _GENERIC_INIT_TEXT or any(gp in t for gp in _GENERIC_CURVED_PHRASES)
    ]
    c5 = 2 if (len(generic_hits) == 0 and all(len(t.strip()) >= 12 for t in step_texts)) else (1 if len(generic_hits) <= 1 else 0)

    # 6. Zero raw internal/machine IDs in displayed labels, notations, or learner_text
    vis_strings = _collect_visible_strings_for_machine_scan(scene3d)
    raw_hits = []
    for vs in vis_strings:
        m = _RAW_MACHINE_DISPLAY_RE.findall(vs)
        if m:
            raw_hits.append({"text": vs, "tokens": m})
    c6 = 2 if len(raw_hits) == 0 else (1 if len(raw_hits) <= 2 else 0)

    # 7. Clear separation between Construction vs Observation/Readout steps
    obs_steps = [
        st for st in steps
        if st.get("presentation_role") == "OBSERVATION" or st.get("semantic_kind") in ("OBSERVATION", "FINAL_RESULT")
    ]
    constr_steps = [st for st in steps if st not in obs_steps]
    has_explicit_obs_role = any(st.get("presentation_role") == "OBSERVATION" for st in steps)
    c7 = 2 if (has_explicit_obs_role and len(constr_steps) >= 2 and len(obs_steps) >= 1) else (1 if len(obs_steps) >= 1 else 0)

    # 8. Visual delta per step (every non-observation step adds visible objects or highlights/closes a face cleanly)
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

    # 9. Student-safe zero-answer-leak verification
    c9 = 2 if student_zero_leak else 0

    # 10. B7b Step Editor & Multi-Plan compatibility
    if editability_ok is True and (multiplan_valid is not False):
        c10 = 2
    elif editability_ok is False or multiplan_valid is False:
        c10 = 0
    else:
        c10 = 1

    scores = {
        "c1_progressive_solid_construction": c1,
        "c2_zero_premature_solid_and_monotonic": c2,
        "c3_source_grounded_premise_visibility": c3,
        "c4_section_progression_clarity": c4,
        "c5_geometry_aware_vietnamese_wording": c5,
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
        "solid_exposed_at_step0": solid_at_step0,
        "missing_frame_planes": sorted(missing_frame_planes),
        "generic_phrase_hits": generic_hits,
        "raw_machine_display_hits": raw_hits[:10],
        "empty_delta_steps": empty_deltas,
        "mono_issues": mono_issues,
        "scores": scores,
        "total_score": sum(scores.values()),
        "max_score": 20,
    }
