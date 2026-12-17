# -*- coding: utf-8 -*-
"""Educational Construction Quality, Step Editor RBAC & VACL Balanced Replay Qualification Tests (ECQCLQ)."""
from __future__ import annotations

from dataclasses import replace as _dc_replace
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]
REPO_ROOT = BACKEND_DIR.parent
SRFRA_TOOLS = REPO_ROOT / "backend" / "scripts" / "eval_tools" / "runs" / "scientific-research-freeze-reproducibility-audit" / "tools"
ECQ_TOOLS = REPO_ROOT / "backend" / "scripts" / "eval_tools" / "runs" / "educational-construction-quality-continual-learning-qualification" / "tools"
for _p in (str(BACKEND_DIR), str(SRFRA_TOOLS), str(ECQ_TOOLS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import srfra_common as SR  # noqa: E402
import ecq_common as ECQ  # noqa: E402
import ecq_rubric_and_cases as ER  # noqa: E402
from app import main as app_main  # noqa: E402
from app.simulation.construction import bridge as B, policy as P, presentation_adapter as PA  # noqa: E402
from app.simulation.construction.operators import GoalSpec  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.state import make_initial_search_state  # noqa: E402
from app.simulation.construction.vacl import DEFAULT_VACL_MODE, resolve_vacl_mode  # noqa: E402
from app.simulation.construction.vacl.curator import VACLCuratorStore  # noqa: E402
from app.simulation.construction.vacl.edit_bridge import (  # noqa: E402
    apply_verified_b7b_step_edit,
    build_edit_context_from_plan_result,
    inspect_step_editability,
)
from app.simulation.construction.vacl.orchestrator import VACLSchedulerPolicy  # noqa: E402
from app.simulation.construction.vacl.preference_bridge import (  # noqa: E402
    extract_98d_preference_samples,
    goal_aware_state_signature,
)
from app.simulation.construction.vacl.schema import (  # noqa: E402
    AUTHORIZED_TRAINING_ROLES,
    STUDENT_TRAINING_ALLOWED,
    issue_trusted_actor_context,
    source_actor_digest,
)
from app.simulation.construction.vacl.trainer import verify_rel98_trainer_parity  # noqa: E402
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry import exact as EX, metric as MET, section as SEC  # noqa: E402
from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity  # noqa: E402
from app.simulation.construction.educational_presentation import _analyze_polyhedron_topology  # noqa: E402
from tests.cache_policy import assert_cache_policy_at_least  # noqa: E402

REL98_PATH = BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH
FROZEN_REL98_SHA256 = "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580"


@pytest.fixture(scope="module")
def ecq_fixtures() -> dict[str, Any]:
    cases = {sp["case_id"]: sp for sp in ER.build_22_acceptance_cases()}
    planner = DynamicConstructionPlanner(mode="v2")
    gf = SR.guide_factory("unified_rel98_consolidated")
    bd = SearchBudget(
        max_plans=3,
        max_depth=8,
        max_expanded_states=250,
        max_candidate_operators=600,
        max_wall_clock_ms=2500.0,
        **P.SEARCH_ENGINES["optimized-s2-cpseq-stage-b-progress"],
    )

    def _compile(cid: str) -> dict[str, Any]:
        sp = cases[cid]
        pt = sp["problem_text"]
        if sp["kind"] == "typed_fact_next_v2":
            br = B.bridge_verified_facts_to_construction_input(case_id=cid, problem_text=pt, raw_facts_payload=sp["payload"])
            assert br.accepted and br.frame is not None
            fr, gs = br.frame, br.goal_specs
        else:
            fr, gs = sp["item"]["frame"], sp["item"]["goal_specs"]
        pr = planner.plan(frame=fr, goal_specs=gs, budget=bd, policy_guide=gf())
        assert pr.status == "GOAL_VERIFIED" and pr.best_plan is not None
        raw_b = PA.compile_multiplan_scene3d_bundle(fr, pr.plans)
        safe_b = PA.project_student_facing_construction_bundle(raw_b)
        ans = {k: str(v) for p in pr.plans for k, v in (p.answers or {}).items() if v is not None}
        aud = PA.validate_projected_student_bundle(safe_b, target_answers=ans, given_texts=(pt,))
        ctx = build_edit_context_from_plan_result(problem_id=cid, problem_text=pt, structural_family=sp["family_bucket"], frame=fr, goal_specs=gs, plan_result=pr)
        return {"frame": fr, "goals": gs, "plan": pr, "raw_scene": raw_b["plans"][0]["scene3d"], "scene": safe_b["plans"][0]["scene3d"], "aud": aud, "ctx": ctx}

    return {
        "pyr": _compile("P75_01_dpp_rect_pyr"),
        "skew_pyr": _compile("P75_07_skew_sq_pyr"),
        "cuboid": _compile("P75_67_m0_cuboid_vol"),
        "sec": _compile("P75_29_sec_cube_construct"),
        "cone": _compile("CGVIS_REF_C3_CONE_AXIAL_AND_VOL"),
        "cyl": _compile("CPSEQ_CURVED_CYL_1"),
        "sph": _compile("SEC_SPHERE_AT_DIST"),
        "missing_goal_case": cases["P10V-tetrahedron-midpoint_construction-6"],
    }


def test_ecq_progressive_solid_decomposition_planes_sections_and_wording(ecq_fixtures: dict[str, Any]):
    # Pyramid: progressive base -> height -> lateral -> close_solid, zero premature solid
    pyr_steps = ecq_fixtures["pyr"]["scene"]["formation"]["steps"]
    assert "solid_main" not in (pyr_steps[0].get("visible_ids") or ())
    assert "CONSTRUCT_BASE" in (pyr_steps[0].get("formation_roles") or ())
    assert any("CONSTRUCT_HEIGHT" in (s.get("formation_roles") or ()) for s in pyr_steps)
    assert any("CLOSE_SOLID" in (s.get("formation_roles") or ()) for s in pyr_steps)
    assert pyr_steps[-1].get("presentation_role") == "OBSERVATION" or bool(pyr_steps[-1].get("readout_ids"))

    # Oblique pyramid (apex not perpendicular over any base vertex): strict chart_metric guard yields perp_foot_index=None
    eye_m = MET.Metric(g=((Fraction(1, 1), Fraction(0, 1), Fraction(0, 1)), (Fraction(0, 1), Fraction(1, 1), Fraction(0, 1)), (Fraction(0, 1), Fraction(0, 1), Fraction(1, 1))))
    with MET.using(eye_m):
        oblique_poly = SEC.Polyhedron(
            vertices=(
                EX.Vec3(Fraction(0), Fraction(0), Fraction(0)),
                EX.Vec3(Fraction(4), Fraction(0), Fraction(0)),
                EX.Vec3(Fraction(4), Fraction(4), Fraction(0)),
                EX.Vec3(Fraction(0), Fraction(4), Fraction(0)),
                EX.Vec3(Fraction(1), Fraction(2), Fraction(5)),
            ),
            faces=((0, 3, 2, 1), (4, 0, 1), (4, 1, 2), (4, 2, 3), (4, 3, 0)),
        )
        pts_c = {k: v for k, v in zip(("A", "B", "C", "D", "S"), oblique_poly.vertices)}
        fr_ob = _dc_replace(ecq_fixtures["pyr"]["frame"], chart_metric=eye_m)
        topo_ob = _analyze_polyhedron_topology(oblique_poly, fr_ob, pts_c, {"A": "A", "B": "B", "C": "C", "D": "D", "S": "S"})
        assert topo_ob is not None and topo_ob["kind"] == "pyramid" and topo_ob["perp_foot_index"] is None

    # Prism/Cuboid: progressive bottom -> lateral -> top -> close_solid
    cub_steps = ecq_fixtures["cuboid"]["scene"]["formation"]["steps"]
    assert "solid_main" not in (cub_steps[0].get("visible_ids") or ())
    assert any("CONSTRUCT_TRANSLATED_FACE" in (s.get("formation_roles") or ()) for s in cub_steps)

    # Cone: explicit source plane (Q) visible & labeled cleanly, zero csolid_main leak
    cone_sc = ecq_fixtures["cone"]["scene"]
    assert "csolid_main" not in (cone_sc["formation"]["steps"][0].get("visible_ids") or ())
    cone_objs = {o["id"]: o for o in cone_sc["objects"]}
    assert "pl_Q" in cone_objs and cone_objs["pl_Q"]["origin"] == "given"
    assert cone_objs["pl_Q"]["display_label"] == "(Q)"

    # Cylinder & Sphere: clean Vietnamese display names, L0-L4 strict pass, zero leaks
    for key in ("pyr", "cuboid", "sec", "cone", "cyl", "sph"):
        item = ecq_fixtures[key]
        assert item["aud"]["valid"] is True
        assert validate_construction_continuity(item["raw_scene"]) == []
        vr = verify_full_proof_and_scene(item["plan"].best_plan.proof_graph, item["frame"].chart_metric, scene3d=item["raw_scene"], strict_node_replay=True)
        assert vr.passed is True
        for st in item["scene"]["formation"]["steps"]:
            txt = str(st.get("learner_text") or "")
            assert "Khởi tạo hình ban đầu từ giả thiết của đề bài." not in txt
            for bad in ("circ_sec", "csolid_main", "solid_main", "sph_main", "S_ax", "Op"):
                assert bad not in txt

    # Polyhedron section: progressive geometry_progress closed=False -> closed=True
    sec_gps = [g for st in ecq_fixtures["sec"]["scene"]["formation"]["steps"] for g in (st.get("geometry_progress") or []) if isinstance(g, dict)]
    assert any(g.get("closed") is False for g in sec_gps) and any(g.get("closed") is True for g in sec_gps)

    # F1 resolution + honest MISSING_GOAL boundary preserved for truly goal-less construct_object payloads
    mg = ecq_fixtures["missing_goal_case"]
    br_resolved = B.bridge_verified_facts_to_construction_input(case_id=mg["case_id"], problem_text=mg["problem_text"], raw_facts_payload=mg["payload"])
    assert br_resolved.accepted and any(g.goal_kind == "construct_point" for g in br_resolved.goal_specs)
    no_goal_payload = {
        "schema_version": "typed-fact-next/2",
        "problem_text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với (ABCD) và SA = 2a.",
        "solids": [{"solid_id": "s1", "solid_type": "pyramid", "notation": "S.ABCD", "quote": "Cho hình chóp S.ABCD"}],
        "premises": [
            {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C", "D"], "side": "2a"}, "quote": "đáy ABCD là hình vuông cạnh 2a", "solid_id": "s1"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C", "D"]}, "quote": "SA vuông góc với (ABCD)", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "2a"}, "quote": "SA = 2a", "solid_id": "s1"},
        ],
        "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình chóp S.ABCD"}],
        "math_goals": [],
    }
    br_mg = B.bridge_verified_facts_to_construction_input(case_id="neg_solid_only_no_goal", problem_text=no_goal_payload["problem_text"], raw_facts_payload=no_goal_payload)
    assert not br_mg.accepted and br_mg.source_gate_code == "MISSING_GOAL"


