"""Tests for compact_clause_refs_v2 wire (`r2`), deterministic lowering, and closed GBNF."""
from copy import deepcopy
import json
import os
from pathlib import Path
import re

import pytest

from app.ai import local_clause_refs_wire as w2
from app.ai.adapter4_route import run_typed_fact_next_v2_route
from app.ai.local_geometry_parser import parse_geometry_problem_locally
from app.simulation.geometry_functions import TuChoi, typed_fact_next as tfn
from app.simulation.geometry_functions.typed_fact_next_bridge import bridge_v2


BASE = (
    "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. "
)
COMPOSED = BASE + (
    "Tính diện tích tam giác tạo bởi A, hình chiếu vuông góc của trung điểm của SC "
    "lên mặt phẳng (ABCD) và trung điểm của SD."
)
DOUBLE_NESTED = BASE + (
    "Tính diện tích tam giác tạo bởi trung điểm của đoạn thẳng nối trung điểm của SC "
    "với trung điểm của SD, A và B."
)
SECTION = BASE + "Gọi M là trung điểm của SC. Dựng thiết diện của hình chóp cắt bởi mặt phẳng (ABM)."
INTERSECTION = BASE + "Dựng giao tuyến của mặt phẳng (SAD) và mặt phẳng (SBC)."


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "off")


def _check_v2_source_gate(payload: dict) -> str | None:
    try:
        bridge_v2(payload)
        return None
    except TuChoi as exc:
        return str(exc.code or "")


def _parse(text: str) -> dict:
    parsed = parse_geometry_problem_locally(text, use_cache=False)
    assert parsed.payload is not None, parsed.reason_code
    return parsed.payload


def _norm_sections(payload: dict) -> dict:
    spec = tfn.parse_typed_fact_next_v2(payload).model_dump(mode="json", exclude_defaults=True, exclude_none=True)
    aliases = {}
    identifiers = {
        "solids": "solid_id",
        "described_points": "described_id",
        "derived_sections": "section_id",
        "simulation_goals": "goal_id",
        "math_goals": "goal_id",
        "relations": "relation_id",
        "unresolved": "unresolved_id",
    }
    for key, ident in identifiers.items():
        if key in ("solids", "described_points", "derived_sections"):
            aliases[key] = {item[ident]: str(i + 1) for i, item in enumerate(spec.get(key, []))}

    def normalize(value, field=""):
        if isinstance(value, list):
            return [normalize(x, field) for x in value]
        if isinstance(value, dict):
            return {k: normalize(v, k) for k, v in value.items() if k != "quote"}
        if isinstance(value, str):
            value = value.replace("′", "'")
            if value.startswith("@"):
                return "@" + aliases["described_points"].get(value[1:], value[1:])
            scope, delim, name = value.partition("::")
            if delim:
                return aliases["solids"].get(scope, scope) + delim + name
            if field.endswith("solid_id") or field in {"solid", "solid_a", "solid_b", "circumscribes", "inscribed_in"}:
                return aliases["solids"].get(value, value)
            if field.endswith("section_id"):
                return aliases["derived_sections"].get(value, value)
        return value

    output = {}
    for key in (*identifiers, "premises"):
        rows = [normalize(v) for v in spec.get(key, [])]
        if ident := identifiers.get(key):
            for row in rows:
                row.pop(ident, None)
        output[key] = sorted(json.dumps(row, ensure_ascii=False, sort_keys=True) for row in rows)
    output["length_unit"] = spec.get("length_unit")
    return output


@pytest.mark.parametrize("text,expected_ans", [
    (COMPOSED, {"q1": "a²√22"}),
    (DOUBLE_NESTED, {"q1": "2a²√13"}),
    (SECTION, {}),
    (INTERSECTION, {}),
])
def test_parser_fixtures_round_trip_and_route(text, expected_ans):
    gold = _parse(text)
    encoded = w2.encode(gold)
    raw = json.dumps(encoded, ensure_ascii=False, separators=(",", ":"))
    decoded = w2.lower(text, raw)
    assert _norm_sections(decoded) == _norm_sections(gold)
    assert _check_v2_source_gate(decoded) is None
    result = run_typed_fact_next_v2_route(decoded)
    assert result.status == "SERVED", result.code
    assert result.scene3d
    assert result.answers == expected_ans


