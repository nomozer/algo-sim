import pytest

from app.ai.adaptive_input_router import route_text_input
from app.ai.local_geometry_parser import _AstBuilder, parse_geometry_problem_locally


@pytest.fixture(autouse=True)
def offline_model1(monkeypatch):
    monkeypatch.setenv("LOCAL_SLM_P3_EXPANSION", "1")
    monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "off")


@pytest.mark.parametrize("stem, question, answer, segment", [
    (
        "Cho hình chóp S.ABCD. Đáy ABCD là hình vuông cạnh 1. SA vuông góc với (ABCD). "
        "SA = 3. Gọi M là điểm thuộc cạnh SA sao cho SM = 2MA. ",
        "Tính diện tích tam giác tạo bởi trung điểm của MC và hai điểm A, B.",
        "√2/4", ["M", "C"],
    ),
    (
        "Cho hình chóp T.KLMN có đáy KLMN là hình vuông cạnh 4a, TK vuông góc với (KLMN) và TK = 6a. ",
        "Tính diện tích của tam giác có ba đỉnh là hai điểm K và L và trung điểm của TM.",
        "2a²√13", ["T", "M"],
    ),
])
def test_described_triangle_vertex_preserves_construction(stem, question, answer, segment):
    problem = stem + question
    outcome = route_text_input(problem)
    assert outcome.status == "SERVED"
    assert outcome.response["route_d"]["answers"] == {"q1": answer}
    payload = outcome.local_parse_result.payload
    [point] = payload["described_points"]
    assert point["segment"] == segment
    assert point["quote"] in question
    assert f"@{point['described_id']}" in payload["math_goals"][0]["target"]["polygon"]
    assert outcome.receipt["source_gate"]["status"] == "VERIFIED"


@pytest.mark.parametrize("text, vertex_count", [
    (
        "Cho hình nón (Q) có bán kính đáy bằng 8a và chiều cao bằng 9a. "
        "Mặt phẳng (P) qua trục của hình nón cắt hình nón theo một tam giác.",
        3,
    ),
    (
        "Cho hình trụ (X) có bán kính đáy bằng 3a và chiều cao bằng 7a. "
        "Mặt phẳng (R) đi qua trục của hình trụ cắt hình trụ theo một hình chữ nhật.",
        4,
    ),
])
def test_declared_axial_section_builds_without_calculation(text, vertex_count):
    outcome = route_text_input(text)
    assert outcome.status == "SERVED"
    assert outcome.response["route_d"]["answers"] == {}
    payload = outcome.local_parse_result.payload
    assert payload["math_goals"] == []
    [section] = payload["derived_sections"]
    assert section["plane_kind"] == "axial_section"
    assert any(goal.get("target_section_id") == section["section_id"] for goal in payload["simulation_goals"])
    objects = outcome.response["envelope"]["scene3d"]["objects"]
    [polygon] = [obj for obj in objects if obj["type"] == "polygon3"]
    assert len(polygon["depends"]) == vertex_count


@pytest.mark.parametrize("goal", [
    "Dựng thiết diện của hình lập phương cắt bởi mặt phẳng (U).",
    "Tìm thiết diện của hình lập phương với (α).",
])
def test_section_with_undefined_plane_clarifies_missing_operand(goal):
    outcome = route_text_input("Cho hình lập phương KLMN.K'L'M'N' cạnh bằng 7a. " + goal)
    envelope = outcome.response["envelope"]
    assert outcome.status == "REFUSED"
    assert envelope["failure_category"] == "insufficient_specification"
    payload = outcome.local_parse_result.payload
    assert payload["unresolved"][0]["missing_roles"] == ["target_line_or_plane"]
    assert payload["derived_sections"] == []


def test_section_with_forward_plane_definition_is_constructed():
    outcome = route_text_input(
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. "
        "Dựng thiết diện của hình chóp cắt bởi (P). "
        "Mặt phẳng (P) đi qua A, B và trung điểm của SC."
    )
    assert outcome.status == "SERVED"
    assert outcome.response["route_d"]["answers"] == {}
    [certificate] = outcome.response["route_d"]["sections"]
    assert certificate["closure_certificate"]["verified"]


@pytest.mark.parametrize("text", [
    "Cho một mặt cầu có bán kính bằng 11a. Tính diện tích của mặt cầu này.",
    "Một hình nón cụt có bán kính hai đáy lần lượt bằng 7a và 2a, chiều cao bằng 9a. Tính thể tích của hình nón cụt.",
])
def test_closed_curved_contract_has_capability_classification(text):
    outcome = route_text_input(text)
    assert outcome.status == "REFUSED"
    assert outcome.response["envelope"]["failure_category"] == "capability_gap"
    assert outcome.response["route_d"]["refusal"]["waiting_contract_id"]