def test_ecq_hard_teacher_admin_rbac_and_goal_aware_state_sig(tmp_path: Path, ecq_fixtures: dict[str, Any]):
    assert AUTHORIZED_TRAINING_ROLES == frozenset({"teacher", "admin"})
    assert STUDENT_TRAINING_ALLOWED is False

    ctx = ecq_fixtures["pyr"]["ctx"]
    steps = ctx.scene3d["formation"]["steps"]
    ed_sid = next(str(s["step_id"]) for s in steps if inspect_step_editability(ctx, str(s["step_id"])).editable)

    # Student attempts blocked (both direct and proposal mode)
    for sp_mode in (False, True):
        r = apply_verified_b7b_step_edit(ctx, step_id=ed_sid, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role="student", actor_id="s1", revision_id="rev-1", training_permission=True, student_proposal_mode=sp_mode)
        assert r.student_proposal is None and r.verified_record.diagnostic_code == "STUDENT_TRAINING_DISABLED" and not r.eligibility_receipt.eligible

    # Forged payload, unauthorized role, missing/tampered/expired/mismatched TrustedActorContext
    for role in ("guest", "automated_fixture"):
        r = apply_verified_b7b_step_edit(ctx, step_id=ed_sid, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role=role, actor_id="g1", revision_id="rev-1", training_permission=True)
        assert r.verified_record.diagnostic_code == "UNAUTHORIZED_ROLE"
    r_esc = apply_verified_b7b_step_edit(ctx, step_id=ed_sid, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role="student", actor_id="s1", revision_id="rev-1", training_permission=True, client_payload={"is_admin": True})
    assert r_esc.verified_record.diagnostic_code == "FORGED_ROLE_CLAIM"
    r_miss = apply_verified_b7b_step_edit(ctx, step_id=ed_sid, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role="teacher", actor_id="t1", revision_id="rev-1", training_permission=True, auth_context=None, require_auth_context=True)
    assert r_miss.verified_record.diagnostic_code == "MISSING_AUTH_CONTEXT"
    t_tok = issue_trusted_actor_context("teacher", "t1")
    r_tamper = apply_verified_b7b_step_edit(ctx, step_id=ed_sid, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role="admin", actor_id="t1", revision_id="rev-1", training_permission=True, auth_context=_dc_replace(t_tok, actor_role="admin"), require_auth_context=True)
    assert r_tamper.verified_record.diagnostic_code == "FORGED_ROLE_CLAIM"
    r_exp = apply_verified_b7b_step_edit(ctx, step_id=ed_sid, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role="teacher", actor_id="t1", revision_id="rev-1", training_permission=True, auth_context=issue_trusted_actor_context("teacher", "t1", ttl_seconds=-5), require_auth_context=True)
    assert r_exp.verified_record.diagnostic_code == "EXPIRED_CREDENTIALS"
    r_mis = apply_verified_b7b_step_edit(ctx, step_id=ed_sid, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role="teacher", actor_id="t2", revision_id="rev-1", training_permission=True, auth_context=t_tok, require_auth_context=True)
    assert r_mis.verified_record.diagnostic_code == "ACCOUNT_MISMATCH"

    # Curator & PreferenceBridge direct defense-in-depth against student event
    r_stu = apply_verified_b7b_step_edit(ctx, step_id=ed_sid, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role="student", actor_id="s1", revision_id="rev-1", training_permission=True)
    fake_raw = _dc_replace(r_stu.raw_event, actor_role="student", actor_digest=source_actor_digest("student", "s1"))
    assert extract_98d_preference_samples(ctx, _dc_replace(r_stu, raw_event=fake_raw))["excluded_reason"] == "STUDENT_TRAINING_DISABLED"
    cur = VACLCuratorStore(tmp_path / "rbac.sqlite3")
    ing = cur.ingest_feedback_and_samples(raw_event=fake_raw, verified_record=r_stu.verified_record, eligibility_receipt=r_stu.eligibility_receipt, preference_samples=[], problem_text=ctx.problem_text)
    assert not ing["accepted"] and ing["reason"] == "STUDENT_TRAINING_DISABLED"

    # Admin undergoes full exact math verification (no bypass)
    a_tok = issue_trusted_actor_context("admin", "adm1")
    a_ok = apply_verified_b7b_step_edit(ctx, step_id=ed_sid, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role="admin", actor_id="adm1", revision_id="rev-1", training_permission=True, method_cost_comparison="strict_better", auth_context=a_tok, require_auth_context=True)
    assert a_ok.verified_record.classification == "VERIFIED_CORRECTION" and a_ok.eligibility_receipt.eligible and a_ok.eligibility_receipt.preference_training_eligible
    a_bad = apply_verified_b7b_step_edit(ctx, step_id=ed_sid, edited_instruction="Xác định trung điểm I của EF", actor_role="admin", actor_id="adm1", revision_id="rev-1", training_permission=True, auth_context=a_tok, require_auth_context=True)
    assert a_bad.verified_record.classification == "VERIFIED_INVALID" and not a_bad.verified_record.l0_l4_passed
    assert a_bad.eligibility_receipt.eligible is False
    assert a_bad.eligibility_receipt.preference_training_eligible is False
    assert a_bad.eligibility_receipt.negative_validation_eligible is True
    assert a_bad.eligibility_receipt.diagnostic_storage_eligible is True
    assert a_bad.eligibility_receipt.eligibility_status == "DIAGNOSTIC_AND_NEGATIVE_VALIDATION_ONLY"

    # Goal-aware state_sig prevents cross-goal collision on identical frames
    st0 = make_initial_search_state(ecq_fixtures["pyr"]["frame"])
    s1 = goal_aware_state_signature(st0, ecq_fixtures["pyr"]["goals"])
    s2 = goal_aware_state_signature(st0, (GoalSpec(goal_kind="angle_line_plane", operands={"line": "KF", "plane": "(EFGH)"}),))
    assert s1 != s2


def test_ecq_balanced_replay_parity_and_production_defaults_preserved():
    if ECQ.AMOCL_DATASET_PATH.is_file():
        parity = verify_rel98_trainer_parity(ECQ.AMOCL_DATASET_PATH, REL98_PATH)
        assert parity["parity_verified"] is True and parity["max_abs_weight_diff"] <= 1e-12

    pol = VACLSchedulerPolicy(policy_id="chk", policy_role="TEST_QUALIFICATION_POLICY", min_unique_groups=3, min_distinct_families=2, min_novel_groups_since_last_train=2, cooldown_seconds=5.0)
    assert pol.max_replay_groups is None and pol.preserve_rel98_replay_balance is True

    assert DEFAULT_VACL_MODE == "off"
    assert resolve_vacl_mode(None) == "off"
    assert_cache_policy_at_least("176")
    assert P.DEFAULT_SEARCH_ENGINE == "optimized"
    assert P.DEFAULT_MODEL2_POLICY_PROFILE == "v5_shipped"
    assert P.operator_contract_hash_v2() == "be5d09cbf387319c"
    assert hashlib.sha256(REL98_PATH.read_bytes()).hexdigest() == FROZEN_REL98_SHA256
