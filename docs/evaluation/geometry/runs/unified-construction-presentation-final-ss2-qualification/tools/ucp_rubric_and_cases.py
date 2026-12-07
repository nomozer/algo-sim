# -*- coding: utf-8 -*-
"""Representative Acceptance Cases, 22 Official Samples & Strengthened Educational Quality Rubric for UCPFSQ."""
from __future__ import annotations

import json
import re
from typing import Any

import ucp_common as U
import ecq_rubric_and_cases as ER

_RAW_MACHINE_DISPLAY_RE = ER._RAW_MACHINE_DISPLAY_RE
_GENERIC_INIT_TEXT = ER._GENERIC_INIT_TEXT
_GENERIC_CURVED_PHRASES = ER._GENERIC_CURVED_PHRASES
_BOILERPLATE_RE = re.compile(
    r"(?:bước dựng kế thừa trực tiếp|các đỉnh và yếu tố xác định đối tượng đã có đủ|các đối tượng tham gia phép tính đã xác định chính xác|hệ quy chiếu|chứng chỉ đại số|trạng thái hình học hợp lệ của bước liền trước|Mặt phẳng được xác định duy nhất từ các điểm không thẳng hàng và quan hệ hình học đã kiểm tra)",
    re.IGNORECASE | re.UNICODE,
)


def _fix_title_from_frame(case_id: str, label: str, frame: Any) -> str:
    """Ensure harness display title matches actual frame vertex labels (zero S.ABCD/K.EFGH mismatch)."""
    pts = sorted(str(k) for k in (getattr(frame, "points", None) or ()))
    if case_id == "P75_31_proj_sq_foot" and set(pts) >= {"K", "E", "F", "G", "H"}:
        return "Hình chóp K.EFGH đáy vuông — hình chiếu & chân đường cao"
    if "S.ABCD" in label and not {"S", "A", "B", "C", "D"}.issubset(set(pts)):
        # Generic vertex-free fallback if any other title drifted from frame labels
        return label.replace("S.ABCD ", "").replace(" S.ABCD", "")
    return label


def build_22_acceptance_cases() -> list[dict[str, Any]]:
    """Build all 22 UCPFSQ acceptance cases (21 renderable + 1 honest MISSING_GOAL boundary) with geometry-matched titles."""
    cases = ER.build_22_acceptance_cases()
    for sp in cases:
        fr = (sp.get("item") or {}).get("frame")
        if fr is not None:
            sp["label"] = _fix_title_from_frame(str(sp["case_id"]), str(sp["label"]), fr)
    return cases


def build_22_sample_envelopes() -> list[dict[str, Any]]:
    """Build lightweight UI envelopes for all 22 official frontend samples (`geometry-samples` + `advanced-geometry-samples`)."""
    envelopes: list[dict[str, Any]] = []
    for fname in ("geometry-samples.json", "advanced-geometry-samples.json"):
        fp = U.FRONTEND_DIR / "src" / "data" / fname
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
    """Strengthened UCPFSQ Educational & Visual Rubric (10 criteria, max 20, plus visual-contract invariants)."""
    objs = list(scene3d.get("objects") or ())
    by_id = {str(o.get("id")): o for o in objs if o.get("id")}
    steps = list((scene3d.get("formation") or {}).get("steps") or ())
    events = list(scene3d.get("events") or ())
    n_steps = len(steps)

    # 1. Progressive construction (3 init stages for polyhedra/cone/cylinder; unified 1-step sphere with center + radius + sph_main)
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

    # 2. Zero future objects / monotonic visible_ids / upright pyramid topology (apex above base centroid)
    mono_ok, mono_issues = ER._check_monotonic_and_no_future(scene3d)
    upright_ok = True
    solid_main = by_id.get("solid_main")
    if solid_main and isinstance(solid_main.get("faces"), list) and isinstance(solid_main.get("vertex_ids"), list):
        vids = solid_main["vertex_ids"]
        faces = solid_main["faces"]
        pts_z: dict[str, float] = {}
        for oid, o in by_id.items():
            if o.get("type") == "point3" and isinstance(o.get("xyz"), list) and len(o["xyz"]) == 3:
                from fractions import Fraction
                pts_z[oid] = float(Fraction(str(o["xyz"][2])))
        if faces and len(faces[0]) >= 3 and len(vids) <= 6:
            base_z_vals = [pts_z[vids[idx]] for idx in faces[0] if idx < len(vids) and vids[idx] in pts_z]
            non_base_z = [pts_z[vid] for i, vid in enumerate(vids) if i not in set(faces[0]) and vid in pts_z]
            if base_z_vals and non_base_z:
                avg_b = sum(base_z_vals) / len(base_z_vals)
                avg_top = sum(non_base_z) / len(non_base_z)
                if avg_top <= avg_b + 1e-4 and abs(max(base_z_vals) - min(base_z_vals)) < 1e-4:
                    upright_ok = False
    c2 = 2 if (mono_ok and upright_ok and (not solid_at_step0 or is_standalone_sphere)) else (1 if mono_ok else 0)

    # 3. Source-grounded premise visibility
    frame_plane_ids = {pl for pl in (getattr(frame, "planes", None) or ()) if not str(pl).startswith(("day_", "mat_", "pl_base"))}
    missing_frame_planes = [pl for pl in frame_plane_ids if pl not in by_id]
    c3 = 2 if not missing_frame_planes else (1 if len(missing_frame_planes) < len(frame_plane_ids) else 0)

    # 4. Section / derived witness clarity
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

    # 5. Clean Vietnamese wording + zero technical continuity boilerplate
    step_texts = [str(st.get("learner_text") or "") for st in steps]
    all_prose = [
        *[str(st.get(k) or "") for st in steps for k in ("learner_text", "pedagogical_subtitle", "justification_text")],
        *[str(ev.get(k) or "") for ev in events for k in ("explanation", "pedagogical_subtitle", "justification_text")],
    ]
    generic_hits = [t for t in step_texts if t.strip() == _GENERIC_INIT_TEXT or any(gp in t for gp in _GENERIC_CURVED_PHRASES)]
    boiler_hits = [t for t in all_prose if t and _BOILERPLATE_RE.search(t)]
    c5 = 2 if (len(generic_hits) == 0 and len(boiler_hits) == 0 and all(len(t.strip()) >= 12 for t in step_texts)) else (1 if len(boiler_hits) == 0 else 0)

    # 6. Zero raw machine IDs in display
    vis_strings = ER._collect_visible_strings_for_machine_scan(scene3d)
    raw_hits = [{"text": vs, "tokens": _RAW_MACHINE_DISPLAY_RE.findall(vs)} for vs in vis_strings if _RAW_MACHINE_DISPLAY_RE.findall(vs)]
    c6 = 2 if len(raw_hits) == 0 else (1 if len(raw_hits) <= 2 else 0)

    # 7. Clear separation between Construction vs Observation/Conclusion (or folded CLOSE_SECTION with readout_ids)
    obs_steps = [
        st for st in steps
        if st.get("presentation_role") == "OBSERVATION"
        or st.get("semantic_kind") in ("OBSERVATION", "FINAL_RESULT")
        or bool(st.get("readout_ids"))
    ]
    c7 = 2 if len(obs_steps) >= 1 and len(steps) >= 3 else (1 if obs_steps else 0)

    # 8. Visual delta per step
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

    # 9. Zero answer leak
    c9 = 2 if student_zero_leak else 0

    # 10. Step Editor & Multiplan compatibility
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
