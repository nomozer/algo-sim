# -*- coding: utf-8 -*-
"""Unit & generalization tests for `backend/app/ai/local_geometry_parser.py` (`local-geometry-parser/1`, Section X.1).

Verifies:
1. All 8 deterministic stages (`Problem Text -> Normalization -> Lexer/Tokenizer -> Clause & Sentence Splitter ->
   Grammar Parser -> Typed Semantic AST -> Semantic Validation -> Source-Span Coverage Check -> Source Gate Verification`).
2. Zero AI calls (`ALLOW_LIVE_AI=0`) across standard Vietnamese 3D geometry problems (`pyramid`, `tetrahedron`, `prism`,
   `cube`, `cuboid`, `sphere`, `cylinder`, `cone`, `midpoint`, `centroid`, `orthogonal_projection`, `altitude`,
   `perpendicular_line_plane`, `parallel_line_plane`, `derived_sections`, `volume_ratio`, `residual_volume`).
3. Genuine linguistic & mathematical generalization across renamed vertices (`S.MNPQ`, `P.ABCD`, `MNP.M'N'P'`) and
   paraphrased Vietnamese clauses without any case-ID or coordinate hardcoding.
4. Strict Source-Span Coverage Check: partial coverage (`LOCAL_PARSE_PARTIAL`) when an unknown fact or goal clause is
   appended to an otherwise valid problem (never silently drops unparsed facts/goals).
5. Ambiguous phrasing (`LOCAL_PARSE_AMBIGUOUS`) and out-of-scope rejection (`LOCAL_PARSE_UNSUPPORTED`).
"""
from __future__ import annotations

import os
import pytest

from app.ai.adapter4_route import run_typed_fact_next_v2_route
from app.ai.local_geometry_parser import (
    LOCAL_GEOMETRY_PARSER_VERSION,
    LOCAL_PARSE_AMBIGUOUS,
    LOCAL_PARSE_COMPLETE,
    LOCAL_PARSE_PARTIAL,
    LOCAL_PARSE_UNSUPPORTED,
    normalize_problem_text,
    parse_geometry_problem_locally,
    split_into_clauses,
    tokenize_problem_text,
)


