# -*- coding: utf-8 -*-
"""Unit & Historical Corpus Verification Tests for `gaclq_spec_validator.py` (§4.2)."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import sys
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
RUNS_DIR = REPO_ROOT / "tests" / "fixtures" / "geometry" / "runs"
GACLQ_TOOLS = REPO_ROOT / "backend" / "scripts" / "eval_tools" / "runs" / "generalization-assurance-and-continual-learning-qualification" / "tools"
SPCSC_DIR = RUNS_DIR / "semantic-presentation-contract-and-ss2-closure"
CPPFV_DIR = RUNS_DIR / "construction-presentation-policy-final-validation"
GCRPQ_DIR = RUNS_DIR / "generalized-construction-reliability-pedagogical-qualification"

for _p in (str(BACKEND_DIR), str(GACLQ_TOOLS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import gaclq_spec_validator as V  # noqa: E402


def _build_exact_spcsc_malformed_meta_cone(tag: str, unit_str: str, r_v: int, h_v: int) -> dict[str, Any]:
    """Exact reproduction of lines 486-503 in `run_spcsc_eval.py:_run_metamorphic_suite`."""
    return {
        "case_id": tag,
        "family_bucket": "metamorphic_cone",
        "title": tag,
        "expected_outcome": "GOAL_VERIFIED",
        "spec_kind": "curved_frame_v1",
        "problem_text": (
            f"Cho hình nón đỉnh K, tâm đáy M, bán kính đáy {r_v}{unit_str}, chiều cao KM = {h_v}{unit_str}. "
            "Mặt phẳng (γ) song song đáy qua trung điểm I của KM. Tính diện tích thiết diện cắt bởi (γ)."
        ),
        "curved_config": {
            "solid_kind": "cone",
            "center": "M",
            "apex": "K",
            "radius": r_v,
            "height": h_v,
            "length_unit": unit_str,
            "cut_plane": {"plane_id": "pl_gamma", "z_ratio": [1, 2], "symbol": "γ"},
            "goals": [{"goal_kind": "curved_solid_section_area", "target": "csec_1"}],
        },
    }


def test_catches_exact_malformed_spcsc_meta_cone_dicts_preflight() -> None:
    for tag, unit_str, r_v, h_v in (
        ("meta_cone_unit_a", "a", 8, 15),
        ("meta_cone_unit_cm_scaled2", "cm", 16, 30),
    ):
        malformed = _build_exact_spcsc_malformed_meta_cone(tag, unit_str, r_v, h_v)
        rep = V.validate_test_spec(malformed)
        assert rep.valid is False
        assert rep.valid_for_declared_outcome is False
        assert rep.schema_and_xref_valid is False
        assert rep.primary_attribution == "HARNESS_BUG"
        assert rep.capability_scope == "OUT_OF_SCOPE_GOAL_KIND"

        codes = {i.code for i in rep.issues}
        assert "ADHOC_HARNESS_CONFIG_KEY" in codes
        assert "MISSING_REQUIRED_CONFIG_KEY" in codes
        assert "ADHOC_GOAL_SPEC_KEYS" in codes
        assert "GOAL_MISSING_OPERANDS_DICT" in codes
        assert "OUT_OF_SCOPE_GOAL_KIND" in codes

        field_paths = {i.field_path for i in rep.issues}
        for bad_k in ("curved_config.center", "curved_config.apex", "curved_config.height", "curved_config.cut_plane"):
            assert bad_k in field_paths
        for miss_k in ("curved_config.points", "curved_config.planes", "curved_config.center_label", "curved_config.top_label"):
            assert miss_k in field_paths

        # Pre-flight materialization wrapper skips materialize_case cleanly without throwing KeyError: 'points'
        mat_preview = V.validate_and_materialize_spec(malformed)
        assert mat_preview["materialized"] is False
        assert mat_preview["bridge_status"] == "SKIPPED_INVALID_SPEC"
        assert mat_preview["planner_invoked"] is False
        assert mat_preview["presentation_compiled"] is False

        attr = V.classify_failure_attribution(rep)
        assert attr["attribution_class"] == "HARNESS_BUG"
        assert attr["preflight_caught"] is True


def test_flags_spcsc_iq_05_dihedral_angle_out_of_scope_while_accepting_all_other_spcsc_cases() -> None:
    spcsc_pkg = json.loads(
        (SPCSC_DIR / "preregistered" / "spcsc_internal_qualification_set.json").read_text(encoding="utf-8")
    )
    cases = spcsc_pkg["cases"]
    assert len(cases) == 16

    for sp in cases:
        cid = sp["case_id"]
        rep = V.validate_test_spec(sp)
        if cid == "SPCSC_IQ_05_PYR_TRUE_OBTUSE_DIHEDRAL":
            assert rep.valid is False
            assert rep.valid_for_declared_outcome is False
            # Crucially, its geometry fixture structure IS valid; the failure is strictly capability scope!
            assert rep.schema_and_xref_valid is True
            assert rep.capability_scope == "OUT_OF_SCOPE_GOAL_KIND"
            assert rep.primary_attribution == "UNSUPPORTED_CAPABILITY"
            assert [g.goal_kind for g in rep.goal_audits] == ["dihedral_angle"]
            assert rep.goal_audits[0].tier == "REGISTRY_OR_DOMAIN_UNBRIDGED"
            assert {i.code for i in rep.issues} == {"OUT_OF_SCOPE_GOAL_KIND"}

            attr = V.classify_failure_attribution(rep, planner_status="UNSUPPORTED_OPERATOR")
            assert attr["attribution_class"] == "UNSUPPORTED_CAPABILITY"
            assert attr["preflight_caught"] is True
        else:
            assert rep.valid is True, f"Valid SPCSC spec {cid} rejected: {rep.to_dict()}"
            assert rep.capability_scope == "SUPPORTED"
            assert rep.primary_attribution is None
            assert len(rep.issues) == 0


def test_accepts_all_valid_historical_gcrpq_and_cppfv_specs_across_all_4_spec_kinds() -> None:
    gcrpq_pkg = json.loads(
        (GCRPQ_DIR / "preregistered" / "independent_qualification_set.json").read_text(encoding="utf-8")
    )
    cppfv_pkg = json.loads(
        (CPPFV_DIR / "preregistered" / "internal_holdout_set.json").read_text(encoding="utf-8")
    )

    batch_gcrpq = V.validate_spec_batch(gcrpq_pkg["cases"])
    assert batch_gcrpq["total_specs"] == 16
    assert batch_gcrpq["all_valid"] is True, batch_gcrpq

    batch_cppfv = V.validate_spec_batch(cppfv_pkg["cases"])
    assert batch_cppfv["total_specs"] == 20
    assert batch_cppfv["all_valid"] is True, batch_cppfv

    seen_kinds = {c["spec_kind"] for c in [*gcrpq_pkg["cases"], *cppfv_pkg["cases"]]}
    assert seen_kinds == {"poly_frame_v1", "curved_frame_v1", "sphere_frame_v1", "typed_fact_next_v2"}


def test_declared_unsupported_boundary_mode_distinguishes_intentional_boundary_from_positive_mismatch() -> None:
    spcsc_pkg = json.loads(
        (SPCSC_DIR / "preregistered" / "spcsc_internal_qualification_set.json").read_text(encoding="utf-8")
    )
    iq05 = copy.deepcopy(next(c for c in spcsc_pkg["cases"] if c["case_id"] == "SPCSC_IQ_05_PYR_TRUE_OBTUSE_DIHEDRAL"))

    # As a positive case, even with allow_declared_unsupported_boundary=True, it MUST fail validation:
    rep_pos = V.validate_test_spec(iq05, allow_declared_unsupported_boundary=True)
    assert rep_pos.valid is False
    assert rep_pos.valid_for_declared_outcome is False

    # When explicitly declared as an UNSUPPORTED_OPERATOR boundary probe:
    iq05_boundary = copy.deepcopy(iq05)
    iq05_boundary["case_id"] = "PROBE_DECLARED_DIHEDRAL_BOUNDARY"
    iq05_boundary["expected_outcome"] = "UNSUPPORTED_OPERATOR"
    rep_strict = V.validate_test_spec(iq05_boundary, allow_declared_unsupported_boundary=False)
    assert rep_strict.valid is False
    assert rep_strict.capability_scope == "OUT_OF_SCOPE_GOAL_KIND"
    assert rep_strict.valid_for_declared_outcome is True

    rep_boundary = V.validate_test_spec(iq05_boundary, allow_declared_unsupported_boundary=True)
    assert rep_boundary.valid is True
    assert rep_boundary.capability_scope == "OUT_OF_SCOPE_GOAL_KIND"
    assert rep_boundary.primary_attribution == "UNSUPPORTED_CAPABILITY"

    attr_ok = V.classify_failure_attribution(rep_boundary, planner_status="UNSUPPORTED_OPERATOR")
    assert attr_ok["attribution_class"] == "EXPECTED_UNSUPPORTED_BOUNDARY_PASS"


def test_cross_reference_tuple_float_metric_and_transformation_checks_and_4way_attribution() -> None:
    spcsc_pkg = json.loads(
        (SPCSC_DIR / "preregistered" / "spcsc_internal_qualification_set.json").read_text(encoding="utf-8")
    )
    by_id = {c["case_id"]: c for c in spcsc_pkg["cases"]}

    # 1. Float coordinate in points -> FIXTURE_BUG
    bad_float = copy.deepcopy(by_id["SPCSC_IQ_01_CONE_PAR_SEC_CM"])
    bad_float["curved_config"]["points"]["V"] = [0.0, 0.0, 12.0]
    r_float = V.validate_test_spec(bad_float)
    assert r_float.valid is False and r_float.primary_attribution == "FIXTURE_BUG"
    assert "NON_EXACT_POINT_COORD" in {i.code for i in r_float.issues}

    # 2. Broken cross-reference in plane three_points & relation line -> FIXTURE_BUG
    bad_xref = copy.deepcopy(by_id["SPCSC_IQ_02_CONE_SEC_GAMMA_A"])
    bad_xref["curved_config"]["planes"]["pl_gamma"]["three_points"] = ["M", "E", "Z_MISSING"]
    bad_xref["curved_config"]["given_relations"][0][1][0] = ["ln", "ln_NONEXISTENT"]
    r_xref = V.validate_test_spec(bad_xref)
    assert r_xref.valid is False and r_xref.primary_attribution == "FIXTURE_BUG"
    assert {"UNKNOWN_POINT_IN_PLANE", "UNKNOWN_LINE_IN_RELATION"}.issubset({i.code for i in r_xref.issues})

    # 3. Non-SPD Gram chart_metric -> FIXTURE_BUG
    bad_metric = copy.deepcopy(by_id["SPCSC_IQ_04_PYR_RHOMBUS_ANGLE_PLANES"])
    bad_metric["poly_config"]["chart_metric"] = [["1", "2", "0"], ["2", "1", "0"], ["0", "0", "1"]]
    r_metric = V.validate_test_spec(bad_metric)
    assert r_metric.valid is False and r_metric.primary_attribution == "FIXTURE_BUG"
    assert "NON_SPD_CHART_METRIC" in {i.code for i in r_metric.issues}

    # 4. Invalid pending_construction divide_segment_ratio >= 1 -> FIXTURE_BUG
    bad_ratio = copy.deepcopy(by_id["SPCSC_IQ_03_PYR_SEC_GAMMA_SYMBOL"])
    bad_ratio["poly_config"]["pending_constructions"][0]["params"]["ratio"] = "5/4"
    r_ratio = V.validate_test_spec(bad_ratio)
    assert r_ratio.valid is False and r_ratio.primary_attribution == "FIXTURE_BUG"
    assert "INVALID_DIVIDE_SEGMENT_RATIO" in {i.code for i in r_ratio.issues}

    # 5. TypedFactNext ungrounded quote & invalid TFN2 physical length_unit ('m' outside {'1', 'a'}) -> FIXTURE_BUG
    bad_quote = copy.deepcopy(by_id["SPCSC_IQ_07_SKEW_PROVENANCE_COLLISION"])
    bad_quote["payload"]["premises"][2]["quote"] = "AB = 999a"
    r_quote = V.validate_test_spec(bad_quote)
    assert r_quote.valid is False and r_quote.primary_attribution == "FIXTURE_BUG"
    assert "QUOTE_NOT_IN_PROBLEM_TEXT" in {i.code for i in r_quote.issues}

    bad_tfn_unit = copy.deepcopy(by_id["SPCSC_IQ_07_SKEW_PROVENANCE_COLLISION"])
    bad_tfn_unit["payload"]["length_unit"] = "m"
    r_tfn_unit = V.validate_test_spec(bad_tfn_unit)
    assert r_tfn_unit.valid is False and r_tfn_unit.primary_attribution == "FIXTURE_BUG"
    assert "INVALID_TFN2_LENGTH_UNIT" in {i.code for i in r_tfn_unit.issues}

    # 6. Malformed transformation_params (colliding vmap + non-positive scale) -> HARNESS_BUG
    bad_tf = copy.deepcopy(by_id["SPCSC_IQ_13_PYR_3PERP_DIST_CM"])
    bad_tf["transformation_params"] = {
        "base_family_id": "fam_pyr_3perp",
        "transformation_kind": "T01_point_renaming",
        "scale": "-2",
        "vmap": {"T": "V", "M": "V", "N": "E", "P": "F"},
    }
    r_tf = V.validate_test_spec(bad_tf)
    assert r_tf.valid is False and r_tf.primary_attribution == "HARNESS_BUG"
    assert {"INVALID_SCALE_FACTOR", "COLLIDING_VMAP_TARGETS"}.issubset({i.code for i in r_tf.issues})

    # 7. Valid supported spec that fails at runtime -> SYSTEM_BUG (never misattributed to fixture/harness/capability!)
    clean_rep = V.validate_test_spec(by_id["SPCSC_IQ_01_CONE_PAR_SEC_CM"])
    assert clean_rep.valid is True
    sys_err = V.classify_failure_attribution(clean_rep, runtime_exception=RuntimeError("simulated adapter failure"))
    assert sys_err["attribution_class"] == "SYSTEM_BUG"
    assert sys_err["preflight_caught"] is False
    clean_pass = V.classify_failure_attribution(clean_rep, planner_status="GOAL_VERIFIED", all_checks_passed=True)
    assert clean_pass["attribution_class"] == "CLEAN_PASS"


def test_gaclq_locked_evaluation_set_and_protocol_preflight_integrity() -> None:
    gaclq_prereg = RUNS_DIR / "generalization-assurance-and-continual-learning-qualification" / "preregistered"
    set_path = gaclq_prereg / "gaclq_locked_evaluation_set.json"
    proto_path = gaclq_prereg / "gaclq_evaluation_protocol.json"
    assert set_path.is_file() and proto_path.is_file()

    # Zero host paths in both preregistered artifacts
    for p in (set_path, proto_path):
        txt = p.read_text(encoding="utf-8")
        assert V.H._forbidden_regex().search(txt) is None, f"Host path leak in {p.name}"

    locked_set = json.loads(set_path.read_text(encoding="utf-8"))
    proto = json.loads(proto_path.read_text(encoding="utf-8"))
    assert V.H.sha256_file(set_path) == proto["locked_evaluation_set_sha256"]
    assert locked_set["planner_executed_in_stage_a"] is False
    assert locked_set["presentation_compiled_in_stage_a"] is False
    assert proto["zero_execution_before_lock_attestation"]["dynamic_construction_planner_invoked"] is False
    assert proto["zero_execution_before_lock_attestation"]["presentation_compilation_invoked"] is False

    cases = locked_set["cases"]
    assert len(cases) == 18
    assert len({c["family_cluster_id"] for c in cases}) == 18

    # Strict mode: 17 supported specs pass, 1 explicit capability boundary is flagged OUT_OF_SCOPE_GOAL_KIND
    strict_res = V.validate_spec_batch(cases, allow_declared_unsupported_boundary=False)
    assert strict_res["valid_specs"] == 17
    assert strict_res["invalid_specs"] == 1

    # Evaluation-set boundary mode: all 18/18 match their declared expected_outcome!
    boundary_res = V.validate_spec_batch(cases, allow_declared_unsupported_boundary=True)
    assert boundary_res["all_valid"] is True