@pytest.mark.parametrize("payload,check_route", [
    (
        {
            "schema_version": tfn.TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
            "problem_text": "Cho mặt cầu (C) có bán kính 3a.",
            "solids": [{"solid_id": "s1", "solid_type": "sphere", "notation": "(C)", "radius": "3a", "quote": "Cho mặt cầu (C) có bán kính 3a"}],
            "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho mặt cầu (C) có bán kính 3a"}],
            "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Cho mặt cầu (C) có bán kính 3a"}],
            "length_unit": "a",
        },
        True,
    ),
    (
        {
            "schema_version": tfn.TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
            "problem_text": (
                "Cho hình nón (N) có bán kính đáy 4a và chiều cao 3a. "
                "Mặt phẳng (P) đi qua trục cắt (N) theo tam giác SAB. "
                "Tính diện tích xung quanh hình nón (N)."
            ),
            "solids": [{"solid_id": "s1", "solid_type": "cone", "notation": "(N)", "radius": "4a", "height": "3a", "quote": "Cho hình nón (N) có bán kính đáy 4a và chiều cao 3a"}],
            "derived_sections": [{"section_id": "sec", "plane_name": "P", "target_solid_id": "s1", "plane_kind": "axial_section", "quote": "Mặt phẳng (P) đi qua trục cắt (N) theo tam giác SAB"}],
            "simulation_goals": [
                {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình nón (N) có bán kính đáy 4a và chiều cao 3a"},
                {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec", "quote": "Mặt phẳng (P) đi qua trục cắt (N) theo tam giác SAB"},
            ],
            "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "lateral_area", "target": {"solid": "(N)"}, "solid_id": "s1", "quote": "Tính diện tích xung quanh hình nón (N)"}],
            "length_unit": "a",
        },
        True,
    ),
    (
        {
            "schema_version": tfn.TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
            "problem_text": "Cho khối chóp S.ABC có mặt bên SAB tạo với đáy góc 60° và góc nhị diện bằng 45°. Dựng thiết diện của khối với mặt phẳng (T).",
            "solids": [{"solid_id": "s1", "solid_type": "pyramid", "notation": "S.ABC", "quote": "Cho khối chóp S.ABC có mặt bên SAB tạo với đáy góc 60° và góc nhị diện bằng 45°"}],
            "premises": [
                {"kind": "line_plane_angle", "solid_id": "s1", "args": {"line": ["S", "A"], "plane": ["A", "B", "C"], "value": "60°"}, "quote": "Cho khối chóp S.ABC có mặt bên SAB tạo với đáy góc 60° và góc nhị diện bằng 45°"},
                {"kind": "dihedral_angle", "solid_id": "s1", "args": {"point_a": "S", "edge": ["B", "C"], "point_b": "A", "value": "45°"}, "quote": "Cho khối chóp S.ABC có mặt bên SAB tạo với đáy góc 60° và góc nhị diện bằng 45°"},
            ],
            "unresolved": [{"unresolved_id": "u1", "kind": "missing_operand", "quote": "Dựng thiết diện của khối với mặt phẳng (T)", "missing_roles": ["target_line_or_plane"]}],
            "simulation_goals": [],
        },
        False,
    ),
    (
        {
            "schema_version": tfn.TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
            "problem_text": "Cho lăng trụ ABC.A'B'C' và trụ (T) có chiều cao 2a và bán kính a. Biết A'B' song song với AB. Tính tỉ số thể tích của s1 và s2.",
            "solids": [
                {"solid_id": "s1", "solid_type": "prism", "notation": "ABC.A'B'C'", "quote": "Cho lăng trụ ABC.A'B'C' và trụ (T) có chiều cao 2a và bán kính a"},
                {"solid_id": "s2", "solid_type": "cylinder", "notation": "(T)", "radius": "a", "height": "2a", "quote": "Cho lăng trụ ABC.A'B'C' và trụ (T) có chiều cao 2a và bán kính a"},
            ],
            "relations": [{"kind": "parallel", "relation_id": "r1", "entity_a": ["A'", "B'"], "entity_b": ["A", "B"], "quote": "Biết A'B' song song với AB"}],
            "simulation_goals": [
                {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho lăng trụ ABC.A'B'C' và trụ (T) có chiều cao 2a và bán kính a"},
                {"goal_id": "sg2", "kind": "construct_object", "target_solid_id": "s2", "quote": "Cho lăng trụ ABC.A'B'C' và trụ (T) có chiều cao 2a và bán kính a"},
            ],
            "math_goals": [{"kind": "volume_ratio", "goal_id": "q1", "numerator_solid_id": "s1", "denominator_solid_id": "s2", "quote": "Tính tỉ số thể tích của s1 và s2"}],
            "length_unit": "a",
        },
        False,
    ),
    (
        {
            "schema_version": tfn.TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
            "problem_text": "Cho hình chóp S.ABC và mặt cầu (S') ngoại tiếp hình chóp S.ABC.",
            "solids": [
                {"solid_id": "s1", "solid_type": "pyramid", "notation": "S.ABC", "quote": "Cho hình chóp S.ABC và mặt cầu (S') ngoại tiếp hình chóp S.ABC"},
                {"solid_id": "s2", "solid_type": "sphere", "notation": "(S')", "circumscribes": "s1", "quote": "Cho hình chóp S.ABC và mặt cầu (S') ngoại tiếp hình chóp S.ABC"},
            ],
            "relations": [{"kind": "circumscribes", "relation_id": "r1", "solid_a": "s2", "solid_b": "s1", "quote": "Cho hình chóp S.ABC và mặt cầu (S') ngoại tiếp hình chóp S.ABC"}],
            "simulation_goals": [
                {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình chóp S.ABC và mặt cầu (S') ngoại tiếp hình chóp S.ABC"},
                {"goal_id": "sg2", "kind": "construct_object", "target_solid_id": "s2", "quote": "Cho hình chóp S.ABC và mặt cầu (S') ngoại tiếp hình chóp S.ABC"},
            ],
        },
        False,
    ),
])
def test_diverse_capabilities_round_trip(payload, check_route):
    encoded = w2.encode(payload)
    raw = json.dumps(encoded, ensure_ascii=False, separators=(",", ":"))
    decoded = w2.lower(payload["problem_text"], raw)
    assert _norm_sections(decoded) == _norm_sections(payload)
    if check_route:
        res_gold = run_typed_fact_next_v2_route(payload)
        res_dec = run_typed_fact_next_v2_route(decoded)
        assert (res_dec.status, res_dec.code, res_dec.answers) == (res_gold.status, res_gold.code, res_gold.answers)


def test_pack_refs_guarantees_round_trip():
    for refs in (["A", "B", "C"], ["A'", "B'", "C'"], ["A1", "B2"], ["@d1", "A", "B"], ["s1::A", "s1::B"]):
        packed = w2._pack_refs(refs)
        assert w2._unpack_refs(packed) == refs


def test_wrong_verbatim_value_refuses_source_gate():
    payload = _parse(COMPOSED)
    payload["premises"][0]["args"]["side"] = "9a"
    decoded = w2.lower(COMPOSED, json.dumps(w2.encode(payload), ensure_ascii=False))
    result = run_typed_fact_next_v2_route(decoded)
    assert result.status == "REFUSED"
    assert not result.scene3d


@pytest.mark.parametrize("fault", [
    "bad_cid",
    "duplicate_json_key",
    "non_finite",
    "duplicate_id",
    "cycle",
    "depth_3",
    "arity",
    "unknown_key",
    "out_of_order",
    "exceeds_rows",
    "exceeds_bytes",
])
def test_fail_closed_rejections(fault):
    encoded = deepcopy(w2.encode(_parse(COMPOSED)))
    text = COMPOSED
    if fault == "duplicate_json_key":
        raw = '{"v":"r2","v":"r2"}'
        with pytest.raises(w2.WireV2Error):
            w2.lower(text, raw)
        return
    if fault == "non_finite":
        with pytest.raises(w2.WireV2Error):
            w2.lower(text, '{"v":"r2","s":[[NaN,"pyramid","s1","S.ABCD"]]}')
        return
    if fault == "exceeds_bytes":
        with pytest.raises(w2.WireV2Error):
            w2.lower(text, '{"v":"r2"}' + (" " * w2.MAX_WIRE_BYTES))
        return
    if fault == "out_of_order":
        raw = json.dumps({"v": "r2", "p": encoded["p"], "s": encoded["s"]}, ensure_ascii=False)
        with pytest.raises(w2.WireV2Error):
            w2.lower(text, raw)
        return
    if fault == "unknown_key":
        raw = json.dumps({"v": "r2", "z": []}, ensure_ascii=False)
        with pytest.raises(w2.WireV2Error):
            w2.lower(text, raw)
        return

    if fault == "bad_cid":
        encoded["s"][0][0] = 99
        exc_type = w2.WireV2Error
    elif fault == "duplicate_id":
        encoded["d"].append(deepcopy(encoded["d"][0]))
        exc_type = tfn.TypedFactNextValidationError
    elif fault == "cycle":
        encoded["d"][0][3] = "@" + encoded["d"][1][2]
        exc_type = w2.WireV2Error
    elif fault == "depth_3":
        encoded["d"].append([1, "midpoint", "d99", ["@d2", "A"]])
        exc_type = w2.WireV2Error
    elif fault == "arity":
        encoded["p"][0] = encoded["p"][0][:3]
        exc_type = w2.WireV2Error
    elif fault == "exceeds_rows":
        encoded["p"] = encoded["p"] * (w2.MAX_ROWS + 1)
        exc_type = w2.WireV2Error
    else:
        raise AssertionError(fault)

    with pytest.raises(exc_type):
        w2.lower(text, json.dumps(encoded, ensure_ascii=False))


def test_grammar_closed_strict_rules():
    grammar = w2.build_grammar()
    assert '"\\"v\\"" sep "\\"r2\\""' in grammar
    assert '"\\"s\\""' in grammar
    assert "object-4" not in grammar
    assert "[@A-Za-z0-9_" in grammar
    assert "°" in grammar
    for rule_name in ("sid ::=", "seg-ref ::=", "plane-ref ::=", "poly3-ref ::=", "opt-pname ::=", "row-p ::=", "row-m ::="):
        assert rule_name in grammar
    assert '"\\"α\\""' in grammar
    for missing_role in tfn.MISSING_ROLES:
        assert f'"\\"{missing_role}\\""' in grammar


def _compile_gbnf_root(grammar_str: str) -> re.Pattern[str]:
    rules: dict[str, str] = {}
    for line in grammar_str.splitlines():
        line = line.strip()
        if not line:
            continue
        name, body = line.split("::=", 1)
        rules[name.strip()] = body.strip()

    def expand(expr: str) -> str:
        out: list[str] = []
        i, n = 0, len(expr)
        while i < n:
            c = expr[i]
            if c.isspace():
                i += 1
            elif c == '"':
                j, buf = i + 1, []
                while j < n and expr[j] != '"':
                    if expr[j] == "\\":
                        j += 1
                        esc = expr[j]
                        buf.append({"t": "\t", "r": "\r", "n": "\n"}.get(esc, esc))
                    else:
                        buf.append(expr[j])
                    j += 1
                out.append(re.escape("".join(buf)))
                i = j + 1
            elif c == "[":
                j, buf = i + 1, ["["]
                while j < n and expr[j] != "]":
                    if expr[j] == "\\" and j + 1 < n:
                        buf.append(expr[j : j + 2])
                        j += 2
                    else:
                        buf.append(expr[j])
                        j += 1
                buf.append("]")
                out.append("".join(buf))
                i = j + 1
            elif c in "()|*+?{}":
                if c == "{":
                    j = expr.index("}", i)
                    out.append(expr[i : j + 1])
                    i = j + 1
                elif c == "(":
                    out.append("(?:")
                    i += 1
                else:
                    out.append(c)
                    i += 1
            elif c.isalpha():
                j = i
                while j < n and (expr[j].isalnum() or expr[j] == "-"):
                    j += 1
                out.append(f"(?:{expand(rules[expr[i:j]])})")
                i = j
            else:
                raise ValueError(f"Unexpected GBNF char {c!r} at {i}")
        return "".join(out)

    return re.compile(r"\A" + expand(rules["root"]) + r"\Z", re.DOTALL)


def test_tightened_grammar_accepts_valid_and_rejects_malformed():
    root_pat = _compile_gbnf_root(w2.build_grammar())
    for text in (COMPOSED, DOUBLE_NESTED, SECTION, INTERSECTION):
        raw = json.dumps(w2.encode(_parse(text)), ensure_ascii=False, separators=(",", ":"))
        assert root_pat.match(raw) is not None

    bad_samples = {
        "axial_in_solid_id": '{"v":"r2","s":[[0,"cone","axial_section","(T)","2a","3"]]}',
        "double_at_ref": '{"v":"r2","d":[[0,"midpoint","m1","@m1@@m2"]]}',
        "bad_goal_target_line": '{"v":"r2","g":[[0,"target_line","g1","s1"]]}',
        "plane_1_ref_str": '{"v":"r2","s":[[0,"pyramid","s1","S.ABCD"]],"p":[[0,"s1","right_prism","P","5"]]}',
        "plane_2_ref_list": '{"v":"r2","s":[[0,"pyramid","s1","S.ABCD"]],"p":[[0,"s1","perpendicular_line_plane","SA",["E\'","G"]]]}',
        "plane_at_ref": '{"v":"r2","s":[[0,"pyramid","s1","S.ABCD"]],"p":[[0,"s1","perpendicular_line_plane","SA",["A","B","@m1"]]]}',
        "seg_1_ref": '{"v":"r2","s":[[0,"pyramid","s1","S.ABCD"]],"p":[[0,"s1","segment_length",["K"],"4"]]}',
        "subj_3_pts": '{"v":"r2","u":[[0,"ambiguous","u1","K\'LN",["height"]]]}',
        "bad_missing_role": '{"v":"r2","u":[[0,"missing_operand","u1","",["bad_role"]]]}',
    }
    for name, raw in bad_samples.items():
        assert root_pat.match(raw) is None, f"Tightened GBNF unexpectedly accepted {name}"


def test_optional_historical_p8_p9_round_trip():
    storage_root = os.environ.get("AXO_STORAGE_ROOT", "")
    if not storage_root:
        pytest.skip("AXO_STORAGE_ROOT not set.")
    p8_cand = Path(storage_root) / "research/SS1/learned-semantics-20261205/verified-learning-data/learning_data_candidates.jsonl"
    p9_dir = Path(storage_root) / "research/SS1/semantic-representation-20261206"
    if not p8_cand.exists() or not (p9_dir / "learning/holdout.jsonl").exists():
        pytest.skip("External Phase 8/9 research storage corpus not mounted.")
    items = []
    for line in p8_cand.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            if row.get("verification", {}).get("exact_match"):
                items.append(row["gold_typed_facts"])
    for sub in ("learning/train.jsonl", "learning/validation.jsonl", "learning/holdout.jsonl", "curved/holdout.jsonl", "development/composition.jsonl"):
        p = p9_dir / sub
        if p.exists():
            for line in p.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    row = json.loads(line)
                    g = row.get("canonical") or row.get("gold_typed_facts")
                    if g:
                        items.append(g)
    assert len(items) >= 350
    for gold in items:
        raw = json.dumps(w2.encode(gold), ensure_ascii=False, separators=(",", ":"))
        low = w2.lower(gold["problem_text"], raw)
        assert _norm_sections(low) == _norm_sections(gold)
        assert _check_v2_source_gate(low) == _check_v2_source_gate(gold)