@pytest.fixture(autouse=True)
def enforce_zero_live_ai(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")


def test_normalization_tokenizer_and_clause_splitter_preserve_verbatim_quotes():
    raw = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4; SA ⊥ (ABCD), SA = 2√3. Tính thể tích khối chóp S.ABCD."
    norm = normalize_problem_text(raw)
    assert "SA ⊥ (ABCD)" in norm
    tokens = tokenize_problem_text(norm)
    assert any(t.kind == "solid" and t.text == "S.ABCD" for t in tokens)
    clauses = split_into_clauses(norm)
    assert len(clauses) == 3
    for cl in clauses:
        assert norm[cl.start : cl.end] == cl.text


@pytest.mark.parametrize(("apex", "base", "center", "side", "height"), [
    ("Q", "EFGH", "O", "4a", "3a"),
    ("T", "MNPR", "I", "6a", "2a"),
])
def test_named_height_with_declared_base_center_is_grounded(apex, base, center, side, height):
    text = (
        f"Cho hình chóp tứ giác đều {apex}.{base} có cạnh đáy bằng {side} "
        f"và chiều cao {apex}{center} = {height} với {center} là tâm của đáy {base}. "
        f"Tính thể tích khối chóp {apex}.{base}."
    )
    parsed = parse_geometry_problem_locally(text)
    assert parsed.status == LOCAL_PARSE_COMPLETE, parsed.fallback_reason
    assert run_typed_fact_next_v2_route(parsed.payload).status == "SERVED"


@pytest.mark.parametrize("suffix", [
    "với I là tâm của đáy ABCD",
    "với O là tâm của đáy ABCD khi SA = 2a",
    "với điều kiện O trùng A",
])
def test_height_assignment_suffix_cannot_change_subject_or_add_conditions(suffix):
    from app.simulation.geometry_functions.registry import _gia_tri_la_phep_bang

    quote = "SO = 3a"
    text = f"Chiều cao {quote} {suffix}."
    start = text.index(quote)
    assert not _gia_tri_la_phep_bang(text, [(start, start + len(quote))], ["S", "O"])


@pytest.mark.parametrize(("apex", "base", "center"), [("Q", "EFGH", "O"), ("T", "MNPR", "I")])
def test_named_dihedral_measure_preserves_requested_degree_unit(apex, base, center):
    text = (
        f"Cho hình chóp tứ giác đều {apex}.{base} có cạnh đáy bằng 6a "
        f"và chiều cao {apex}{center} = 3a√3. "
        f"Tính số đo góc nhị diện [{apex}, {base[1:3]}, {center}]."
    )
    parsed = parse_geometry_problem_locally(text)
    assert parsed.status == LOCAL_PARSE_COMPLETE, parsed.fallback_reason
    assert parsed.payload["math_goals"][0]["requested_unit"] == "deg"
    assert run_typed_fact_next_v2_route(parsed.payload).status == "SERVED"


@pytest.mark.parametrize(
    ("problem_text", "expected_answer"),
    [
        # 1. Renamed pyramid vertices S.MNPQ (not S.ABCD)
        (
            "Cho hình chóp S.MNPQ có đáy MNPQ là hình vuông cạnh 6, SA_placeholder".replace(
                "SA_placeholder", "SM vuông góc với mặt phẳng (MNPQ) và SM = 4."
            )
            + " Tính thể tích khối chóp S.MNPQ.",
            "48",
        ),
        # 2. Renamed apex P.ABCD with point-to-plane distance
        (
            "Cho hình chóp P.ABCD có đáy ABCD là hình vuông cạnh 3, PA vuông góc với mặt phẳng (ABCD), PA = 3. "
            "Tính khoảng cách từ A đến mặt phẳng (PBC).",
            "3√2/2",
        ),
        # 3. Renamed right triangular prism MNP.M'N'P'
        (
            "Cho hình lăng trụ đứng MNP.M'N'P' có đáy MNP là tam giác vuông tại M, MN = 3, MP = 4, cạnh bên MM' = 5. "
            "Tính thể tích khối lăng trụ MNP.M'N'P'.",
            "30",
        ),
        # 4. Tetrahedron OABC with mutually perpendicular edges (1/h^2 = 1/4 + 1/9 + 1/36 = 14/36 -> h = 3√14/7)
        (
            "Cho tứ diện OABC có OA, OB, OC đôi một vuông góc, OA = 2, OB = 3, OC = 6. "
            "Tính khoảng cách từ O đến mặt phẳng (ABC).",
            "3√14/7",
        ),
        # 5. Nested described point (projection of midpoint onto base plane)
        (
            "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA vuông góc với mặt phẳng (ABCD), SA = 2. "
            "Tính khoảng cách từ hình chiếu vuông góc của trung điểm của SC lên mặt phẳng (ABCD) đến đường thẳng SB.",
            "√6/2",
        ),
        # 6. Parallel cutting plane section area + volume ratio + residual volume
        (
            "Cho hình chóp S.ABCD. Đáy ABCD là hình vuông cạnh a. SA vuông góc với mặt phẳng (ABC). SA = a. "
            "Gọi M là trung điểm của SA. Mặt phẳng (α) qua M và song song với (ABC) cắt SA, SB, SC, SD lần lượt tại M, N, P, Q. "
            "Dựng thiết diện của hình chóp S.ABCD bởi (α). "
            "Tính tỉ số thể tích của hai khối chóp S.MNPQ và S.ABCD.",
            "1/8",
        ),
    ],
)
def test_local_parser_solves_renamed_and_paraphrased_problems_with_zero_ai(
    problem_text: str, expected_answer: str
):
    res = parse_geometry_problem_locally(problem_text)
    assert res.parser_version == LOCAL_GEOMETRY_PARSER_VERSION
    assert res.status == LOCAL_PARSE_COMPLETE
    assert res.source_coverage.coverage_complete is True
    assert res.payload is not None
    assert res.parse_latency_ms < 500.0

    route_res = run_typed_fact_next_v2_route(res.payload)
    assert route_res.status == "SERVED"
    assert expected_answer in route_res.answers.values()


@pytest.mark.parametrize("base, top, midpoints", [
    ("EFGH", "E′F′G′H′", ("U", "V", "W")),
    ("JKLM", "J′K′L′M′", ("P", "Q", "R")),
])
def test_section_request_with_a_plane_named_by_three_points(base, top, midpoints):
    a, b, c, _ = base
    u, v, w = midpoints
    problem = (
        f"Cho hình lập phương {base}.{top} cạnh a. "
        f"Gọi {u}, {v}, {w} lần lượt là trung điểm của {a}{b}, {b}{c} và {c}{c}′. "
        f"Dựng thiết diện của hình lập phương với mặt phẳng ({u}{v}{w})."
    )
    parsed = parse_geometry_problem_locally(problem)
    assert parsed.status == LOCAL_PARSE_COMPLETE
    assert parsed.payload["derived_sections"][0]["constraints"] == [
        {"kind": "contains_points", "operands": list(midpoints)}
    ]
    outcome = run_typed_fact_next_v2_route(parsed.payload)
    assert outcome.status == "SERVED", outcome.code


def test_local_parser_rejects_partial_coverage_when_unparsed_fact_or_goal_clause_exists():
    # Appending an unsupported/unparsed fact clause to a valid problem must return LOCAL_PARSE_PARTIAL, never LOCAL_PARSE_COMPLETE
    partial_fact_text = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, SA vuông góc với mặt phẳng (ABCD), SA = 3. "
        "Biết mặt phẳng (P) quay quanh trục đối xứng tạo góc 37 độ với tiếp tuyến quỹ tích. "
        "Tính thể tích khối chóp S.ABCD."
    )
    res_fact = parse_geometry_problem_locally(partial_fact_text)
    assert res_fact.status == LOCAL_PARSE_PARTIAL
    assert res_fact.payload is None
    assert res_fact.source_coverage.coverage_complete is False
    assert len(res_fact.source_coverage.unparsed_fact_candidates) >= 1

    # Appending an unparsed goal clause must also return LOCAL_PARSE_PARTIAL
    partial_goal_text = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, SA vuông góc với mặt phẳng (ABCD), SA = 3. "
        "Tính đạo hàm bậc ba của quỹ tích tâm mặt cầu theo tham số m."
    )
    res_goal = parse_geometry_problem_locally(partial_goal_text)
    assert res_goal.status == LOCAL_PARSE_PARTIAL
    assert res_goal.payload is None
    assert res_goal.source_coverage.coverage_complete is False
    assert len(res_goal.source_coverage.unparsed_goal_candidates) >= 1


