"""Executable limits of the learned AxoV10-R tuple interface."""
import json
from pathlib import Path

import pytest

from app.ai import local_slm_extractor as slm
from app.ai.adapter4_route import run_typed_fact_next_v2_route
from app.ai.local_geometry_parser import parse_geometry_problem_locally
from app.simulation.geometry_functions.typed_fact_next import parse_typed_fact_next_v2, quote_spans


@pytest.fixture(autouse=True)
def selected_grammar(monkeypatch):
    monkeypatch.setenv("LOCAL_SLM_B1_CLOSURE", "1")
    monkeypatch.setenv("LOCAL_SLM_P3_EXPANSION", "1")
    monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "off")


def _lower(text, wire):
    context = slm.build_compact_clause_context(text)
    compact_dict = slm.expand_compact_tuple_v10_to_v9_dict(wire)
    return slm.validate_and_lower_compact_clause(
        ctx=context, raw_slm_json=compact_dict, closure_mode=slm.V9_CLOSURE_MODE,
        allow_parser_reconcile=False,
    )


def _canonical_semantics(value):
    # IDs remain stable in these cases. Exact source quotes may have distinct tight spans.
    return {
        name: [{key: val for key, val in row.items() if key != "quote"} for row in value.get(name, ())]
        for name in ("solids", "premises", "relations", "simulation_goals", "math_goals", "described_points", "derived_sections")
    }


@pytest.mark.parametrize(("text", "wire", "answer"), [
    (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. "
        "Gọi M là trung điểm SC. Gọi N là trung điểm SD. Tính diện tích tam giác MNA.",
        {"s": [0, "pyr", "S.ABCD", 0],
         "r": [[0, "reg_poly", "ABCD", "4a"], [0, "perp_lp", "SA", "ABCD"], [0, "len", "SA", "6a"],
               [1, "mid", "SC", "M"], [2, "mid", "SD", "N"]],
         "g": [[3, "area", "MNA"]], "u": []},
        "a²√13",
    ),
    (
        "Cho lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác đều cạnh 4a và AA' = 6a. "
        "Gọi M là trung điểm BB'. Gọi H là hình chiếu vuông góc của M lên mặt phẳng (ABC). "
        "Tính diện tích tam giác AHC.",
        {"s": [0, "pri", "ABC.A'B'C'", 1],
         "r": [[0, "reg_poly", "ABC", "4a"], [0, "len", "AA'", "6a"],
               [1, "mid", "BB'", "M"], [2, "proj", "M", "ABC", "H"]],
         "g": [[3, "area", "AHC"]], "u": []},
        "4a²√3",
    ),
    (
        "Cho hình lập phương EFGH.E'F'G'H' cạnh 4a. Gọi M là trung điểm EE'. "
        "Gọi N là trung điểm FF'. Tính diện tích tam giác GMN.",
        {"s": [0, "cube", "EFGH.E'F'G'H'", 1],
         "r": [[0, "len", "EE'", "4a"], [1, "mid", "EE'", "M"], [2, "mid", "FF'", "N"]],
         "g": [[3, "area", "GMN"]], "u": []},
        "4a²√5",
    ),
])
def test_verified_named_composition_roundtrips_through_tuple(text, wire, answer):
    gold = parse_geometry_problem_locally(text, use_cache=False).payload
    assert gold is not None
    assert slm.dict_v9_to_compact_tuple_v10(slm.expand_compact_tuple_v10_to_v9_dict(wire)) == wire

    payload, receipt = _lower(text, wire)
    assert receipt["reason_code"] is None
    parsed = parse_typed_fact_next_v2(payload).model_dump(mode="json")
    reference = parse_typed_fact_next_v2(gold).model_dump(mode="json")
    assert _canonical_semantics(parsed) == _canonical_semantics(reference)
    for field in ("solids", "premises", "simulation_goals", "math_goals"):
        for row in payload[field]:
            spans = quote_spans(text, row["quote"])
            assert spans and all(text[start:end] == row["quote"] for start, end in spans)

    result = run_typed_fact_next_v2_route(payload)
    assert result.status == "SERVED", result.code
    assert result.answers == {"q1": answer}


def test_invented_label_cannot_encode_an_unnamed_tuple_operand():
    text = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. "
        "Tính diện tích tam giác tạo bởi A, hình chiếu vuông góc của trung điểm của SC lên mặt phẳng (ABCD) và trung điểm của SD."
    )
    gold = parse_geometry_problem_locally(text, use_cache=False).payload
    assert gold is not None
    assert len(gold["described_points"]) == 3
    assert any(operand.startswith("@") for operand in gold["math_goals"][0]["target"]["polygon"])
    assert run_typed_fact_next_v2_route(gold).answers == {"q1": "a²√22"}

    context = slm.build_compact_clause_context(text)
    assert {"M", "H", "N"}.isdisjoint({entity.label for entity in context.entities})
    grammar = slm.build_compact_grammar_for_context(context, closure_mode=slm.V9_CLOSURE_MODE,
                                                    wire_format="compact_tuple_v10")
    assert '\"AHN\"' not in grammar
    disguised = {"s": [0, "pyr", "S.ABCD", 0],
                 "r": [[0, "reg_poly", "ABCD", "4a"], [0, "perp_lp", "SA", "ABCD"], [0, "len", "SA", "6a"],
                       [1, "mid", "SC", "M"], [1, "proj", "M", "ABCD", "H"], [1, "mid", "SD", "N"]],
                 "g": [[1, "area", "AHN"]], "u": []}
    payload, receipt = _lower(text, disguised)
    assert payload is None
    assert receipt["reason_code"] in {"AMBIGUOUS_FACT", "UNGROUNDED_VALUE"}


@pytest.mark.parametrize(("construction_request", "gold_kind", "has_sections"), [
    ("Dựng thiết diện của hình chóp cắt bởi mặt phẳng (ABM).", "construct_plane_section", True),
    ("Dựng giao tuyến của mặt phẳng (SAD) và mặt phẳng (SBC).", "construct_intersection_line", False),
])
def test_native_construction_targets_are_outside_tuple_goal_vocabulary(construction_request, gold_kind, has_sections):
    text = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với mặt phẳng đáy và SA = a. "
        "Gọi M là trung điểm của SC. " + construction_request
    )
    gold = parse_geometry_problem_locally(text, use_cache=False).payload
    assert gold is not None
    assert gold_kind in {goal["kind"] for goal in gold["simulation_goals"]}
    assert bool(gold["derived_sections"]) == has_sections
    assert run_typed_fact_next_v2_route(gold).status == "SERVED"

    context = slm.build_compact_clause_context(text)
    grammar = slm.build_compact_grammar_for_context(context, closure_mode=slm.V9_CLOSURE_MODE,
                                                    wire_format="compact_tuple_v10")
    assert gold_kind not in grammar
    wire = {"s": [0, "pyr", "S.ABCD", 0],
            "r": [[0, "reg_poly", "ABCD", "a"], [0, "perp_lp", "SA", "ABCD"], [0, "len", "SA", "a"],
                  [1, "mid", "SC", "M"]],
            "g": [[2, gold_kind, "ABM"]], "u": []}
    payload, receipt = _lower(text, wire)
    assert payload is None
    assert receipt["reason_code"] is not None
