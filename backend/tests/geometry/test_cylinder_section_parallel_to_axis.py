# -*- coding: utf-8 -*-
"""A cylinder cut by a plane parallel to its axis at a stated distance d (`parallel_to_axis_at_distance`).

The section is the rectangle ABB'A': AB = 2·√(R² − d²) (H the midpoint of the base chord, OH ⊥ (P), OH = d), AA' = h.
Before this kind existed the sentence was refused (no lowering, no Source Gate role, no engine branch). Served only when
the whole sentence parses, the axis written by labels is THIS cylinder's, and d < R with a rational half-chord; a cone, a
tangent plane, a plane missing the solid and a base-parallel wording with an axis distance stay refused. Relabelled /
renumbered wordings, Model 1 stubbed out. Offline.
"""
from __future__ import annotations

import pytest

from app.ai import local_slm_extractor as LSE
from app.ai.adaptive_input_router import route_text_input_local_slm


@pytest.fixture(autouse=True)
def _no_model1(monkeypatch):
    def _stub(*_a, **_k):
        raise RuntimeError("Model 1 is not available in this test")

    monkeypatch.setattr(LSE, "run_local_slm_extraction", _stub)


def _rd(text: str) -> dict:
    try:
        out = route_text_input_local_slm(text, closure_mode=LSE.V9_CLOSURE_MODE, normalizer_version="v4", runtime=None,
                                         allow_download=False)
    except RuntimeError:
        return {"status": "MODEL1_REQUIRED"}
    return (out.response or {}).get("route_d") or {}


def _text(sec: str, solid: str = "hình trụ", r: str = "5a", h: str = "8a") -> str:
    return f"Cho {solid} có bán kính đáy R = {r}, chiều cao h = {h}. {sec} Tính diện tích thiết diện."


@pytest.mark.parametrize("text, answer", [
    (_text("Một mặt phẳng song song với trục hình trụ và cách trục một khoảng bằng 3a cắt hình trụ theo thiết diện."),
     "64a²"),
    (_text("Mặt phẳng (P) song song với trục và cách trục một khoảng bằng 4a cắt hình trụ theo một thiết diện.", h="6a"),
     "36a²"),
    ("Cho hình trụ có hai đáy có tâm O và O', bán kính đáy bằng 5a và chiều cao bằng 8a. Mặt phẳng (P) song song với trục "
     "OO' và cách trục OO' một khoảng bằng 3a cắt hình trụ theo thiết diện. Tính diện tích thiết diện.", "64a²"),
    ("Cho hình trụ (H) có tâm của hai đáy là M và N, bán kính đáy bằng 5a và chiều cao bằng 6a. Mặt phẳng (P) song song "
     "với MN và cách trục một khoảng bằng 4a cắt hình trụ theo một hình chữ nhật. Tính diện tích thiết diện.", "36a²"),
])
def test_cylinder_section_parallel_to_axis_is_served_exactly(text, answer):
    rd = _rd(text)
    assert rd.get("status") == "SERVED", (rd.get("status"), (rd.get("refusal") or {}).get("code"))
    assert rd.get("answers") == {"q1": answer}


_SEC = "Mặt phẳng (P) song song với trục và cách trục một khoảng bằng {d} cắt {k} theo thiết diện."


@pytest.mark.parametrize("name, text, code", [
    ("misses-the-solid", _text(_SEC.format(d="6a", k="hình trụ")), "CURVED_PLANE_DOES_NOT_CUT"),
    ("tangent", _text(_SEC.format(d="5a", k="hình trụ")), "CURVED_PLANE_TANGENT"),
    ("irrational-half-chord", _text(_SEC.format(d="2a", k="hình trụ")), "CURVED_SECTION_OUTSIDE_V1_CLOSURE"),
    ("cone", _text(_SEC.format(d="3a", k="hình nón"), solid="hình nón"), None),
    ("base-parallel-with-axis-distance",
     _text("Mặt phẳng (P) song song với đáy và cách trục một khoảng bằng 3a cắt hình trụ theo thiết diện."), None),
    ("negated", _text("Mặt phẳng (P) không song song với trục và cách trục một khoảng bằng 3a cắt hình trụ theo thiết diện."),
     None),
    ("other-axis", "Cho hình trụ (H) có tâm của hai đáy là M và N, bán kính đáy bằng 5a và chiều cao bằng 6a. Mặt phẳng (P) "
     "song song với MK và cách trục một khoảng bằng 4a cắt hình trụ theo một hình chữ nhật. Tính diện tích thiết diện.", None),
])
def test_cylinder_axis_parallel_controls_are_refused(name, text, code):
    rd = _rd(text)
    assert rd.get("status") != "SERVED", (name, rd.get("answers"))
    if code is not None:
        assert (rd.get("refusal") or {}).get("code") == code, (name, rd.get("refusal"))