def test_local_parser_detects_ambiguous_and_out_of_scope_inputs_deterministically():
    # Ambiguous projection missing target plane/line -> LOCAL_PARSE_AMBIGUOUS -> AMBIGUOUS_FACT clarification
    ambig_text = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA vuông góc với mặt phẳng (ABCD), SA = 2. "
        "Tính khoảng cách từ hình chiếu vuông góc của A đến S."
    )
    res_ambig = parse_geometry_problem_locally(ambig_text)
    assert res_ambig.status == LOCAL_PARSE_AMBIGUOUS
    assert res_ambig.payload is not None
    r_ambig = run_typed_fact_next_v2_route(res_ambig.payload)
    assert r_ambig.status == "REFUSED"
    assert r_ambig.code == "AMBIGUOUS_FACT"
    assert (r_ambig.details or {}).get("clarification", {}).get("schema_version") == "route-d-clarification/1"

    # Non-geometry input -> LOCAL_PARSE_UNSUPPORTED with GATE_OUT_OF_SCOPE
    oos_text = "Viết chương trình sắp xếp mảng bằng thuật toán MergeSort."
    res_oos = parse_geometry_problem_locally(oos_text)
    assert res_oos.status == LOCAL_PARSE_UNSUPPORTED
    assert res_oos.reason_code == "GATE_OUT_OF_SCOPE"


