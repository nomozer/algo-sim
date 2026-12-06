"""Opt-in Model 1 representation must preserve checked geometry and source."""
from copy import deepcopy
import json

import pytest

from app.ai import local_semantic_wire as wire
from app.ai.adapter4_route import run_typed_fact_next_v2_route
from app.ai.local_geometry_parser import parse_geometry_problem_locally
from app.simulation.geometry_functions.typed_fact_next import parse_typed_fact_next_v2


BASE = (
    "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. "
)
COMPOSED = BASE + (
    "Tính diện tích tam giác tạo bởi A, hình chiếu vuông góc của trung điểm của SC "
    "lên mặt phẳng (ABCD) và trung điểm của SD."
)
SECTION = BASE + "Gọi M là trung điểm của SC. Dựng thiết diện của hình chóp cắt bởi mặt phẳng (ABM)."
INTERSECTION = BASE + "Dựng giao tuyến của mặt phẳng (SAD) và mặt phẳng (SBC)."


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "off")


def parse(text):
    parsed = parse_geometry_problem_locally(text, use_cache=False)
    assert parsed.payload is not None, parsed.reason_code
    return parsed.payload


@pytest.mark.parametrize("text", [COMPOSED, SECTION, INTERSECTION])
def test_exact_round_trip_keeps_construction_targets(text):
    gold = parse(text)
    encoded = wire.encode(gold)
    decoded = wire.lower(text, json.dumps(encoded, ensure_ascii=False))
    assert parse_typed_fact_next_v2(decoded) == parse_typed_fact_next_v2(gold)

    result = run_typed_fact_next_v2_route(decoded)
    assert result.status == "SERVED", result.code
    assert result.scene3d
    if text == COMPOSED:
        assert result.answers == {"q1": "a²√22"}
    else:
        assert result.answers == {}


def test_wrong_but_verbatim_source_fragment_reaches_real_grounding():
    payload = parse(COMPOSED)
    payload["premises"][0]["args"]["side"] = "9a"
    decoded = wire.lower(COMPOSED, json.dumps(wire.encode(payload), ensure_ascii=False))
    result = run_typed_fact_next_v2_route(decoded)
    assert result.status == "REFUSED"
    assert not result.scene3d


@pytest.mark.parametrize("fault", ["duplicate_id", "missing_id", "cycle", "arity", "type", "fake_quote", "wrong_host"])
def test_invalid_entity_and_source_inputs_refuse(fault):
    encoded = deepcopy(wire.encode(parse(COMPOSED)))
    if fault == "duplicate_id":
        encoded["d"].append(encoded["d"][0])
    elif fault == "missing_id":
        encoded["m"][0][-1]["target"]["polygon"][1] = "@undefined"
    elif fault == "cycle":
        first, second = encoded["d"][:2]
        first[3][0] = "@" + second[1]
    elif fault == "arity":
        encoded["d"][0].pop()
    elif fault == "type":
        encoded["d"][0][0] = "construct_object"
    elif fault == "fake_quote":
        encoded["d"][0][2] = "A sentence missing from the original input."
    elif fault == "wrong_host":
        encoded["g"][0][-1]["target_solid_id"] = "wrong"
    with pytest.raises(ValueError):
        wire.lower(COMPOSED, json.dumps(encoded))


@pytest.mark.parametrize("value", ['{"v":"r1","v":"r1"}', '{"v":"r1","s":[', 'x' * 16001])
def test_malformed_or_oversized_generation_refuses(value):
    with pytest.raises(wire.WireError):
        wire.lower(COMPOSED, value)


def test_grammar_has_distinct_version_and_public_kinds():
    grammar = wire.build_grammar()
    assert "root ::=" in grammar
    for kind in ("orthogonal_projection", "construct_intersection_line", "cylinder"):
        assert kind in grammar


def test_reference_graph_is_bounded_before_contract_traversal(monkeypatch):
    payload = wire.encode(parse(COMPOSED))
    text = payload["d"][0][2]
    payload["d"] = [["midpoint", "p0", text, ["S", "C"]]]
    for i in range(1, 30):
        payload["d"].append(["midpoint", f"p{i}", text, [f"@p{i-1}", "A"]])
    monkeypatch.setattr(wire.facts, "parse_typed_fact_next_v2", lambda _: pytest.fail("unbounded validation reached"))
    with pytest.raises(wire.WireError, match="dependency depth"):
        wire.lower(COMPOSED, json.dumps(payload))


def test_prime_spelling_is_preserved_in_source_and_canonicalized_for_binding():
    source = ("Cho hình lập phương EFGH.E'F'G'H' cạnh bằng 4a. Gọi M là trung điểm của EE'. "
              "Gọi N là trung điểm của FF'. Tính diện tích tam giác GMN.")
    gold = parse(source)
    raw = json.dumps(wire.encode(gold), ensure_ascii=False).replace("'", "′")
    lowered = wire.lower(gold["problem_text"].replace("'", "′"), raw)
    assert lowered["solids"][0]["notation"] == "EFGH.E'F'G'H'"
    assert "′" in lowered["solids"][0]["quote"]
    assert run_typed_fact_next_v2_route(lowered).status == "SERVED"
