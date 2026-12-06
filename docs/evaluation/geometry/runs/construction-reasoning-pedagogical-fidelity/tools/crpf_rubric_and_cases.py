# -*- coding: utf-8 -*-
"""CRPF Acceptance Cases (22 UCPFSQ + 12 Generalization + 22 Official Samples) & CRPF Rubric."""
from __future__ import annotations

import importlib.util
import re
from typing import Any

import crpf_common as C  # noqa: E402
import ucp_rubric_and_cases as UR  # noqa: E402
from app.simulation.construction import presentation_adapter as PA  # noqa: E402

BANNED_CRPF_PHRASES = (
    "Chứng nhận điểm",
    "đại lượng mục tiêu",
    "điều kiện trực giao",
    "mặt phẳng quy chiếu",
)
_BANNED_CRPF_RE = re.compile("|".join(re.escape(p) for p in BANNED_CRPF_PHRASES))


def build_22_acceptance_cases() -> list[dict[str, Any]]:
    return UR.build_22_acceptance_cases()


def build_22_sample_envelopes() -> list[dict[str, Any]]:
    return UR.build_22_sample_envelopes()


def build_12_generalization_cases() -> list[dict[str, Any]]:
    """Load `build_12_generalization_cases` from `backend/tests/test_crpf_point_provenance_and_pedagogy.py` (single source)."""
    mod_path = C.BACKEND_DIR / "tests" / "test_crpf_point_provenance_and_pedagogy.py"
    spec = importlib.util.spec_from_file_location("_crpf_gen_cases_mod", mod_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.build_12_generalization_cases()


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
    """Run UCPFSQ 10-criterion rubric plus CRPF provenance & pedagogical fidelity checks."""
    base = UR.score_scene_ucp_quality(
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
    free_pts = [o["id"] for o in pts if (o.get("point_provenance") or {}).get("is_free_representative")]
    det_pts = [o["id"] for o in pts if o.get("point_provenance") and not (o.get("point_provenance") or {}).get("is_free_representative")]
    base["crpf_checks"] = {
        "provenance_valid": bool(prov_rep["valid"]),
        "provenance_issue_count": int(prov_rep["issue_count"]),
        "provenance_issues": list(prov_rep["issues"]),
        "point_count": len(pts),
        "free_representative_points": free_pts,
        "uniquely_determined_points": det_pts,
        "banned_phrase_hits": banned_hits,
    }
    return base