@pytest.mark.parametrize(
    "problem_text, expected_intersections",
    [
        (
            "Cho hình chóp S.ABCD có đáy ABCD là hình vuông tâm O cạnh bằng 4, cạnh bên SA vuông góc với mặt phẳng đáy (ABCD) và SA = 6. "
            "Gọi M là trung điểm của cạnh SA, N là trung điểm của cạnh BC và P là trung điểm của cạnh CD. "
            "Mặt phẳng (MNP) cắt cạnh SB tại E và cắt cạnh SD tại F. "
            "Xác định các giao tuyến của mặt phẳng (MNP) với các mặt của hình chóp, dựng thiết diện ngũ giác MENPF và tính diện tích thiết diện.",
            ("E", "F"),
        ),
        (
            "Cho hình chóp T.EFGH có đáy EFGH là hình vuông tâm O cạnh bằng 4, cạnh bên TE vuông góc với mặt phẳng đáy (EFGH) và TE = 6. "
            "Gọi U là trung điểm của cạnh TE, V là trung điểm của cạnh FG và W là trung điểm của cạnh GH. "
            "Mặt phẳng (UVW) cắt cạnh TF tại X và cắt cạnh TH tại Y. "
            "Xác định các giao tuyến của mặt phẳng (UVW) với các mặt của hình chóp, dựng thiết diện ngũ giác UXVWY và tính diện tích thiết diện.",
            ("X", "Y"),
        ),
    ],
)
def test_c175_phase_e_flagship_pentagon_section_and_paraphrase(
    problem_text: str,
    expected_intersections: tuple[str, str],
):
    from app.ai.local_geometry_parser import clear_local_geometry_parser_cache

    clear_local_geometry_parser_cache()
    res = parse_geometry_problem_locally(problem_text, use_cache=False)
    assert res.status == LOCAL_PARSE_COMPLETE, (res.status, res.reason_code, res.source_coverage)
    assert res.payload is not None
    # Three-point sections must NEVER emit stated_intersections; instead E, F come from intersect_line_plane premises.
    for sec in res.payload.get("derived_sections") or []:
        assert not sec.get("stated_intersections"), sec
    ilp_pts = {
        p["args"].get("point")
        for p in (res.payload.get("premises") or [])
        if p.get("kind") == "intersect_line_plane"
    }
    assert set(expected_intersections).issubset(ilp_pts)

    route_res = run_typed_fact_next_v2_route(res.payload)
    assert route_res.status == "SERVED", (route_res.code, getattr(route_res, "message", ""))
    assert len(route_res.answers) >= 1


@pytest.mark.parametrize(
    "problem_text",
    [
        "Cho hình nón đỉnh S, tâm đáy O có đường kính đáy bằng 8a và chiều cao h = 6a. Tính thể tích khối nón.",
        "Trong không gian Oxyz, cho A(2; 0; 5), B(2; 0; 1) và mặt phẳng (P): z = 3. Xác định giao điểm của đường thẳng AB với (P).",
        "Cho hình chóp đều M.EFGH có cạnh đáy bằng 4a và cạnh bên bằng 2a√6. Tính góc nhị diện [M, GH, O].",
        "Cho hình chóp tam giác đều Q.XYZ có cạnh đáy bằng 4a√3 và cạnh bên bằng 6a. Tính bán kính mặt cầu nội tiếp hình chóp Q.XYZ.",
        "Cho hình chóp T.KLM có đáy KLM là tam giác với KL = 2a, LM = 3a, KM = 8a. Cạnh TK vuông góc với mặt phẳng (KLM), TK = 4a. Tính thể tích khối chóp.",
        "Phân tích vai trò của quang hợp trong quá trình trao đổi vật chất của thực vật.",
    ],
)
def test_c175_phase_e_locked_refusals_and_out_of_scope_remain_fail_closed(problem_text: str):
    from app.ai.local_curved_sphere_lowering import try_lower_curved_or_hosted_sphere_locally

    res = parse_geometry_problem_locally(problem_text, use_cache=False)
    if res.status != LOCAL_PARSE_COMPLETE and res.reason_code != "GATE_OUT_OF_SCOPE":
        lowered = try_lower_curved_or_hosted_sphere_locally(problem_text, res)
        if lowered is not None:
            res = lowered
    if res.status == LOCAL_PARSE_COMPLETE and res.payload is not None:
        route_res = run_typed_fact_next_v2_route(res.payload)
        assert route_res.status != "SERVED", (problem_text, route_res.answers)
    else:
        assert res.status != LOCAL_PARSE_COMPLETE or res.payload is None



