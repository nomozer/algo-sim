# -*- coding: utf-8 -*-
"""SPIQ qualification tests: 5-layer presentation audit, runtime enforcement & counterexamples."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import sys
from typing import Any

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]
REPO_ROOT = BACKEND_DIR.parent
CPPFV_TOOLS = REPO_ROOT / "docs" / "evaluation" / "geometry" / "runs" / "construction-presentation-policy-final-validation" / "tools"
CRPF_TOOLS = REPO_ROOT / "docs" / "evaluation" / "geometry" / "runs" / "construction-reasoning-pedagogical-fidelity" / "tools"
GCRPQ_TOOLS = REPO_ROOT / "docs" / "evaluation" / "geometry" / "runs" / "generalized-construction-reliability-pedagogical-qualification" / "tools"
UCP_TOOLS = REPO_ROOT / "docs" / "evaluation" / "geometry" / "runs" / "unified-construction-presentation-final-ss2-qualification" / "tools"
for _p in (str(BACKEND_DIR), str(CPPFV_TOOLS), str(CRPF_TOOLS), str(GCRPQ_TOOLS), str(UCP_TOOLS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cppfv_common as CP  # noqa: E402
import crpf_rubric_and_cases as CR  # noqa: E402
from app.simulation.construction import policy as P, presentation_adapter as PA  # noqa: E402
from app.simulation.construction.educational_presentation import (  # noqa: E402
    PRESENTATION_ISSUE_SEVERITY,
    SEVERITY_ADVISORY,
    SEVERITY_CRITICAL,
    SEVERITY_MAJOR,
    SEVERITY_MINOR,
    validate_official_sample_scene_presentation,
    validate_student_presentation_output,
)
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402

GACLQ_FIXTURE = (
    REPO_ROOT
    / "docs"
    / "evaluation"
    / "geometry"
    / "runs"
    / "generalization-assurance-and-continual-learning-qualification"
    / "preregistered"
    / "gaclq_locked_evaluation_set.json"
)
CPPFV_FIXTURE = (
    REPO_ROOT
    / "docs"
    / "evaluation"
    / "geometry"
    / "runs"
    / "construction-presentation-policy-final-validation"
    / "preregistered"
    / "internal_holdout_set.json"
)

_CACHE: dict[str, tuple[Any, Any, dict[str, Any]]] = {}


def _load_cases() -> dict[str, dict[str, Any]]:
    g_cases = json.loads(GACLQ_FIXTURE.read_text(encoding="utf-8"))["cases"]
    c_cases = json.loads(CPPFV_FIXTURE.read_text(encoding="utf-8"))["cases"]
    by_id: dict[str, dict[str, Any]] = {}
    for c in [*c_cases, *g_cases]:
        by_id[str(c["case_id"])] = c
    return by_id


def _compile_case(prefix: str) -> tuple[Any, Any, dict[str, Any]]:
    if prefix in _CACHE:
        fr, pr, mb = _CACHE[prefix]
        return fr, pr, copy.deepcopy(mb)
    cases = _load_cases()
    matches = [c for cid, c in cases.items() if prefix in cid]
    assert matches, f"Missing fixture case matching {prefix}"
    planner = DynamicConstructionPlanner(mode="v2")
    gf = CP.guide_factory(CP.REL98_PROFILE)
    bd = SearchBudget(**CP.BUDGET_COMMON, **P.SEARCH_ENGINES[CP.CPSEQ_ENGINE])
    _, fr, gs, _ = CP.materialize_case(matches[0])
    pr = planner.plan(frame=fr, goal_specs=gs, budget=bd, policy_guide=gf())
    assert pr.plans, f"Planner returned 0 plans for {prefix}"
    mb = PA.compile_multiplan_scene3d_bundle(fr, pr.plans)
    _CACHE[prefix] = (fr, pr, copy.deepcopy(mb))
    return fr, pr, mb


def _find_obj(sc: dict[str, Any], oid: str) -> dict[str, Any]:
    for obj in sc.get("objects") or ():
        if obj.get("id") == oid:
            return obj
    raise AssertionError(f"Object {oid} not found")


def _strip_id_from_retired(sc: dict[str, Any], oid: str) -> None:
    for st in sc.get("formation", {}).get("steps", []):
        if oid in (st.get("retired_ids") or ()):
            st["retired_ids"] = [x for x in st["retired_ids"] if x != oid]


def test_spiq_runtime_multiplan_bundle_filters_invalid_and_fails_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    fr, pr, mb = _compile_case("CPPFV_IH_04")
    assert mb["plans_count"] >= 2
    assert mb["filtered_invalid_plan_count"] == 0
    assert mb["multiplan_validation"]["valid"] is True

    orig_validate = PA._validate_and_cache_bundle_scene
    call_counter = {"n": 0}

    def fail_first_plan(*args: Any, **kwargs: Any) -> tuple[dict[str, Any], dict[str, Any], float]:
        sc, val_rep, val_ms = orig_validate(*args, **kwargs)
        idx = call_counter["n"]
        call_counter["n"] += 1
        if idx == 0:
            bad_rep = copy.deepcopy(val_rep)
            bad_rep["valid"] = False
            bad_rep["blocking_valid"] = False
            bad_rep["issues"] = list(bad_rep.get("issues") or []) + [
                {"code": "PREMATURE_OBJECT_APPEARANCE", "severity": SEVERITY_CRITICAL, "detail": "injected failure"}
            ]
            bad_rep["issue_count"] = len(bad_rep["issues"])
            return sc, bad_rep, val_ms
        return sc, val_rep, val_ms

    monkeypatch.setattr(PA, "_validate_and_cache_bundle_scene", fail_first_plan)
    filtered_mb = PA.compile_multiplan_scene3d_bundle(fr, pr.plans)
    assert filtered_mb["filtered_invalid_plan_count"] == 1
    assert filtered_mb["plans_count"] == mb["plans_count"] - 1
    assert filtered_mb["multiplan_validation"]["valid"] is True
    assert filtered_mb["plans"][0]["rank"] == 1
    assert filtered_mb["plans"][0]["label"] == "Cách 1"

    def fail_all_plans(*args: Any, **kwargs: Any) -> tuple[dict[str, Any], dict[str, Any], float]:
        sc, val_rep, val_ms = orig_validate(*args, **kwargs)
        bad_rep = copy.deepcopy(val_rep)
        bad_rep["valid"] = False
        bad_rep["blocking_valid"] = False
        bad_rep["issues"] = list(bad_rep.get("issues") or []) + [
            {"code": "UNRETIRED_CIRCUMSPHERE_SCAFFOLDING", "severity": SEVERITY_MAJOR, "detail": "all plans failed"}
        ]
        bad_rep["issue_count"] = len(bad_rep["issues"])
        return sc, bad_rep, val_ms

    monkeypatch.setattr(PA, "_validate_and_cache_bundle_scene", fail_all_plans)
    all_bad_mb = PA.compile_multiplan_scene3d_bundle(fr, pr.plans)
    assert all_bad_mb["multiplan_validation"]["valid"] is False
    assert any(
        "PRESENTATION_BLOCKING_VALIDATION_FAILED" in str(msg)
        for msg in all_bad_mb["multiplan_validation"].get("issues", [])
    )


def _mutate_scene(kind: str) -> tuple[Any, Any, dict[str, Any]]:
    if kind == "premature_appearance":
        fr, pr, mb = _compile_case("CPPFV_IH_04")
        sc = mb["plans"][0]["scene3d"]
        steps = sc["formation"]["steps"]
        m_obj = _find_obj(sc, "M_P_S")
        m_obj["visibility_lifecycle"]["first_step"] = 0
        m_obj["visibility_lifecycle"]["active_windows"] = [[0, len(steps) - 1]]
        for idx in range(0, 5):
            if "M_P_S" not in steps[idx]["visible_ids"]:
                steps[idx]["visible_ids"].append("M_P_S")
        return fr, pr.plans[0].proof_graph, sc

    if kind == "unretired_cutting_plane":
        fr, pr, mb = _compile_case("CPPFV_IH_07")
        sc = mb["plans"][0]["scene3d"]
        steps = sc["formation"]["steps"]
        last_idx = len(steps) - 1
        _strip_id_from_retired(sc, "pl_sec")
        pl = _find_obj(sc, "pl_sec")
        lc = pl["visibility_lifecycle"]
        lc["hide_after_step"] = None
        lc["active_windows"] = [[lc["first_step"], last_idx]]
        if "pl_sec" not in steps[last_idx]["visible_ids"]:
            steps[last_idx]["visible_ids"].append("pl_sec")
        return fr, pr.plans[0].proof_graph, sc

    if kind == "unretired_circumsphere_scaffolding":
        fr, pr, mb = _compile_case("CPPFV_IH_04")
        sc = mb["plans"][0]["scene3d"]
        steps = sc["formation"]["steps"]
        last_idx = len(steps) - 1
        _strip_id_from_retired(sc, "bis_P_S")
        bis = _find_obj(sc, "bis_P_S")
        lc = bis["visibility_lifecycle"]
        lc["hide_after_step"] = None
        lc["active_windows"] = [[lc["first_step"], last_idx]]
        if "bis_P_S" not in steps[last_idx]["visible_ids"]:
            steps[last_idx]["visible_ids"].append("bis_P_S")
        return fr, pr.plans[0].proof_graph, sc

    if kind == "missing_reused_reactivation":
        fr, pr, mb = _compile_case("CPPFV_IH_04")
        sc = mb["plans"][0]["scene3d"]
        steps = sc["formation"]["steps"]
        m_obj = _find_obj(sc, "M_P_S")
        m_obj["visibility_lifecycle"]["hide_after_step"] = 5
        m_obj["visibility_lifecycle"]["active_windows"] = [[5, 5]]
        m_obj["visibility_lifecycle"]["reappear_steps"] = []
        steps[6].setdefault("retired_ids", [])
        if "M_P_S" not in steps[6]["retired_ids"]:
            steps[6]["retired_ids"].append("M_P_S")
        steps[6]["visible_ids"] = [x for x in steps[6]["visible_ids"] if x != "M_P_S"]
        steps[7].setdefault("focus_ids", [])
        if "M_P_S" not in steps[7]["focus_ids"]:
            steps[7]["focus_ids"].append("M_P_S")
        return fr, pr.plans[0].proof_graph, sc

    if kind == "premature_goal_witness_retirement":
        fr, pr, mb = _compile_case("CPPFV_IH_04")
        sc = mb["plans"][0]["scene3d"]
        steps = sc["formation"]["steps"]
        last_idx = len(steps) - 1
        rad = _find_obj(sc, "seg_circ_radius_sph_out")
        rad["visibility_lifecycle"]["hide_after_step"] = max(0, last_idx - 1)
        rad["visibility_lifecycle"]["active_windows"] = [[rad["visibility_lifecycle"]["first_step"], max(0, last_idx - 1)]]
        steps[last_idx]["visible_ids"] = [x for x in steps[last_idx]["visible_ids"] if x != "seg_circ_radius_sph_out"]
        steps[last_idx].setdefault("retired_ids", []).append("seg_circ_radius_sph_out")
        return fr, pr.plans[0].proof_graph, sc

    if kind == "missing_target_angle_witness":
        fr, pr, mb = _compile_case("GACLQ_LE_04")
        sc = mb["plans"][0]["scene3d"]
        for st in sc["formation"]["steps"]:
            st.pop("angle_witness_meta", None)
        return fr, pr.plans[0].proof_graph, sc

    if kind == "invalid_angle_witness_geometry":
        fr, pr, mb = _compile_case("GACLQ_LE_04")
        sc = mb["plans"][0]["scene3d"]
        for st in sc["formation"]["steps"]:
            if st.get("angle_witness_meta"):
                st["angle_witness_meta"]["tip1_id"] = st["angle_witness_meta"]["apex_id"]
                st["angle_witness_meta"]["tip2_id"] = st["angle_witness_meta"]["apex_id"]
        return fr, pr.plans[0].proof_graph, sc

    if kind == "plane_section_binding_mismatch":
        fr, pr, mb = _compile_case("CPPFV_IH_07")
        sc = mb["plans"][0]["scene3d"]
        sec = _find_obj(sc, "sec_goal")
        sec["depends"] = ["solid_main"]
        sec["computational_depends"] = ["solid_main"]
        pl = _find_obj(sc, "pl_sec")
        pl["point"] = ["0", "0", "99"]
        return fr, pr.plans[0].proof_graph, sc

    if kind == "cross_goal_auxiliary_leak":
        fr, pr, mb = _compile_case("GACLQ_LE_13")
        sc = mb["plans"][0]["scene3d"]
        steps = sc["formation"]["steps"]
        aux_obj = copy.deepcopy(_find_obj(sc, "edge_given_H_V"))
        aux_obj["id"] = "aux_q1_only_leak"
        aux_obj["origin"] = "derived"
        aux_obj["visual_role"] = "construction_helper"
        aux_obj["depends"] = ["H", "V"]
        aux_obj["visible_prerequisites"] = ["H", "V"]
        aux_obj["visibility_lifecycle"] = {
            "first_step": 1,
            "hide_after_step": None,
            "active_steps": list(range(1, len(steps))),
            "active_windows": [[1, len(steps) - 1]],
            "reappear_steps": [],
            "goal_group_ids": ["q1"],
            "pedagogical_role": "scaffolding_helper",
            "lifecycle_reason": "leaked_across_goal",
        }
        sc["objects"].append(aux_obj)
        steps[1].setdefault("created_ids", []).append("aux_q1_only_leak")
        for idx in range(1, len(steps)):
            steps[idx]["visible_ids"].append("aux_q1_only_leak")
        steps[-1]["active_goal_groups"] = ["q2"]
        return fr, pr.plans[0].proof_graph, sc

    if kind == "orphan_label_on_hidden":
        fr, pr, mb = _compile_case("CPPFV_IH_04")
        sc = mb["plans"][0]["scene3d"]
        steps = sc["formation"]["steps"]
        steps[-1].setdefault("focus_ids", []).append("bis_P_S")
        return fr, pr.plans[0].proof_graph, sc

    if kind == "student_answer_leak":
        fr, pr, mb = _compile_case("GACLQ_LE_04")
        sc = mb["plans"][0]["scene3d"]
        sc["formation"]["steps"][-1]["learner_text"] = "Kết quả bằng 60°."
        return fr, pr.plans[0].proof_graph, sc

    if kind == "conflicting_lifecycle_fields":
        fr, pr, mb = _compile_case("CPPFV_IH_04")
        sc = mb["plans"][0]["scene3d"]
        m_obj = _find_obj(sc, "M_P_S")
        m_obj["visibility_lifecycle"]["active_windows"] = [[5, 5], [7, 8]]
        m_obj["visibility_lifecycle"]["reappear_steps"] = []
        return fr, pr.plans[0].proof_graph, sc

    raise AssertionError(f"Unknown mutation {kind}")


@pytest.mark.parametrize(
    ("mutation_kind", "expected_code"),
    [
        ("premature_appearance", "PREMATURE_OBJECT_APPEARANCE"),
        ("unretired_cutting_plane", "UNRETIRED_CUTTING_PLANE_AFTER_SECTION_CLOSED"),
        ("unretired_circumsphere_scaffolding", "UNRETIRED_CIRCUMSPHERE_SCAFFOLDING"),
        ("missing_reused_reactivation", "MISSING_REUSED_OBJECT_REACTIVATION"),
        ("premature_goal_witness_retirement", "PREMATURE_GOAL_WITNESS_RETIREMENT"),
        ("missing_target_angle_witness", "MISSING_TARGET_ANGLE_WITNESS"),
        ("invalid_angle_witness_geometry", "INVALID_ANGLE_WITNESS_GEOMETRY"),
        ("plane_section_binding_mismatch", "PLANE_SECTION_BINDING_MISMATCH"),
        ("cross_goal_auxiliary_leak", "CROSS_GOAL_AUXILIARY_LEAK"),
        ("orphan_label_on_hidden", "ORPHAN_LABEL_OR_MARKER_ON_HIDDEN_OBJECT"),
        ("student_answer_leak", "STUDENT_ANSWER_LEAK"),
        ("conflicting_lifecycle_fields", "INCONSISTENT_MULTIPLAN_STATE_LEAK"),
    ],
)
def test_spiq_12_semantic_presentation_mutations_all_detected(
    mutation_kind: str,
    expected_code: str,
) -> None:
    assert expected_code in PRESENTATION_ISSUE_SEVERITY
    assert PRESENTATION_ISSUE_SEVERITY[expected_code] in (SEVERITY_CRITICAL, SEVERITY_MAJOR)
    fr, pg, mutated_scene = _mutate_scene(mutation_kind)
    rep = validate_student_presentation_output(mutated_scene, fr, proof_graph=pg)
    assert rep["valid"] is False, f"{mutation_kind} was not rejected"
    assert rep["blocking_valid"] is False
    codes = {iss["code"] for iss in rep["issues"]}
    assert expected_code in codes, f"Expected {expected_code} for {mutation_kind}, got {codes}"


def test_spiq_advisory_tier_is_non_blocking_and_backward_compatible() -> None:
    fr, pr, mb = _compile_case("GACLQ_LE_13")
    sc = mb["plans"][0]["scene3d"]
    rep = validate_student_presentation_output(sc, fr, proof_graph=pr.plans[0].proof_graph)
    assert SEVERITY_ADVISORY == "ADVISORY"
    assert rep["check_count"] == 19
    assert rep["semantic_check_count"] == 7
    assert set(rep["severity_counts"].keys()) == {SEVERITY_CRITICAL, SEVERITY_MAJOR, SEVERITY_MINOR}
    assert SEVERITY_ADVISORY in rep["four_tier_severity_counts"]
    assert rep["advisory_count"] >= 1
    assert rep["valid"] is True
    assert rep["blocking_valid"] is True
    assert rep["issues"] == []


@pytest.mark.parametrize(
    "case_prefix",
    [
        "CPPFV_IH_03",
        "CPPFV_IH_04",
        "CPPFV_IH_06",
        "CPPFV_IH_07",
        "CPPFV_IH_08",
        "CPPFV_IH_15",
        "GACLQ_LE_04",
        "GACLQ_LE_07",
        "GACLQ_LE_12",
        "GACLQ_LE_13",
    ],
)
def test_spiq_key_holdout_and_gaclq_counterexamples_zero_false_positives(case_prefix: str) -> None:
    fr, pr, mb = _compile_case(case_prefix)
    for idx, plan_entry in enumerate(mb["plans"]):
        pg = pr.plans[idx].proof_graph if idx < len(pr.plans) else None
        rep = validate_student_presentation_output(plan_entry["scene3d"], fr, proof_graph=pg)
        assert rep["blocking_valid"] is True, f"{case_prefix} blocking failure: {rep['issues']}"
        assert rep["issues"] == []
        assert rep["spiq_layer_check_count"] == 12
        assert all(rep["spiq_layer_checks"].values())


def test_spiq_multi_interval_reactivation_and_counterexamples_accepted() -> None:
    # Counterexample 1: Multi-interval reactivation [[2, 2], [6, 7]] with retired gap at steps 3-5
    fr, pr, mb = _compile_case("CPPFV_IH_04")
    sc = mb["plans"][0]["scene3d"]
    steps = sc["formation"]["steps"]
    ln_obj = _find_obj(sc, "ln_P_S")
    ln_obj["visibility_lifecycle"]["first_step"] = 2
    ln_obj["visibility_lifecycle"]["hide_after_step"] = 2
    ln_obj["visibility_lifecycle"]["active_steps"] = [2, 6, 7]
    ln_obj["visibility_lifecycle"]["active_windows"] = [[2, 2], [6, 7]]
    ln_obj["visibility_lifecycle"]["reappear_steps"] = [6, 7]
    ln_obj["visibility_lifecycle"]["lifecycle_reason"] = "multi_window_reactivated"
    steps[3].setdefault("retired_ids", [])
    if "ln_P_S" not in steps[3]["retired_ids"]:
        steps[3]["retired_ids"].append("ln_P_S")
    steps[6].setdefault("reappear_ids", [])
    if "ln_P_S" not in steps[6]["reappear_ids"]:
        steps[6]["reappear_ids"].append("ln_P_S")
    steps[6].setdefault("focus_ids", [])
    if "ln_P_S" not in steps[6]["focus_ids"]:
        steps[6]["focus_ids"].append("ln_P_S")
    steps[8].setdefault("retired_ids", [])
    if "ln_P_S" not in steps[8]["retired_ids"]:
        steps[8]["retired_ids"].append("ln_P_S")
    rep = validate_student_presentation_output(sc, fr, proof_graph=pr.plans[0].proof_graph)
    assert rep["spiq_layer_checks"]["L2_reused_object_reactivated"] is True
    assert rep["spiq_layer_checks"]["L5_lifecycle_fields_consistent"] is True
    assert rep["blocking_valid"] is True, f"Valid multi-interval reactivation rejected: {rep['issues']}"

    # Counterexample 2: Exterior intersection point keeps cutting plane visible after section closed
    fr_ext, pr_ext, mb_ext = _compile_case("CPPFV_IH_07")
    sc_ext = mb_ext["plans"][0]["scene3d"]
    steps_ext = sc_ext["formation"]["steps"]
    last_ext = len(steps_ext) - 1
    _strip_id_from_retired(sc_ext, "pl_sec")
    pl_ext = _find_obj(sc_ext, "pl_sec")
    pl_ext["visibility_lifecycle"]["hide_after_step"] = None
    pl_ext["visibility_lifecycle"]["active_windows"] = [[pl_ext["visibility_lifecycle"]["first_step"], last_ext]]
    if "pl_sec" not in steps_ext[last_ext]["visible_ids"]:
        steps_ext[last_ext]["visible_ids"].append("pl_sec")
    # Place section.edge_intersection point outside polyhedron and keep incident trace segments consistent
    sec_pt = _find_obj(sc_ext, "sec_goal_pt_4")
    sec_pt["xyz"] = ["100", "100", "2"]
    for obj in sc_ext["objects"]:
        ep_ids = obj.get("endpoint_ids") or ()
        if obj.get("type") == "segment3" and "sec_goal_pt_4" in ep_ids:
            idx_ep = list(ep_ids).index("sec_goal_pt_4")
            if idx_ep == 0:
                obj["point_a"] = ["100", "100", "2"]
            else:
                obj["point_b"] = ["100", "100", "2"]
            if isinstance(obj.get("endpoints"), list) and len(obj["endpoints"]) == 2:
                obj["endpoints"][idx_ep] = ["100", "100", "2"]
    rep_ext = validate_student_presentation_output(sc_ext, fr_ext, proof_graph=pr_ext.plans[0].proof_graph)
    assert rep_ext["spiq_layer_checks"]["L2_cutting_plane_retired_on_closed_interior_section"] is True
    assert rep_ext["blocking_valid"] is True, f"Valid exterior trace counterexample rejected: {rep_ext['issues']}"


def test_spiq_orthogonal_angle_line_plane_counterexample_accepted() -> None:
    fr, pr, mb = _compile_case("CPPFV_IH_15")
    sc = mb["plans"][0]["scene3d"]
    steps = sc["formation"]["steps"]
    # Add an explicit orthogonal (90 deg) angle_witness_meta entry with arc_expected=False
    steps[-1]["angle_witness_meta"] = {
        "goal_id": "n_goal_ortho",
        "goal_kind": "angle_line_plane",
        "arc_expected": False,
        "is_obtuse": False,
        "vertex_id": "A",
        "apex_id": "A",
        "foot_id": "A",
        "ray1_id": "edge_given_T_A",
        "ray2_id": "edge_given_A_B",
        "tip1_id": "T",
        "tip2_id": "B",
    }
    rep = validate_student_presentation_output(sc, fr, proof_graph=pr.plans[0].proof_graph)
    assert rep["spiq_layer_checks"]["L1_angle_witness_geometry_valid"] is True
    assert rep["spiq_layer_checks"]["L3_target_angle_witness_complete"] is True
    assert rep["blocking_valid"] is True, f"Valid 90-deg angle_line_plane counterexample rejected: {rep['issues']}"


def test_spiq_all_22_official_samples_zero_false_positives() -> None:
    samples = CR.build_22_sample_envelopes()
    assert len(samples) == 22
    for sample in samples:
        sid = sample["simulation_id"]
        rep = validate_official_sample_scene_presentation(sample["scene3d"])
        assert rep["blocking_valid"] is True, f"Sample {sid} failed blocking: {rep['issues']}"
        assert rep["issues"] == [], f"Sample {sid} reported issues: {rep['issues']}"