@pytest.mark.parametrize(
    "text, expected_answer, expect_axis_labels",
    [
        (
            "Cho hình trụ có bán kính đáy R = 5a, chiều cao h = 8a. "
            "Một mặt phẳng song song với trục hình trụ và cách trục một khoảng bằng 3a cắt hình trụ theo thiết diện. "
            "Tính diện tích thiết diện.",
            "64a²",
            ("O", "O'"),
        ),
        (
            "Cho hình trụ tròn xoay có bán kính đáy R = 5a và chiều cao h = 6a. "
            "Một mặt phẳng (P) song song với trục hình trụ và cách trục một khoảng 3a cắt hình trụ theo một thiết diện. "
            "Tính diện tích thiết diện đó.",
            "48a²",
            ("O", "O'"),
        ),
    ],
)
def test_cylinder_parallel_to_axis_dynamic_construction_witnesses_and_lifecycle(
    text: str, expected_answer: str, expect_axis_labels: tuple[str, str]
) -> None:
    """Cylinder parallel-to-axis section runs through Dynamic Construction with exact O/O' axis labels,
    proven OH ⊥ AB & OH ⊥ (P) witnesses, equal-segment marks HA = HB, 4-vertex rectangle ABB'A',
    semantic section_trace chord AB, and cutting-plane retirement upon section close."""
    from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity

    out = route_text_input_local_slm(
        text, closure_mode=LSE.V9_CLOSURE_MODE, normalizer_version="v4", runtime=None, allow_download=False
    )
    resp = out.response or {}
    rd = resp.get("route_d") or {}
    assert rd.get("status") == "SERVED"
    assert rd.get("answers") == {"q1": expected_answer}

    env = resp.get("envelope") or {}
    plans = env.get("alternative_plans") or []
    assert plans, "Expected Dynamic Construction plan for cylinder parallel-to-axis section"
    sc = plans[0]["scene3d"]
    assert validate_construction_continuity(sc) == []

    by_id = {o["id"]: o for o in sc["objects"]}
    pt_labels = {o.get("notation") or o.get("display_label") or o.get("label") for o in sc["objects"] if o.get("type") == "point3"}
    assert set(expect_axis_labels) <= pt_labels
    assert "S_ax" not in pt_labels

    # OH distance witness has proven perpendicular_witness
    oh_seg = next(
        (o for o in sc["objects"] if o.get("type") == "segment3" and o.get("producer") == "cylinder_parallel_section_witness"),
        None,
    )
    assert oh_seg is not None
    assert (oh_seg.get("perpendicular_witness") or {}).get("status") == "PROVEN"

    # Base chord AB tagged with semantic section_trace contract and equal marks HA = HB present
    assert any("section_trace" in (o.get("display_group") or ()) for o in sc["objects"] if o.get("type") == "segment3")
    assert len(sc.get("equal_segment_marks") or ()) >= 1

    # Closed 4-vertex rectangle section retires the cutting plane cleanly without a spurious base-plane step
    sec_obj = next(o for o in sc["objects"] if o.get("type") == "section")
    assert len(sec_obj.get("vertex_ids") or ()) == 4
    steps = sc["formation"]["steps"]
    assert not any("mặt phẳng đáy (α)" in (s.get("learner_text") or "").lower() for s in steps)
    sec_step = next(s for s in steps if sec_obj["id"] in (s.get("created_ids") or ()))
    cut_planes = [o["id"] for o in sc["objects"] if o.get("type") == "plane3" and o.get("visual_role") == "cutting_plane"]
    assert cut_planes and all(pid in (sec_step.get("retired_ids") or ()) for pid in cut_planes)