@pytest.mark.parametrize("suffix", [
    "Mặt phẳng (P) qua trục của hình nón cắt hình nón theo một hình chữ nhật.",
    "Nếu mặt phẳng (P) qua trục của hình nón cắt hình nón theo một tam giác thì dựng thiết diện.",
    "Mặt phẳng (P) qua trục của hình nón cắt hình nón theo một tam giác. Tính diện tích thiết diện khác.",
])
def test_curved_section_rejects_unread_or_contradictory_targets(suffix):
    text = "Cho hình nón (Q) có bán kính đáy bằng 8a và chiều cao bằng 9a. " + suffix
    assert route_text_input(text).status == "REFUSED"


@pytest.mark.parametrize("operands, segments, polygon, answer", [
    ("trung điểm của SC, trung điểm của SD và A", [["S", "C"], ["S", "D"]], ["@m1", "@m2", "A"], "a²√13"),
    ("trung điểm của SC, A và trung điểm của SD", [["S", "C"], ["S", "D"]], ["@m1", "A", "@m2"], "a²√13"),
    ("A, hình chiếu vuông góc của trung điểm của SC lên mặt phẳng (ABCD) và trung điểm của SD",
     [["S", "C"], ["S", "D"]], ["A", "@h1", "@m2"], "a²√22"),
])
def test_compositional_triangle_target_keeps_all_operand_roles(operands, segments, polygon, answer):
    problem = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, "
        "SA vuông góc với (ABCD) và SA = 6a. "
        f"Tính diện tích tam giác tạo bởi {operands}."
    )
    outcome = route_text_input(problem)
    assert outcome.status == "SERVED"
    assert outcome.receipt["source_gate"]["status"] == "VERIFIED"
    assert outcome.response["route_d"]["answers"] == {"q1": answer}
    payload = outcome.local_parse_result.payload
    assert payload["math_goals"][0]["target"]["polygon"] == polygon
    assert [point["segment"] for point in payload["described_points"] if point["kind"] == "midpoint"] == segments
    for point in payload["described_points"]:
        assert point["quote"] in operands
    if "@h1" in polygon:
        [projection] = [point for point in payload["described_points"] if point["kind"] == "orthogonal_projection"]
        assert projection["point"] == "@m1"
        assert projection["quote"] == "hình chiếu vuông góc của trung điểm của SC lên mặt phẳng (ABCD)"


def test_named_triangle_operand_list_still_builds_a_goal():
    result = parse_geometry_problem_locally(
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. "
        "Tính diện tích tam giác tạo bởi A, B và C.",
        use_cache=False,
    )
    assert result.ast["math_goals_count"] == 1
    assert _AstBuilder("A, B và C").parse_described_triangle("A, B và C", 0) == ["A", "B", "C"]


def test_excess_triangle_joins_are_rejected_before_resolving_points(monkeypatch):
    def unexpected_resolution(*args):
        pytest.fail("A list beyond the grammar's maximum nesting entered operand resolution")

    monkeypatch.setattr(_AstBuilder, "parse_point_or_described", unexpected_resolution)
    operands = ", ".join(["A"] * 60)
    assert _AstBuilder(operands).parse_described_triangle(operands, 0) == []


def test_compositional_triangle_rejects_four_vertices():
    outcome = route_text_input(
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, "
        "SA vuông góc với (ABCD) và SA = 6a. "
        "Tính diện tích tam giác tạo bởi A, B, trung điểm của SC và trung điểm của SD."
    )
    assert outcome.status == "REFUSED"


def test_unverified_middle_descriptor_stays_fail_closed():
    outcome = route_text_input(
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, "
        "SA vuông góc với (ABCD) và SA = 6a. "
        "Tính diện tích tam giác tạo bởi A, trung điểm của SC và B."
    )
    assert outcome.status == "REFUSED"


def test_section_accepts_unambiguous_unadorned_host_noun():
    outcome = route_text_input(
        "Cho lăng trụ đứng KLM.K'L'M' có đáy KLM là tam giác đều cạnh 8a và KK' = 10a. "
        "Dựng thiết diện của lăng trụ cắt bởi mặt phẳng (KLM')."
    )
    assert outcome.status == "SERVED"
    assert outcome.response["route_d"]["answers"] == {}
    [section] = outcome.response["route_d"]["sections"]
    assert set(section["plane_points"]) == {"K", "L", "M'"}
    assert section["closure_certificate"]["verified"]


def test_section_bare_host_still_requires_definition_of_cutting_plane():
    outcome = route_text_input(
        "Cho tứ diện đều PQRS cạnh 13a. Dựng thiết diện của tứ diện với mặt phẳng (Ω)."
    )
    assert outcome.status == "REFUSED"
    assert outcome.response["envelope"]["failure_category"] == "insufficient_specification"
    assert outcome.local_parse_result.payload["unresolved"][0]["missing_roles"] == ["target_line_or_plane"]
