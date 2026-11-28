"""Run local-first-cutover-acceptance: elliptical classroom forms reach the deterministic route through the verified
normalizer v3, with the same exact answers as their full form, and every guard still holds (0 model calls)."""
from __future__ import annotations

import pytest

from app.ai.adaptive_input_router import route_text_input
from app.ai.slm_verified_normalizer import normalize_for_slm_grounding
from app.simulation.semantic_program.domain_profile import DOMAIN_HINH_HOC, detect_domain


def _det(text: str):
    v3 = normalize_for_slm_grounding(text, normalizer_version="v3")
    out = route_text_input(v3.canonical_text, allow_live_ai=False)
    return v3, out.response["route_d"]


@pytest.mark.parametrize(
    ("text", "answers"),
    [
        # short base shapes
        ("Cho hình chóp S.ABCD có đáy vuông cạnh 2, SA vuông góc với đáy, SA = 3. Tính thể tích khối chóp S.ABCD.", {"q1": "4"}),
        ("Cho hình lăng trụ đứng ABC.A'B'C' có đáy đều cạnh 2, AA' = 3. Tính khoảng cách từ A' đến mặt phẳng (ABC).", {"q1": "3"}),
        ("Cho hình chóp S.ABCD đáy hình vuông ABCD cạnh 2a, SA vuông góc với đáy, SA = a. Tính thể tích theo a", {"q1": "4a³/3"}),
        # edge forms
        ("Cho tứ diện đều ABCD cạnh 3. Tính khoảng cách từ đỉnh A đến mặt phẳng (BCD).", {"q1": "√6"}),
        ("Cho tứ diện đều ABCD cạnh 2. Tính thể tích và khoảng cách từ D đến mặt phẳng (ABC).", {"q1": "2√2/3", "q2": "2√6/3"}),
        ("Cho hình chóp tứ giác đều S.ABCD có cạnh đáy 4 và cạnh bên 2√6. Tính thể tích khối chóp S.ABCD.", {"q1": "64/3"}),
        ("Cho hình lập phương ABCD.A'B'C'D' (cạnh bằng 3). Tính thể tích khối lập phương!!", {"q1": "27"}),
        # request phrasing
        ("Bạn ơi tính giùm thể tích hình hộp chữ nhật ABCD.A'B'C'D' biết AB = 3, AD = 2 và AA' = 5 nha", {"q1": "30"}),
        ("mình cần tính SB biết chóp S.ABCD có đáy là hình chữ nhật ABCD với AB = 5, AD = 2, SA vuông góc mặt phẳng (ABCD), SA = 12.", {"q1": "13"}),
        ("Có cái hình lập phương ABCD.A'B'C'D' cạnh 2, mình muốn biết góc giữa hai đường thẳng AB' và BC'.", {"q1": "cos²=1/4"}),
        ("Cho hình chóp S.ABCD: đáy ABCD là hình vuông cạnh 2; SA ⊥ đáy; SA = 2√3. Hỏi: góc giữa SC và (ABCD) bằng bao nhiêu độ?", {"q1": "cos²=2/5"}),
        ("Ai giải giúp mình với: lập phương ABCD.A'B'C'D' cạnh 6 thì đường chéo AC' dài bao nhiêu?", {"q1": "6√3"}),
        # goal lists
        ("Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại A với AB = 6, AC = 8, SA ⊥ (ABC), SA = 8. Tính độ dài các cạnh SB và SC.", {"q1": "10", "q2": "8√2"}),
        ("Cho hình chóp S.ABC có SA ⊥ (ABC), SA = 4, đáy ABC là tam giác vuông tại B, AB = 3, BC = 4. Tính độ dài SB, SC và thể tích khối chóp S.ABC.", {"q1": "8", "q2": "5", "q3": "√41"}),
        # spacing
        ("Cho tu dien OABC co OA, OB, OC doi mot vuong goc, OA=1,OB=2,OC=3.Tinh the tich khoi tu dien OABC", {"q1": "1"}),
        ("Cho hình chóp S.ABC ,đáy ABC là tam giác vuông tại B ,AB=3 ,BC=3 ,SA vuông góc với (ABC) ,SA=3 .Tính thể tích khối chóp S.ABC .", {"q1": "9/2"}),
    ],
)
def test_short_form_serves_the_full_form_answer(text, answers):
    _, rd = _det(text)
    assert rd["status"] == "SERVED", rd.get("refusal")
    assert sorted(rd["answers"].values()) == sorted(answers.values())


@pytest.mark.parametrize(
    "text",
    [
        "Cho hình chóp S.ABCD có đáy vuông cạnh 2 và SA = 3. Nếu SA vuông góc với đáy thì thể tích bằng bao nhiêu?",
        "Cho hình chóp S.ABCD có đáy vuông cạnh 2, SA không vuông góc với đáy, SA = 3. Tính thể tích khối chóp S.ABCD.",
        "Cho tứ diện đều ABCD cạnh 3. Chứng minh rằng AB vuông góc với CD.",
    ],
)
def test_guarded_sentences_are_never_rewritten_into_a_served_problem(text):
    _, rd = _det(text)
    assert rd["status"] != "SERVED"


def test_short_form_inside_a_negated_sentence_is_left_as_written():
    v3 = normalize_for_slm_grounding(
        "Cho hình chóp S.ABCD có đáy vuông cạnh 2, SA không vuông góc với đáy, SA = 3. Tính thể tích khối chóp S.ABCD.",
        normalizer_version="v3")
    assert "đáy vuông cạnh 2" in v3.canonical_text
    assert any(s.rule_id == "VN18_DAY_BARE_SQUARE" and s.validation_result == "REJECTED_CONSERVATIVE" for s in v3.steps)


def test_bare_square_base_needs_a_unique_solid():
    text = "Cho hình chóp S.ABCD có đáy vuông cạnh 2 và hình chóp T.MNPQ có đáy vuông cạnh 3, SA = 3. Tính thể tích."
    v3 = normalize_for_slm_grounding(text, normalizer_version="v3")
    assert "hình vuông" not in v3.canonical_text
    assert route_text_input(v3.canonical_text, allow_live_ai=False).response["route_d"]["status"] != "SERVED"


def test_spacing_rules_keep_decimal_commas_and_dotted_solids():
    v3 = normalize_for_slm_grounding("Cho hình chóp S.ABCD có đáy là hình vuông cạnh 1,5, SA vuông góc với đáy, SA = 2.Tính thể tích khối chóp S.ABCD.",
                                     normalizer_version="v3")
    assert "1,5" in v3.canonical_text and "S.ABCD" in v3.canonical_text and "2. Tính" in v3.canonical_text


def test_scope_gate_reads_through_whitespace_and_a_bare_cube():
    assert detect_domain("Cho  hình  hộp  chữ  nhật ABCD.A'B'C'D'  có  AB = 1. Tính độ dài AC'") == DOMAIN_HINH_HOC
    assert detect_domain("lập phương ABCD.A'B'C'D' cạnh 6 thì đường chéo AC' dài bao nhiêu?") == DOMAIN_HINH_HOC
    assert detect_domain("lập phương của 3 bằng bao nhiêu?") != DOMAIN_HINH_HOC
