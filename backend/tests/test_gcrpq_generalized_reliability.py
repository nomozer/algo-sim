# -*- coding: utf-8 -*-
"""GCRPQ Hypothesis Tests (H1-H5): Generalized Geometry, Pedagogy, VACL Safety & 14-Mutation Validator Audit."""
from __future__ import annotations

import copy
from dataclasses import replace as _dc_replace
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys
import uuid
from typing import Any

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
CRPF_TOOLS = REPO_ROOT / "backend" / "scripts" / "eval_tools" / "runs" / "construction-reasoning-pedagogical-fidelity" / "tools"
UCP_TOOLS = REPO_ROOT / "backend" / "scripts" / "eval_tools" / "runs" / "unified-construction-presentation-final-ss2-qualification" / "tools"
for _p in (str(BACKEND_DIR), str(CRPF_TOOLS), str(UCP_TOOLS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import crpf_common as C  # noqa: E402
import crpf_rubric_and_cases as CR  # noqa: E402
from app import main as app_main  # noqa: E402
from app.persistence.db import Base  # noqa: E402
from app.persistence import step_edit_models as _sem  # noqa: F401, E402
from app.simulation.construction import (  # noqa: E402
    bridge as B,
    policy as P,
    presentation_adapter as PA,
    state as S,
)
from app.simulation.construction.educational_presentation import (  # noqa: E402
    classify_point_necessity,
    resolve_effective_display_length_unit,
    validate_student_presentation_output,
)
from app.simulation.construction.graph import learner_display_names  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, GoalSpec, SearchBudget  # noqa: E402
from app.simulation.construction.vacl import DEFAULT_VACL_MODE, resolve_vacl_mode  # noqa: E402
from app.simulation.construction.vacl.edit_bridge import (  # noqa: E402
    _check_source_premises_and_goal_preserved,
    build_edit_context_from_plan_result,
    inspect_step_editability,
)
from app.simulation.construction.vacl.schema import (  # noqa: E402
    AUTHORIZED_TRAINING_ROLES,
    STUDENT_TRAINING_ALLOWED,
)
from app.simulation.geometry import exact as E, metric as M  # noqa: E402
from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity  # noqa: E402
from app.simulation.geometry_functions.feedback_dataset import (  # noqa: E402
    EDIT_SEMANTIC_CLASSES,
    approve_step_feedback,
    export_step_feedback_dataset,
    record_step_feedback_attempt,
)
from tests.cache_policy import assert_cache_policy_at_least  # noqa: E402

FROZEN_REL98_SHA256 = "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580"
FROZEN_REL98_WEIGHTS_SHA256 = "3417fb2678a680d945e5b121e6b9a0455e6a63832c73aaff55b46b8d2a4b6bca"


@pytest.fixture(scope="module")
def gcrpq_compiled_suite() -> dict[str, dict[str, Any]]:
    cases = {sp["case_id"]: sp for sp in CR.build_22_acceptance_cases()}
    gen = {sp["case_id"]: sp for sp in CR.build_12_generalization_cases()}
    planner = DynamicConstructionPlanner(mode="v2")
    gf = C.guide_factory(C.REL98_PROFILE)
    bd = SearchBudget(**C.BUDGET_COMMON, **P.SEARCH_ENGINES[C.CPSEQ_ENGINE])

    out: dict[str, dict[str, Any]] = {}
    targets = [
        ("P75_01_dpp_rect_pyr", cases["P75_01_dpp_rect_pyr"]),
        ("P75_07_skew_sq_pyr", cases["P75_07_skew_sq_pyr"]),
        ("P75_47_mg_rtri", cases["P75_47_mg_rtri"]),
        ("P75_67_m0_cuboid_vol", cases["P75_67_m0_cuboid_vol"]),
        ("S2_17_prism_eqtri23_dihedral_ApBC_ABC", cases["S2_17_prism_eqtri23_dihedral_ApBC_ABC"]),
        ("CPSEQ_CURVED_CONE_1", cases["CPSEQ_CURVED_CONE_1"]),
        ("CPSEQ_CURVED_CYL_1", cases["CPSEQ_CURVED_CYL_1"]),
        ("CRPF_GEN_06_CONE_PAR_SEC_RENAMED", gen["CRPF_GEN_06_CONE_PAR_SEC_RENAMED"]),
        ("CRPF_GEN_07_CYL_AXIAL_RENAMED", gen["CRPF_GEN_07_CYL_AXIAL_RENAMED"]),
        ("CRPF_GEN_10_PRISM_DIHEDRAL_RENAMED", gen["CRPF_GEN_10_PRISM_DIHEDRAL_RENAMED"]),
    ]
    for cid, sp in targets:
        if "item" in sp:
            fr, gs = sp["item"]["frame"], sp["item"]["goal_specs"]
        elif "frame" in sp:
            fr, gs = sp["frame"], sp["goal_specs"]
        else:
            br = B.bridge_verified_facts_to_construction_input(
                case_id=cid, problem_text=sp["problem_text"], raw_facts_payload=sp["payload"]
            )
            assert br.accepted and br.frame is not None
            fr, gs = br.frame, br.goal_specs
        pr = planner.plan(frame=fr, goal_specs=gs, budget=bd, policy_guide=gf())
        assert pr.status == "GOAL_VERIFIED" and pr.best_plan is not None, f"{cid} failed: {pr.status}"
        bundle = PA.compile_multiplan_scene3d_bundle(fr, pr.plans)
        safe_bundle = PA.project_student_facing_construction_bundle(bundle)
        out[cid] = {
            "frame": fr,
            "goal_specs": gs,
            "plan_result": pr,
            "bundle": bundle,
            "safe_bundle": safe_bundle,
            "scene3d": bundle["plans"][0]["scene3d"],
            "safe_scene3d": safe_bundle["plans"][0]["scene3d"],
        }
    return out


def test_gcrpq_h1_source_unit_labels_orphans_and_witnesses(gcrpq_compiled_suite: dict[str, dict[str, Any]]) -> None:
    # 1a. Source unit inference rejects substring collision inside Vietnamese words ('đoạn', 'cạnh', 'tam', 'bằng')
    assert B._infer_source_length_unit("Cho hình chóp S.ABCD có cạnh đáy bằng 4, chiều cao bằng 5.") == "1"
    assert B._infer_source_length_unit("Hình hộp có AB = 3cm, AD = 4cm, AA' = 12cm.") == "cm"
    assert B._infer_source_length_unit("Cho hình lập phương cạnh bằng 2a và AA' = a√3.") == "a"

    # 1b. Stale frame.length_unit="a" on dimensionless cylinder text is overridden & flagged
    for cyl_cid, orphan_lbl in (("CPSEQ_CURVED_CYL_1", "D"), ("CRPF_GEN_07_CYL_AXIAL_RENAMED", "Z")):
        entry = gcrpq_compiled_suite[cyl_cid]
        fr, sc = entry["frame"], entry["scene3d"]
        eff_lu, u_diag = resolve_effective_display_length_unit(fr)
        assert eff_lu == "1"
        assert u_diag["source_unit_mismatch"] is True
        assert sc["length_unit"] == "1"
        assert sc["diagnostics"]["unit_diagnostics"]["source_unit_mismatch"] is True
        for st in sc["formation"]["steps"]:
            assert not any(tok in st["learner_text"] for tok in ("5a", "8a", "3a"))
            if "csec_1" in st.get("created_ids", ()):
                assert "hình chữ nhật" in st["learner_text"]

        # 1c. Orphan point omitted cleanly without dropping required anchors or plane points
        nec = classify_point_necessity(fr, entry["plan_result"].best_plan.proof_graph)
        assert nec[orphan_lbl]["necessary"] is False
        assert nec[orphan_lbl]["role"] == "internal_computational_orphan"
        obj_ids = {o["id"] for o in sc["objects"]}
        assert orphan_lbl not in obj_ids
        assert sc["diagnostics"]["omitted_unnecessary_points"] == [orphan_lbl]

    # 1d. Generalized prime & axis point display names (no hardcoded Op/S_ax only)
    sc_cyl_ren = gcrpq_compiled_suite["CRPF_GEN_07_CYL_AXIAL_RENAMED"]["scene3d"]
    ip_obj = next(o for o in sc_cyl_ren["objects"] if o["id"] == "Ip")
    assert ip_obj["display_label"] == "I'"
    dummy_pg = gcrpq_compiled_suite["CPSEQ_CURVED_CYL_1"]["plan_result"].best_plan.proof_graph
    nm = learner_display_names(dummy_pg, reserved_points=("Kp", "Ip", "Op", "V_ax"))
    assert nm["Kp"] == "K'" and nm["Ip"] == "I'" and nm["Op"] == "O'" and nm["V_ax"] == "V"

    # 1e. Cone circumsphere perpendicular bisector witness
    for cone_cid in ("CPSEQ_CURVED_CONE_1", "CRPF_GEN_06_CONE_PAR_SEC_RENAMED"):
        sc_cone = gcrpq_compiled_suite[cone_cid]["scene3d"]
        bis_objs = [o for o in sc_cone["objects"] if isinstance(o.get("bisector_witness"), dict)]
        assert len(bis_objs) == 1
        assert bis_objs[0]["bisector_witness"]["exact_bisector_perp"] is True
        assert bis_objs[0]["bisector_witness"]["exact_equidistant"] is True
        assert any("trung trực" in st["learner_text"] for st in sc_cone["formation"]["steps"])

    # 1f. Dihedral interior foot M + two finite orthogonal rays on prism dihedral cases
    for dih_cid in ("S2_17_prism_eqtri23_dihedral_ApBC_ABC", "CRPF_GEN_10_PRISM_DIHEDRAL_RENAMED"):
        sc_dih = gcrpq_compiled_suite[dih_cid]["scene3d"]
        dih_segs = [o for o in sc_dih["objects"] if isinstance(o.get("dihedral_ray_witness"), dict)]
        assert len(dih_segs) == 2
        assert all(o["dihedral_ray_witness"]["edge_dot_zero"] and o["dihedral_ray_witness"]["half_plane_pos"] for o in dih_segs)
        assert any(o["id"].startswith("dih_mid_") for o in sc_dih["objects"])
        # First ⊥ ray is constructed before the angle step; second ⊥ ray is joined with the dihedral angle arc
        texts = [st["learner_text"] for st in sc_dih["formation"]["steps"]]
        angle_idx = next(i for i, t in enumerate(texts) if "∠" in t)
        assert sum("⊥" in t for t in texts[:angle_idx]) >= 1, texts
        assert "⊥" in texts[angle_idx], texts
        assert sum("⊥" in t for t in texts[: angle_idx + 1]) >= 2, texts

    # 1g. Multiplan skew plane with point ∈ line1 does not claim plane is parallel to both lines
    p07_bundle = gcrpq_compiled_suite["P75_07_skew_sq_pyr"]["bundle"]
    for pl_item in p07_bundle["plans"]:
        sc_p = pl_item["scene3d"]
        for st in sc_p["formation"]["steps"]:
            assert "song song với cả hai đường thẳng EG và" not in st["learner_text"]


def test_gcrpq_h2_three_level_copy_folding_and_visual_lifecycle(gcrpq_compiled_suite: dict[str, dict[str, Any]]) -> None:
    filler_phrases = ("làm yếu tố tựa", "phục vụ phép dựng tiếp theo", "Kết luận mục tiêu")
    for cid, entry in gcrpq_compiled_suite.items():
        sc = entry["scene3d"]
        steps = sc["formation"]["steps"]
        assert validate_construction_continuity(sc) == []
        for st in steps:
            lt = str(st.get("learner_text") or "")
            sub = str(st.get("pedagogical_subtitle") or "")
            assert not any(fp in lt for fp in filler_phrases), f"{cid} filler in {lt!r}"
            assert not any(fp in sub for fp in filler_phrases), f"{cid} filler in {sub!r}"
            assert st.get("pedagogical_category") in ("given", "derived", "constructed", "auxiliary")
            assert st.get("pedagogical_category") != "conclusion"
            if sub:
                assert sub != lt, f"{cid} duplicated subtitle"
        for o in sc["objects"]:
            if o.get("type") == "plane3":
                assert isinstance(o.get("coincides_with_solid_face"), bool), f"{cid} missing coincides_with_solid_face"
            assert isinstance(o.get("visibility_lifecycle"), dict)

    # Trailing MEASURE_GOAL folded onto witness step for witness-based problems; preserved on direct solid volume
    for witness_cid in ("P75_01_dpp_rect_pyr", "S2_17_prism_eqtri23_dihedral_ApBC_ABC", "CPSEQ_CURVED_CONE_1"):
        steps = gcrpq_compiled_suite[witness_cid]["scene3d"]["formation"]["steps"]
        assert any(bool(st.get("readout_ids")) and st.get("presentation_role") == "CONSTRUCTION" for st in steps)
        assert not (
            steps[-1].get("semantic_kind") == "FINAL_RESULT"
            and not [x for x in (steps[-1].get("created_ids") or ()) if not str(x).startswith("kq_")]
            and steps[-2].get("presentation_role") == "CONSTRUCTION"
            and steps[-2].get("pedagogical_category") != "given"
        )
    vol_steps = gcrpq_compiled_suite["P75_67_m0_cuboid_vol"]["scene3d"]["formation"]["steps"]
    assert "kq_goal" in (vol_steps[-1].get("readout_ids") or ())
    assert vol_steps[-1].get("pedagogical_category") == "given"
    assert len(vol_steps) == 3  # no empty formal height-projection step for right prism/cuboid

    # Multi-goal P75_47 populates goal_group_ids and keeps visible_ids monotone
    mg_sc = gcrpq_compiled_suite["P75_47_mg_rtri"]["scene3d"]
    assert any(len((o.get("visibility_lifecycle") or {}).get("goal_group_ids") or ()) >= 1 for o in mg_sc["objects"])


def test_gcrpq_h3_teacher_premise_isolation_vacl_and_editability(gcrpq_compiled_suite: dict[str, dict[str, Any]]) -> None:
    # 3a. Verify 5-way feedback dataset isolation + hard promotion block for GEOMETRY_MUTATED
    assert set(EDIT_SEMANTIC_CLASSES) == {
        "METHOD_EQUIVALENT_VALID",
        "REDUNDANT_OR_NON_MINIMAL_VALID",
        "GEOMETRICALLY_INVALID_REFUSED",
        "PREMISE_MUTATING_EXPLORATORY",
        "STUDENT_OR_UNAUTHORIZED_DENIED",
    }
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, future=True)
    with SessionLocal() as db:
        fb_mut = record_step_feedback_attempt(
            db,
            revision_id=f"rev-{uuid.uuid4().hex[:8]}",
            owner_scope="teacher:test",
            session_id="sess-mut-1",
            problem_group_key="pyr:test1",
            original_step="Dựng M là trung điểm SA",
            corrected_step="Dựng M chia SA theo tỉ số 1/3",
            original_intent={"op": "midpoint"},
            corrected_intent={"op": "divide_segment_ratio", "intent_signature": "ratio:1/3"},
            before_scene={"objects": []},
            dependency_context={"primary_target_id": "M"},
            registry_operations=["op.divide_segment_ratio"],
            validation_result={"passed": True, "valid": True, "exact_arithmetic": True, "continuity": {"passed": True}},
            execution_result={"status": "committed"},
            equivalence_info={"geometrically_equivalent": False, "change_classification": "GEOMETRY_MUTATED"},
        )
        assert fb_mut.user_acceptance_status == "EXPLORATORY_PREMISE_MUTATED"
        assert fb_mut.dataset_eligibility == "INELIGIBLE_PREMISE_MUTATED"

        with pytest.raises(ValueError, match="CANNOT_PROMOTE_PREMISE_MUTATING_EDIT"):
            approve_step_feedback(db, fb_mut.feedback_id, approved=True, promote_to_training=True)

        exploratory_ack = approve_step_feedback(db, fb_mut.feedback_id, approved=True, promote_to_training=False)
        assert exploratory_ack["user_acceptance_status"] == "EXPLORATORY_PREMISE_MUTATED"
        assert exploratory_ack["dataset_eligibility"] == "INELIGIBLE_PREMISE_MUTATED"

        # Valid equivalent edit CAN still be promoted cleanly
        fb_eq = record_step_feedback_attempt(
            db,
            revision_id=f"rev-{uuid.uuid4().hex[:8]}",
            owner_scope="teacher:test",
            session_id="sess-eq-1",
            problem_group_key="pyr:test2",
            original_step="Kẻ SH vuông góc (ABC)",
            corrected_step="Hạ SH vuông góc (ABC)",
            original_intent={"op": "project_point_to_plane"},
            corrected_intent={"op": "project_point_to_plane", "intent_signature": "proj:eq"},
            before_scene={"objects": []},
            dependency_context={"primary_target_id": "H"},
            registry_operations=["op.project_point_to_plane"],
            validation_result={"passed": True, "valid": True, "exact_arithmetic": True, "continuity": {"passed": True}},
            execution_result={"status": "committed"},
            equivalence_info={"geometrically_equivalent": True, "change_classification": "EQUIVALENT_GEOMETRY"},
        )
        assert fb_eq.user_acceptance_status == "GEOMETRY_VERIFIED"
        promoted = approve_step_feedback(db, fb_eq.feedback_id, approved=True, promote_to_training=True)
        assert promoted["dataset_eligibility"] == "ELIGIBLE"

        exported = export_step_feedback_dataset(db)
        all_exported = [item for split in exported["splits"].values() for item in split]
        assert len(all_exported) == 1 and all_exported[0]["feedback_id"] == fb_eq.feedback_id

    # 3b. Every entry in pending_premise_map (not just primary_target_id) is checked
    p01 = gcrpq_compiled_suite["P75_01_dpp_rect_pyr"]
    ctx = build_edit_context_from_plan_result(
        problem_id="P75_01_dpp_rect_pyr",
        problem_text=p01["frame"].problem_text,
        structural_family="pyramid",
        frame=p01["frame"],
        goal_specs=p01["goal_specs"],
        plan_result=p01["plan_result"],
    )
    # Inject synthetic non-primary pending premise in context copy and mutate it in after_scene
    sc_before = copy.deepcopy(ctx.scene3d)
    sc_after = copy.deepcopy(ctx.scene3d)
    mut_ctx = _dc_replace(ctx, pending_premise_map={"E": "p_e"})
    e_obj = next(o for o in sc_after["objects"] if o["id"] == "E")
    e_obj["xyz"] = ["99", "0", "0"]
    ok_pres, ok_goal, _note = _check_source_premises_and_goal_preserved(
        mut_ctx, sc_before, sc_after, primary_target_id="H_E_other"
    )
    assert ok_pres is False

    # 3c. Construction step absorbing folded readout_ids stays editable
    p01_steps = p01["scene3d"]["formation"]["steps"]
    folded_step = next(st for st in p01_steps if st.get("readout_ids") and st.get("presentation_role") == "CONSTRUCTION")
    ed_info = inspect_step_editability(ctx, folded_step["step_id"])
    assert ed_info.editable is True

    # 3d. Replay default & RBAC constants check
    router_src = (BACKEND_DIR / "app" / "simulation" / "step_edit_router.py").read_text(encoding="utf-8")
    assert 'meta.get("dataset_eligibility", "INELIGIBLE")' in router_src
    assert STUDENT_TRAINING_ALLOWED is False
    assert set(AUTHORIZED_TRAINING_ROLES) == {"admin", "teacher"}


def test_gcrpq_h4_runtime_validator_and_14_controlled_mutations(gcrpq_compiled_suite: dict[str, dict[str, Any]]) -> None:
    # All baseline compiled scenes pass all 11 invariants cleanly and rapidly (< 50 ms)
    for cid, entry in gcrpq_compiled_suite.items():
        val = validate_student_presentation_output(
            entry["scene3d"], entry["frame"], entry["plan_result"].best_plan.proof_graph
        )
        assert val["valid"] is True, f"{cid} validator failed: {val['issues']}"
        assert val["check_count"] == 19
        assert entry["scene3d"]["diagnostics"]["validator_overhead_ms"] < 50.0

    cyl = gcrpq_compiled_suite["CPSEQ_CURVED_CYL_1"]
    p01 = gcrpq_compiled_suite["P75_01_dpp_rect_pyr"]
    cone = gcrpq_compiled_suite["CPSEQ_CURVED_CONE_1"]
    dih = gcrpq_compiled_suite["S2_17_prism_eqtri23_dihedral_ApBC_ABC"]

    mutations: list[tuple[str, str, Any]] = []

    def _mut1():
        sc = copy.deepcopy(cyl["scene3d"])
        sc["length_unit"] = "a"
        return sc, cyl["frame"], cyl["plan_result"].best_plan.proof_graph

    def _mut2():
        sc = copy.deepcopy(cyl["scene3d"])
        sc["formation"]["steps"][0]["learner_text"] += " có bán kính 5a."
        return sc, cyl["frame"], cyl["plan_result"].best_plan.proof_graph

    def _mut3():
        sc = copy.deepcopy(cyl["scene3d"])
        d_pt = copy.deepcopy(next(o for o in sc["objects"] if o["type"] == "point3"))
        d_pt["id"] = "D"
        d_pt["display_label"] = "D"
        sc["objects"].append(d_pt)
        return sc, cyl["frame"], cyl["plan_result"].best_plan.proof_graph

    def _mut4():
        sc = copy.deepcopy(p01["scene3d"])
        pt = next(o for o in sc["objects"] if o["type"] == "point3")
        pt.pop("point_provenance", None)
        return sc, p01["frame"], p01["plan_result"].best_plan.proof_graph

    def _mut5():
        sc = copy.deepcopy(p01["scene3d"])
        sc["formation"]["steps"][-1]["visible_ids"] = sc["formation"]["steps"][0]["visible_ids"][:1]
        return sc, p01["frame"], p01["plan_result"].best_plan.proof_graph

    def _mut6():
        sc = copy.deepcopy(p01["scene3d"])
        sc["formation"]["steps"][-1]["learner_text"] = "Kết luận mục tiêu khoảng cách đã xác định."
        return sc, p01["frame"], p01["plan_result"].best_plan.proof_graph

    def _mut7():
        sc = copy.deepcopy(p01["scene3d"])
        sc["formation"]["steps"][1]["learner_text"] = "Dựng đoạn seg_K_E vuông góc với đáy."
        return sc, p01["frame"], p01["plan_result"].best_plan.proof_graph

    def _mut8():
        sc = copy.deepcopy(p01["scene3d"])
        prev_vis = list(sc["formation"]["steps"][-1]["visible_ids"])
        sc["formation"]["steps"].append({
            "step_index": len(sc["formation"]["steps"]),
            "step_id": "pstep_empty",
            "visible_ids": prev_vis,
            "created_ids": [],
            "highlighted_ids": [],
            "readout_ids": [],
            "learner_text": "Bước rỗng không có delta hình học.",
            "pedagogical_category": "derived",
        })
        return sc, p01["frame"], p01["plan_result"].best_plan.proof_graph

    def _mut9():
        sc = copy.deepcopy(p01["scene3d"])
        sc["formation"]["steps"][1]["learner_text"] += " làm yếu tố tựa để thực hiện bước sau."
        return sc, p01["frame"], p01["plan_result"].best_plan.proof_graph

    def _mut10():
        sc = copy.deepcopy(p01["scene3d"])
        sc["formation"]["steps"][1]["pedagogical_subtitle"] = sc["formation"]["steps"][1]["learner_text"]
        return sc, p01["frame"], p01["plan_result"].best_plan.proof_graph

    def _mut11():
        sc = copy.deepcopy(p01["scene3d"])
        prev = sc["formation"]["steps"][-1]
        sc["formation"]["steps"].append({
            "step_index": len(sc["formation"]["steps"]),
            "step_id": "pstep_redundant_tail",
            "visible_ids": list(prev["visible_ids"]),
            "created_ids": list(prev.get("readout_ids") or ("kq_goal",)),
            "readout_ids": list(prev.get("readout_ids") or ("kq_goal",)),
            "semantic_kind": "FINAL_RESULT",
            "presentation_role": "OBSERVATION",
            "pedagogical_category": "derived",
            "learner_text": "Quan sát lại kết quả mục tiêu vừa dựng.",
        })
        return sc, p01["frame"], p01["plan_result"].best_plan.proof_graph

    def _mut12():
        sc = copy.deepcopy(p01["scene3d"])
        pl = next(o for o in sc["objects"] if o["type"] == "plane3")
        pl.pop("coincides_with_solid_face", None)
        return sc, p01["frame"], p01["plan_result"].best_plan.proof_graph

    def _mut13():
        sc = copy.deepcopy(p01["scene3d"])
        sc["formation"]["steps"][-1]["learner_text"] += " Suy ra kết quả là 12a."
        return sc, p01["frame"], p01["plan_result"].best_plan.proof_graph

    def _mut14():
        sc = copy.deepcopy(cone["scene3d"])
        bw = next(o for o in sc["objects"] if isinstance(o.get("bisector_witness"), dict))
        bw["bisector_witness"]["exact_bisector_perp"] = False
        return sc, cone["frame"], cone["plan_result"].best_plan.proof_graph

    mutations = [
        ("mut01_unit_mismatch", "unit_fidelity", _mut1),
        ("mut02_phantom_a_prose", "unit_fidelity", _mut2),
        ("mut03_orphan_point_injected", "no_orphan_unexplained_points", _mut3),
        ("mut04_missing_provenance", "point_provenance_and_visibility", _mut4),
        ("mut05_non_monotonic_vis", "step_monotonicity_and_continuity", _mut5),
        ("mut06_banned_phrase", "no_banned_phrases_or_raw_ids", _mut6),
        ("mut07_raw_machine_id", "no_banned_phrases_or_raw_ids", _mut7),
        ("mut08_empty_delta", "non_empty_visual_delta_per_step", _mut8),
        ("mut09_purpose_filler", "sample_grade_three_level_copy", _mut9),
        ("mut10_duplicate_subtitle", "sample_grade_three_level_copy", _mut10),
        ("mut11_redundant_measure", "no_redundant_trailing_measure_step", _mut11),
        ("mut12_missing_plane_flag", "exact_plane_face_classification", _mut12),
        ("mut13_answer_leak", "student_zero_answer_leak", _mut13),
        ("mut14_corrupt_witness", "witness_geometric_soundness", _mut14),
    ]
    assert len(mutations) == 14
    detected = 0
    for mut_name, expected_check, fn in mutations:
        sc_m, fr_m, pg_m = fn()
        rep = validate_student_presentation_output(sc_m, fr_m, pg_m)
        assert rep["valid"] is False, f"{mut_name} escaped validator!"
        assert rep["checks"].get(expected_check) is False, f"{mut_name} did not trip {expected_check}: {rep['issues']}"
        detected += 1
    assert detected == 14


def test_gcrpq_h5_frozen_research_and_config_preservation() -> None:
    rel98_path = BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    rel98_bytes = rel98_path.read_bytes()
    assert hashlib.sha256(rel98_bytes).hexdigest() == FROZEN_REL98_SHA256
    assert str(json.loads(rel98_bytes.decode("utf-8")).get("weights_sha256")) == FROZEN_REL98_WEIGHTS_SHA256
    assert_cache_policy_at_least("176")
    assert P.DEFAULT_SEARCH_ENGINE == "optimized"
    assert P.DEFAULT_MODEL2_POLICY_PROFILE == "v5_shipped"
    assert DEFAULT_VACL_MODE == "off"
    assert resolve_vacl_mode(None) == "off"
    assert STUDENT_TRAINING_ALLOWED is False
    assert set(AUTHORIZED_TRAINING_ROLES) == {"admin", "teacher"}