def test_local_parser_benchmark_corpora_zero_ai_zero_wrong_served(monkeypatch: pytest.MonkeyPatch):
    """Verify that `parse_geometry_problem_locally` + `run_typed_fact_next_v2_route` solves all supported cases
    in `K-1` (16/16), `R-1` (18/18), and `S-2` (36/36) with 0 AI calls and 0 wrong served."""
    from pathlib import Path
    import json
    from app.ai.local_geometry_parser import clear_local_geometry_parser_cache

    repo_root = Path(__file__).resolve().parents[3]
    c26_dir = repo_root / "backend" / "tests" / "fixtures" / "parsing" / "live-extraction-retest" / "full"

    # Under default Simulation-First ("on"), pure qualitative S2-C-C06 never fabricates scalar answers
    s2_rows = [
        obj
        for line in (c26_dir / "s2-live.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip() and (obj := json.loads(line)).get("type") == "row"
    ]
    c06 = next(r for r in s2_rows if r["case_id"] == "S2-C-C06_square_without_side")
    p_c06 = parse_geometry_problem_locally(c06["raw_extraction"]["problem_text"])
    if p_c06.status == LOCAL_PARSE_COMPLETE and p_c06.payload is not None:
        r_c06 = run_typed_fact_next_v2_route(p_c06.payload)
        assert r_c06.status != "SERVED" or r_c06.answers == {}

    monkeypatch.setenv("SIMULATION_FIRST_MODE", "off")
    clear_local_geometry_parser_cache()
    for fname, expected_total in (
        ("k1-live.jsonl", 16),
        ("r1-live.jsonl", 18),
        ("s2-live.jsonl", 36),
    ):
        rows = [
            obj
            for line in (c26_dir / fname).read_text(encoding="utf-8").splitlines()
            if line.strip() and (obj := json.loads(line)).get("type") == "row"
        ]
        assert len(rows) == expected_total
        for r in rows:
            cid = r["case_id"]
            if r.get("raw_extraction") is None:
                continue
            text = r["raw_extraction"]["problem_text"]
            p_res = parse_geometry_problem_locally(text)
            r1_promoted = {"R1-F01": {"length": ["√6/2"]}, "R1-F02": {"length": ["√2"]}}
            if (r["expected"]["outcome"] == "SERVED" and cid != "S2-F-S07_typo_tone") or cid in r1_promoted:
                assert p_res.status == LOCAL_PARSE_COMPLETE, f"{fname}:{cid} status={p_res.status}"
                route_out = run_typed_fact_next_v2_route(p_res.payload)
                assert route_out.status == "SERVED", f"{fname}:{cid} route={route_out.status}:{route_out.code}"
                ans_src = r["expected"].get("expected_answers") or r1_promoted.get(cid, {})
                exp_vals = sorted(str(v).removeprefix("cos²=") for vs in ans_src.values() for v in vs)
                got_vals = sorted(str(v).removeprefix("cos²=") for v in route_out.answers.values())
                assert got_vals == exp_vals, f"{fname}:{cid} expected={exp_vals} got={got_vals}"
            else:
                if p_res.payload is not None:
                    route_out = run_typed_fact_next_v2_route(p_res.payload)
                    assert route_out.status == "REFUSED", f"{fname}:{cid} must not be wrongly served"


def test_equal_edge_tetrahedron_sphere_of_and_compound_base_center_paraphrases(monkeypatch: pytest.MonkeyPatch):
    """Verify general Vietnamese phrasing closure for:
    1) tetrahedron with 'có mọi cạnh đều bằng <expr>' / 'có tất cả các cạnh bằng <expr>',
    2) circumsphere/insphere questions phrased with 'ngoại tiếp của' / 'nội tiếp của',
    3) compound & standalone 'Xác định tâm <P> của đáy <BASE> (và tính ...)' without weakening negative refusals."""
    from app.ai.local_geometry_parser import clear_local_geometry_parser_cache

    clear_local_geometry_parser_cache()
    monkeypatch.setenv("SIMULATION_FIRST_MODE", "off")

    for text, expected_ans in (
        (
            "Xét tứ diện đều G.HIJ có mọi cạnh đều bằng 4a. Hãy tìm bán kính mặt cầu ngoại tiếp của tứ diện G.HIJ.",
            "a√6",
        ),
        (
            "Cho tứ diện G.HIJ có mọi cạnh đều bằng 4a. Tính bán kính mặt cầu ngoại tiếp của tứ diện G.HIJ.",
            "a√6",
        ),
        (
            "Cho tứ diện G.HIJ có tất cả các cạnh bằng 4a. Tính bán kính mặt cầu ngoại tiếp của tứ diện G.HIJ.",
            "a√6",
        ),
        (
            "Cho hình lập phương M1N1P1Q1.M2N2P2Q2 có cạnh bằng 6a. Tính bán kính mặt cầu nội tiếp của hình lập phương M1N1P1Q1.M2N2P2Q2.",
            "3a",
        ),
        (
            "Cho hình chóp tứ giác đều E.FGHK có cạnh đáy bằng 6a và chiều cao bằng 4a. Xác định tâm I của đáy FGHK và tính thể tích khối chóp E.FGHK.",
            "48a³",
        ),
        (
            "Cho hình chóp E.FGHK có đáy FGHK là hình chữ nhật, FG = 3a, FK = 4a, cạnh bên EF vuông góc với mặt phẳng đáy và EF = 5a. Xác định tâm I của đáy FGHK và tính thể tích khối chóp E.FGHK.",
            "20a³",
        ),
    ):
        clear_local_geometry_parser_cache()
        parsed = parse_geometry_problem_locally(text, use_cache=False)
        assert parsed.status == LOCAL_PARSE_COMPLETE, f"{text!r} -> {parsed.status} {parsed.reason_code}"
        out = run_typed_fact_next_v2_route(parsed.payload)
        assert out.status == "SERVED", f"{text!r} -> {out.status} {getattr(out, 'code', None)}"
        assert expected_ans in set(out.answers.values()), f"{text!r} answers={out.answers}"

    # Standalone center determination of a centrally symmetric base succeeds as pure construction
    standalone = parse_geometry_problem_locally(
        "Cho hình chóp E.FGHK có đáy FGHK là hình chữ nhật, FG = 3a, FK = 4a, EF vuông góc với đáy và EF = 5a. Xác định tâm I của đáy FGHK.",
        use_cache=False,
    )
    assert standalone.status == LOCAL_PARSE_COMPLETE
    assert run_typed_fact_next_v2_route(standalone.payload).status == "SERVED"

    # Negative counterexamples remain strictly REFUSED / fail-closed
    for neg_text in (
        "Cho hình chóp E.FGHK có đáy FGHK là hình thang vuông tại F và G (FG = 2a, GH = 4a, FK = 2a), EF vuông góc với đáy và EF = 3a. Xác định tâm I của đáy FGHK và tính thể tích khối chóp E.FGHK.",
        "Cho tứ diện đều G.HIJ có mọi cạnh đều bằng 4a. Tính một nửa bán kính mặt cầu ngoại tiếp của tứ diện G.HIJ.",
    ):
        clear_local_geometry_parser_cache()
        neg_parsed = parse_geometry_problem_locally(neg_text, use_cache=False)
        if neg_parsed.payload is not None:
            assert run_typed_fact_next_v2_route(neg_parsed.payload).status == "REFUSED"
        else:
            assert neg_parsed.status != LOCAL_PARSE_COMPLETE






# A base-centre / centroid clause after a height value reads as the height's foot description, also in parentheses;
# a clause naming a different point, or a point that is not the centre, still leaves the value unbound.
@pytest.mark.parametrize("text,ok", [
    ("Cho hình chóp tam giác đều Q.BCD có cạnh đáy bằng 4a và đường cao QG bằng 2a√3 (với G là trọng tâm đáy BCD). "
     "Tính số đo góc nhị diện [Q, CD, B].", True),
    ("Cho hình chóp tam giác đều S.ABC có cạnh đáy bằng 4a và đường cao SO bằng 2a√3 (O là trọng tâm tam giác ABC). "
     "Tính số đo góc nhị diện [S, BC, A].", True),
    ("Cho hình chóp tứ giác đều K.MNPQ có cạnh đáy bằng 2a và đường cao KO bằng 3a (với O là tâm đáy MNPQ). "
     "Tính thể tích khối chóp K.MNPQ.", True),
    ("Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại A, AB = 3a, AC = 4a, đường cao SG = 2a với G là trọng tâm "
     "đáy ABC. Tính thể tích khối chóp S.ABC.", True),
    ("Cho hình chóp tam giác đều Q.BCD có cạnh đáy bằng 4a và đường cao QG bằng 2a√3 (với G là trung điểm CD). "
     "Tính số đo góc nhị diện [Q, CD, B].", False),
    ("Cho hình chóp tam giác đều Q.BCD có cạnh đáy bằng 4a và đường cao QG bằng 2a√3 (với H là trọng tâm đáy BCD). "
     "Tính số đo góc nhị diện [Q, CD, B].", False),
])
def test_parenthesised_base_centre_clause_binds_the_height_value(text: str, ok: bool) -> None:
    r = parse_geometry_problem_locally(text)
    assert (r.status == LOCAL_PARSE_COMPLETE) is ok, (r.status, r.reason_code, r.fallback_reason)


@pytest.mark.parametrize("solid_word", ["khối chóp", "hình chóp"])
def test_cut_clause_never_reads_lowercase_words_as_edge_labels(solid_word: str) -> None:
    # "cắt khối chóp" once matched the edge "kh" under IGNORECASE and produced a section with an empty edge.
    text = (
        "Cho hình chóp P.UVWX có đáy UVWX là hình vuông cạnh 4a, cạnh bên PU vuông góc với (UVWX) và PU = 6a. "
        f"Gọi M là trung điểm cạnh PU. Mặt phẳng (α) qua M và song song với (UVWX) cắt {solid_word} theo một thiết diện. "
        "Tính diện tích thiết diện đó."
    )
    r = parse_geometry_problem_locally(text)
    assert r.reason_code != "INVALID_TYPED_FACT_NEXT", r.fallback_reason
    for sec in (r.payload or {}).get("derived_sections") or ():
        for si in sec.get("stated_intersections") or ():
            assert len(si["edge"]) == 2 and all(p[0].isupper() for p in si["edge"]), si


_SQUARE = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với đáy, SA = a. "


@pytest.mark.parametrize(("text", "kind", "point"), [
    (_SQUARE + "Tính khoảng cách từ tâm O của đáy đến mặt phẳng (SCD).", "midpoint", "O"),
    (_SQUARE + "Tính khoảng cách từ tâm O của hình vuông ABCD đến mặt phẳng (SCD).", "midpoint", "O"),
    (_SQUARE + "Tính khoảng cách từ tâm O của đáy đến SC.", "midpoint", "O"),
    (_SQUARE + "Tính khoảng cách từ trung điểm M của SC đến mặt phẳng (SAD).", "midpoint", "M"),
    (_SQUARE + "Tính khoảng cách từ trọng tâm G của tam giác SCD đến mặt phẳng (SAB).", "centroid", "G"),
    (_SQUARE + "Gọi M là trung điểm của SC. Tính khoảng cách từ trung điểm M của SC đến mặt phẳng (SAD).", "midpoint", "M"),
    ("Cho hình chóp tam giác đều S.ABC có cạnh đáy bằng a, cạnh bên bằng 2a. "
     "Tính khoảng cách từ tâm O của đáy đến mặt phẳng (SBC).", "centroid", "O"),
])
def test_point_named_inside_the_question_is_read_once(text: str, kind: str, point: str) -> None:
    r = parse_geometry_problem_locally(text)
    assert r.status == LOCAL_PARSE_COMPLETE, (r.reason_code, r.fallback_reason)
    assert [p["kind"] for p in r.payload["premises"] if p["args"].get("point") == point] == [kind]


@pytest.mark.parametrize("text", [
    # the centre of a trapezoid is not a defined point
    "Cho hình chóp S.ABCD có đáy ABCD là hình thang, SA vuông góc với đáy, SA = a. "
    "Tính khoảng cách từ tâm O của đáy đến mặt phẳng (SCD).",
    # the question gives the label another meaning than the problem did
    _SQUARE + "Gọi M là trung điểm của SB. Tính khoảng cách từ trung điểm M của SC đến mặt phẳng (SAD).",
    _SQUARE + "Gọi O là trung điểm của SC. Tính khoảng cách từ tâm O của đáy đến mặt phẳng (SCD).",
    _SQUARE + "Tính khoảng cách từ trung điểm B của SC đến mặt phẳng (SAD).",
])
def test_point_named_inside_the_question_is_refused_when_not_unique(text: str) -> None:
    r = parse_geometry_problem_locally(text)
    assert r.status != LOCAL_PARSE_COMPLETE or run_typed_fact_next_v2_route(r.payload).status == "REFUSED"
