# -*- coding: utf-8 -*-
"""Campaign GACLQ Stage-A §11 Teacher/Admin Feedback Verification & §12-§13 Continual Learning Qualification Tests.

All verification executes strictly inside isolated pytest `tmp_path` SQLite databases and directories
with zero network/LLM calls (`ALLOW_LIVE_AI=0`) and zero mutation to frozen `Rel98` or repo/storage databases.
"""
from __future__ import annotations

from dataclasses import asdict, replace as _dc_replace
import hashlib
import json
import os
from pathlib import Path
import sys
from typing import Any

from fastapi import HTTPException
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

os.environ.setdefault("ALLOW_LIVE_AI", "0")
os.environ.setdefault("ALGOSIM_DISABLE_DOTENV", "1")

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
for _p in (str(BACKEND_DIR), str(BACKEND_DIR / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from scripts.eval_tools import benchmark_workloads as SR  # noqa: E402
from step_edit_auth_helper import step_editor_auth_headers  # noqa: E402
from app import main as app_main  # noqa: E402
from app.persistence.db import Base  # noqa: E402
from app.simulation import step_edit_router  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.vacl import DEFAULT_VACL_MODE, resolve_vacl_mode  # noqa: E402
from app.simulation.construction.vacl.curator import VACLCuratorStore  # noqa: E402
from app.simulation.construction.vacl.edit_bridge import (  # noqa: E402
    apply_verified_b7b_step_edit,
    build_edit_context_from_plan_result,
    inspect_step_editability,
)
from app.simulation.construction.vacl.evaluator import (  # noqa: E402
    PreregisteredEvaluationPolicy,
    _verified_compact_box_premises,
    evaluate_champion_vs_challenger,
)
from app.simulation.construction.vacl.orchestrator import (  # noqa: E402
    PROPOSED_PRODUCTION_POLICY,
    TEST_SCHEDULER_POLICY,
    AutonomousTrainingOrchestrator,
)
from app.simulation.construction.vacl.preference_bridge import extract_98d_preference_samples  # noqa: E402
from app.simulation.construction.vacl.registry import IsolatedModelRegistry  # noqa: E402
from app.simulation.construction.vacl.schema import (  # noqa: E402
    AUTHORIZED_TRAINING_ROLES,
    STUDENT_TRAINING_ALLOWED,
    PreferenceSampleRecord,
    canonical_sha256,
    issue_trusted_actor_context,
    source_actor_digest,
    strip_disallowed_pii_metadata,
)
from app.simulation.construction.vacl.trainer import train_continual_rel98_candidate  # noqa: E402
from app.simulation.geometry_functions import feedback_dataset as FD, step_editor as SE  # noqa: E402
from tests.cache_policy import assert_cache_policy_at_least  # noqa: E402

REL98_PATH = BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH
FROZEN_REL98_FILE_SHA256 = "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580"
FROZEN_REL98_WEIGHTS_SHA256 = "3417fb2678a680d945e5b121e6b9a0455e6a63832c73aaff55b46b8d2a4b6bca"


def test_h6_checks_compact_fixture_dimensions_against_their_exact_edge_bindings() -> None:
    from build_agci_benchmark_corpus import _rect_prism, hydrate_agci_spec
    from app.simulation.construction.presentation_adapter import _build_answer_leak_scanner

    spec = _rect_prism(
        "test-box", "test", 7, 11, 13, 0, 0, [], "test",
        problem_text_vi="Hình hộp chữ nhật PQRS.P'Q'R'S' (7a, 11a, 13a); tính khoảng cách hai đáy.",
    )
    item = hydrate_agci_spec(spec)
    frame = item["frame"]
    premises = _verified_compact_box_premises(item, frame)
    assert ("QR", "base_edge", "11a") in premises
    assert ("QQ'", "lateral_edge", "13a") in premises
    assert not _verified_compact_box_premises(
        item, _dc_replace(frame, problem_text=frame.problem_text.replace("7a, 11a", "11a, 7a"))
    )

    scan = _build_answer_leak_scanner(("11a", "13a"), (frame.problem_text,), bound_edges=premises)["scan_text"]
    violations: list[str] = []
    scan("base", "Dựng hình chữ nhật PQRS với QR = 11a.", out_issues=violations)
    scan("height", "Dựng cạnh bên (vuông góc với đáy, QQ' = 13a).", out_issues=violations)
    assert not violations
    scan("other edge", "PQ = 11a.", out_issues=violations)
    scan("goal", "QR = 11a.", is_final_or_goal_step=True, out_issues=violations)
    scan("unlabelled edge", "Dựng cạnh đáy bằng 13a.", out_issues=violations)
    scan("wrong role", "Dựng cạnh đáy QQ' = 13a.", out_issues=violations)
    assert len(violations) == 4


def _editable_step_ids(ctx: Any) -> list[str]:
    steps = (ctx.scene3d.get("formation") or {}).get("steps") or []
    return [
        str(st.get("step_id") or "")
        for st in steps
        if inspect_step_editability(ctx, str(st.get("step_id") or "")).editable
    ]


def _editable_step_for_target(ctx: Any, target_prefix: str, fallback_idx: int = 0) -> str:
    steps = (ctx.scene3d.get("formation") or {}).get("steps") or []
    for st in steps:
        sid = str(st.get("step_id") or "")
        info = inspect_step_editability(ctx, sid)
        if info.editable and any(t == target_prefix or t.startswith(f"{target_prefix}_") for t in info.target_ids):
            return sid
    eds = _editable_step_ids(ctx)
    assert eds, f"No editable steps found in {ctx.problem_id}"
    return eds[min(fallback_idx, len(eds) - 1)]


@pytest.fixture(scope="module")
def gaclq_vacl_fixtures() -> dict[str, Any]:
    pools = SR.load_regression_pools()
    dev_by = {str(x["case_id"]): x for x in pools["development_185"]}
    pl = DynamicConstructionPlanner(mode="v2")
    bd = SearchBudget(
        max_plans=3,
        max_depth=8,
        max_expanded_states=250,
        max_candidate_operators=600,
        max_wall_clock_ms=2500.0,
        **P.SEARCH_ENGINES["optimized-s2-cpseq-stage-b-progress"],
    )
    gf = SR.guide_factory("unified_rel98_consolidated")

    def _mk(cid: str, fam: str) -> tuple[dict[str, Any], Any, Any]:
        it = dev_by[cid]
        res = pl.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=bd, policy_guide=gf())
        assert res.status == "GOAL_VERIFIED" and res.best_plan is not None
        ctx = build_edit_context_from_plan_result(
            problem_id=cid,
            problem_text=str(it["problem_text"]),
            structural_family=fam,
            frame=it["frame"],
            goal_specs=it["goal_specs"],
            plan_result=res,
        )
        return it, res, ctx

    _, _, ctx01 = _mk("P75_01_dpp_rect_pyr", "Prospective_75")
    _, _, ctx23 = _mk("P75_23_int_mid_sq", "Prospective_75")
    it42, res42, _ctx42_best = _mk("P75_42_sph_rtri_r", "Prospective_75")
    # The best plan takes the on-axis midpoint of KG as the centre (no mediator plane); the mediator-plane phrasing
    # case is exercised on the first alternative plan that still builds (α).
    bis42 = next(p for p in res42.plans if any(n.producing_operation_id == "op.plane_through_point_perp_line" for n in p.proof_graph.nodes))
    ctx42 = build_edit_context_from_plan_result(
        problem_id="P75_42_sph_rtri_r",
        problem_text=str(it42["problem_text"]),
        structural_family="Prospective_75",
        frame=it42["frame"],
        goal_specs=it42["goal_specs"],
        plan_result=_dc_replace(res42, plans=(bis42, *(p for p in res42.plans if p is not bis42))),
    )
    _, _, ctx43 = _mk("P75_43_sph_regtri_area", "Prospective_75")
    _, _, ctx44 = _mk("P75_44_sph_sq_vol", "Prospective_75")
    _, _, ctx46 = _mk("P75_46_mg_cuboid", "Prospective_75")
    _, _, ctx57 = _mk("P75_57_deep_ratio_dpl", "Prospective_75")
    _, _, ctx60 = _mk("P75_60_deep_centroid_ang", "Prospective_75")
    _, _, ctx_s2_04 = _mk("S2_04_righttri34_12_dist_A_SBC", "S2_48")
    _, _, ctx_s2_32 = _mk("S2_32_righttri34_12_multigoal_dist_dihedral", "S2_48")

    return {
        "holdout150_sample": list(pools["Holdout150"])[:6],
        "fresh64_sample": list(pools["Fresh64"])[:6],
        "ctx01": ctx01,
        "ctx23": ctx23,
        "ctx42": ctx42,
        "ctx43": ctx43,
        "ctx44": ctx44,
        "ctx46": ctx46,
        "ctx57": ctx57,
        "ctx60": ctx60,
        "ctx_s2_04": ctx_s2_04,
        "ctx_s2_32": ctx_s2_32,
    }


def test_gaclq_s11_five_edit_categories_end_to_end(tmp_path: Path, gaclq_vacl_fixtures: dict[str, Any]) -> None:
    """Verify full §11 chain and explicitly distinguish all 5 minimum edit categories (a)-(e)."""
    ctx01 = gaclq_vacl_fixtures["ctx01"]
    ctx23 = gaclq_vacl_fixtures["ctx23"]
    ctx42 = gaclq_vacl_fixtures["ctx42"]
    ctx43 = gaclq_vacl_fixtures["ctx43"]
    ctx44 = gaclq_vacl_fixtures["ctx44"]
    ctx46 = gaclq_vacl_fixtures["ctx46"]
    ctx57 = gaclq_vacl_fixtures["ctx57"]
    ctx_s2_32 = gaclq_vacl_fixtures["ctx_s2_32"]

    # ------------------------------------------------------------------
    # Category (a): Phrasing / wording-only edits (scalar, multi-goal angle+dist, intersection line, bisector plane)
    # Must NEVER be mechanically turned into Model 2 preference-training pairs!
    # ------------------------------------------------------------------
    _bis42 = next(o["id"] for o in ctx42.scene3d["objects"] if str(o["id"]).startswith("bis_"))
    _bisector_step_42 = _editable_step_for_target(ctx42, _bis42)
    assert _bis42 in inspect_step_editability(ctx42, _bisector_step_42).target_ids
    _bis42_edge = "".join(_bis42.split("_")[1:3])
    phrasing_cases = [
        (ctx01, _editable_step_ids(ctx01)[0], "Hạ hình chiếu vuông góc I của E lên (KFG)"),
        (ctx_s2_32, _editable_step_ids(ctx_s2_32)[0], "Hạ hình chiếu vuông góc H của A lên (SBC)"),
        (ctx23, _editable_step_ids(ctx23)[0], "Gọi I là trung điểm của đoạn thẳng TG"),
    ]
    # Mediator plane phrasing edit on a real axis-intersection plan: after retiring the standalone
    # `sphere_foundation_great_circle` renderer helper, downstream recomputation succeeds cleanly as a
    # phrasing-only equivalent alternative and MUST still never enter Model 2 preference training.
    out_bis = apply_verified_b7b_step_edit(
        ctx42,
        step_id=_bisector_step_42,
        edited_instruction=f"Dựng mặt phẳng trung trực (α) của đoạn thẳng {_bis42_edge}",
        actor_role="teacher",
        actor_id="teacher_cat_a",
        revision_id="rev-1",
        training_permission=True,
        method_cost_comparison=None,
    )
    assert out_bis.verified_record.l0_l4_passed is True
    assert out_bis.verified_record.downstream_verified is True
    assert out_bis.verified_record.classification == "VERIFIED_EQUIVALENT_ALTERNATIVE"
    assert out_bis.verified_record.diagnostic_code == "PHRASING_ONLY_EQUIVALENT"
    assert out_bis.eligibility_receipt.eligible is False
    assert extract_98d_preference_samples(ctx42, out_bis)["preference_samples"] == []
    for ctx_p, sid_p, instr_p in phrasing_cases:
        out_a = apply_verified_b7b_step_edit(
            ctx_p,
            step_id=sid_p,
            edited_instruction=instr_p,
            actor_role="teacher",
            actor_id="teacher_cat_a",
            revision_id="rev-1",
            training_permission=True,
            method_cost_comparison=None,
        )
        assert out_a.verified_record.l0_l4_passed is True
        assert out_a.verified_record.source_premises_preserved is True
        assert out_a.verified_record.original_goal_preserved is True
        assert out_a.verified_record.downstream_verified is True
        assert out_a.verified_record.method_equivalent is True
        assert out_a.verified_record.classification == "VERIFIED_EQUIVALENT_ALTERNATIVE"
        assert out_a.verified_record.failure_attribution == "PRESENTATION"
        assert out_a.verified_record.diagnostic_code == "PHRASING_ONLY_EQUIVALENT"
        assert out_a.eligibility_receipt.eligible is False
        assert out_a.eligibility_receipt.preference_training_eligible is False
        assert out_a.eligibility_receipt.exclusion_reason == "PHRASING_ONLY_NOT_MODEL2_PREFERENCE"
        ext_a = extract_98d_preference_samples(ctx_p, out_a)
        assert ext_a["preference_samples"] == []

        # HTTP Step Editor semantic classifier parity: angle & line goals must NOT false-positive as PREMISE_MUTATING_EXPLORATORY
        sem_cls, acc_status, ds_elig = FD.classify_edit_semantic_class(
            validation_result=(out_a.edit_result or {}).get("validation_result"),
            execution_result=out_a.edit_result,
        )
        assert sem_cls == "METHOD_EQUIVALENT_VALID"
        assert acc_status == "GEOMETRY_VERIFIED"
        assert ds_elig == "INELIGIBLE"

    # ------------------------------------------------------------------
    # Category (b): Method-equivalent construction edit (distinct operator/dependency path, identical target geometry)
    # ------------------------------------------------------------------
    sid01 = _editable_step_ids(ctx01)[0]
    out_b = apply_verified_b7b_step_edit(
        ctx01,
        step_id=sid01,
        edited_instruction="Hạ hình chiếu vuông góc I của E lên đường thẳng KF",
        actor_role="teacher",
        actor_id="teacher_cat_b",
        revision_id="rev-1",
        training_permission=True,
        method_cost_comparison=None,
    )
    assert out_b.verified_record.l0_l4_passed is True
    assert out_b.verified_record.source_premises_preserved is True
    assert out_b.verified_record.original_goal_preserved is True
    assert out_b.verified_record.downstream_verified is True
    assert out_b.verified_record.method_equivalent is True
    assert out_b.verified_record.classification == "VERIFIED_EQUIVALENT_ALTERNATIVE"
    assert out_b.verified_record.failure_attribution == "MODEL2"
    assert out_b.verified_record.diagnostic_code == "EQUIVALENT_CONSTRUCTION_METHOD"
    assert "line_K_F" in ((out_b.edit_result or {}).get("dependency_summary") or {}).get("created_ids", [])
    assert out_b.eligibility_receipt.eligible is True
    assert out_b.eligibility_receipt.manual_admin_approval_required is False
    assert out_b.eligibility_receipt.preference_training_eligible is False
    ext_b = extract_98d_preference_samples(ctx01, out_b)
    assert ext_b["preference_samples"] == []
    assert ext_b["excluded_reason"] in ("NOT_ELIGIBLE", "EQUIVALENT_ALTERNATIVE_NO_FORCED_PREFERENCE")

    # ------------------------------------------------------------------
    # Category (c): Alternative construction plan / corrective action proposal
    # ------------------------------------------------------------------
    # (c1) Unforced (`method_cost_comparison=None`) alternative auxiliary step edit changing intermediate helper geometry while preserving premises & exact goal
    out_wrong_centre = apply_verified_b7b_step_edit(
        ctx44, step_id=_editable_step_ids(ctx44)[0], edited_instruction="Xác định trung điểm O của PQ", actor_role="teacher",
        actor_id="teacher_cat_c1", revision_id="rev-1", training_permission=True)
    assert out_wrong_centre.verified_record.diagnostic_code == "DOWNSTREAM_CIRCUMSCRIBED_SPHERE_BROKEN"
    assert out_wrong_centre.eligibility_receipt.preference_training_eligible is False
    out_c_unforced = apply_verified_b7b_step_edit(
        ctx43,
        step_id=_editable_step_for_target(ctx43, "M_M'_M"),
        edited_instruction="Lấy H là trung điểm của đoạn NN'",
        actor_role="teacher",
        actor_id="teacher_cat_c1",
        revision_id="rev-1",
        training_permission=True,
        method_cost_comparison=None,
    )
    assert out_c_unforced.verified_record.l0_l4_passed is True
    assert out_c_unforced.verified_record.source_premises_preserved is True
    assert out_c_unforced.verified_record.original_goal_preserved is True
    assert out_c_unforced.verified_record.downstream_verified is True
    assert out_c_unforced.verified_record.method_equivalent is False
    assert out_c_unforced.verified_record.classification == "VERIFIED_CORRECTION"
    assert out_c_unforced.verified_record.failure_attribution == "MODEL2"
    assert out_c_unforced.verified_record.diagnostic_code == "VERIFIED_CORRECTIVE_EDIT"
    assert out_c_unforced.eligibility_receipt.eligible is True
    assert out_c_unforced.eligibility_receipt.preference_training_eligible is True
    assert out_c_unforced.eligibility_receipt.manual_admin_approval_required is False

    # (c2) Multi-candidate counterfactual search rollout verification producing 98D preference pairs
    sid46 = _editable_step_for_target(ctx46, "H_M")
    out_c_pref = apply_verified_b7b_step_edit(
        ctx46,
        step_id=sid46,
        edited_instruction="Hạ hình chiếu vuông góc H của M lên (M'NQ)",
        actor_role="teacher",
        actor_id="teacher_cat_c2",
        revision_id="rev-1",
        training_permission=True,
        method_cost_comparison="strict_better",
    )
    ext_c = extract_98d_preference_samples(ctx46, out_c_pref)
    assert ext_c["state_recovered"] is True
    assert len(ext_c["preference_samples"]) >= 2
    for ps in ext_c["preference_samples"]:
        assert len(ps.preferred_features_98) == 98
        assert len(ps.comparison_features_98) == 98

    # ------------------------------------------------------------------
    # Category (d): Mathematically invalid edit (rejected fail-closed; NEVER overwrites canonical model even from Teacher or Admin)
    # ------------------------------------------------------------------
    orig_scene_sha = canonical_sha256(ctx01.scene3d)
    for role_d in ("teacher", "admin"):
        tok_d = issue_trusted_actor_context(role_d, f"{role_d}_cat_d")
        out_d = apply_verified_b7b_step_edit(
            ctx01,
            step_id=sid01,
            edited_instruction="Xác định trung điểm I của EF",
            actor_role=role_d,
            actor_id=f"{role_d}_cat_d",
            revision_id="rev-1",
            training_permission=True,
            auth_context=tok_d,
            require_auth_context=True,
        )
        assert out_d.verified_record.classification == "VERIFIED_INVALID"
        assert out_d.verified_record.failure_attribution == "KERNEL_VERIFIER"
        assert out_d.verified_record.l0_l4_passed is False
        assert out_d.rebuilt_scene3d is None
        assert canonical_sha256(ctx01.scene3d) == orig_scene_sha
        assert out_d.eligibility_receipt.eligible is False
        assert out_d.eligibility_receipt.preference_training_eligible is False
        assert out_d.eligibility_receipt.negative_validation_eligible is True
        assert out_d.eligibility_receipt.eligibility_status == "DIAGNOSTIC_AND_NEGATIVE_VALIDATION_ONLY"
        ext_d = extract_98d_preference_samples(ctx01, out_d)
        assert ext_d["preference_samples"] == []
        assert len(ext_d["negative_fixtures"]) == 1

    # ------------------------------------------------------------------
    # Category (e): Premise-mutating exploratory edit (`PREMISE_MUTATING_EXPLORATORY` -> isolated `INELIGIBLE_PREMISE_MUTATED`)
    # ------------------------------------------------------------------
    sid57 = _editable_step_ids(ctx57)[0]
    out_e = apply_verified_b7b_step_edit(
        ctx57,
        step_id=sid57,
        edited_instruction="Xác định trung điểm I của TM",
        actor_role="teacher",
        actor_id="teacher_cat_e",
        revision_id="rev-1",
        training_permission=True,
    )
    assert out_e.verified_record.source_premises_preserved is False
    assert out_e.verified_record.classification == "GEOMETRY_MUTATED"
    assert out_e.verified_record.diagnostic_code == "EXPLORATORY_PREMISE_OR_GOAL_MUTATION"
    assert out_e.eligibility_receipt.eligible is False
    assert out_e.eligibility_receipt.preference_training_eligible is False
    assert out_e.eligibility_receipt.eligibility_status == "INELIGIBLE"
    assert extract_98d_preference_samples(ctx57, out_e)["preference_samples"] == []

    # Verify HTTP feedback_dataset SQLite persistence isolates PREMISE_MUTATING_EXPLORATORY -> INELIGIBLE_PREMISE_MUTATED
    fd_engine = create_engine(f"sqlite:///{(tmp_path / 'fd_premise_isolation.sqlite3').as_posix()}")
    step_edit_router.ensure_step_edit_tables(fd_engine)
    FDSession = sessionmaker(bind=fd_engine)
    with FDSession() as db:
        er_e = out_e.edit_result or {}
        rec_e = FD.record_step_feedback_attempt(
            db,
            revision_id="rev-e-1",
            owner_scope="user:teacher_1",
            session_id="sess-e-1",
            problem_group_key=ctx57.problem_group_key,
            original_step=out_e.raw_event.previous_instruction,
            corrected_step=out_e.raw_event.proposed_instruction,
            original_intent={},
            corrected_intent=er_e.get("normalized_intent") or {},
            before_scene=ctx57.scene3d,
            dependency_context=er_e.get("dependency_summary") or {},
            registry_operations=list(er_e.get("registry_operations") or ()),
            validation_result=er_e.get("validation_result") or {},
            execution_result=er_e,
            equivalence_info=er_e.get("equivalence_info"),
        )
        db.commit()
        assert rec_e.user_acceptance_status == "EXPLORATORY_PREMISE_MUTATED"
        assert rec_e.dataset_eligibility == "INELIGIBLE_PREMISE_MUTATED"
        with pytest.raises(ValueError, match="CANNOT_PROMOTE_PREMISE_MUTATING_EDIT"):
            FD.approve_step_feedback(
                db,
                feedback_id=rec_e.feedback_id,
                approved=True,
                promote_to_training=True,
                reviewer_note="Attempted promotion of exploratory premise mutation",
            )
        exported = FD.export_step_feedback_dataset(db)
        assert exported["eligible_deduplicated_count"] == 0


def test_gaclq_s11_rbac_http_router_and_vacl_student_rejection(tmp_path: Path, gaclq_vacl_fixtures: dict[str, Any]) -> None:
    """Verify Teacher/Admin RBAC allowed and Student (`STUDENT_TRAINING_ALLOWED=False`) rejected (`403` / `STUDENT_TRAINING_DISABLED`)."""
    assert AUTHORIZED_TRAINING_ROLES == frozenset({"admin", "teacher"})
    assert STUDENT_TRAINING_ALLOWED is False

    # Isolated HTTP Step Editor DB auth gate check
    auth_engine = create_engine(f"sqlite:///{(tmp_path / 'http_rbac.sqlite3').as_posix()}")
    Base.metadata.create_all(bind=auth_engine)
    AuthSessionLocal = sessionmaker(bind=auth_engine)

    t_cookie = step_editor_auth_headers(AuthSessionLocal, role="teacher", status="verified", tag="gaclq-t")["Cookie"].split("=", 1)[1]
    a_cookie = step_editor_auth_headers(AuthSessionLocal, role="admin", status="active", tag="gaclq-a")["Cookie"].split("=", 1)[1]
    s_cookie = step_editor_auth_headers(AuthSessionLocal, role="student", status="active", tag="gaclq-s")["Cookie"].split("=", 1)[1]
    pend_t_cookie = step_editor_auth_headers(AuthSessionLocal, role="teacher", status="pending_verification", tag="gaclq-pt")["Cookie"].split("=", 1)[1]
    susp_t_cookie = step_editor_auth_headers(AuthSessionLocal, role="teacher", status="suspended", tag="gaclq-st")["Cookie"].split("=", 1)[1]

    with AuthSessionLocal() as db:
        with pytest.raises(HTTPException) as exc_unauth:
            step_edit_router._require_step_editor_actor(db, None)
        assert exc_unauth.value.status_code == 401

        with pytest.raises(HTTPException) as exc_student:
            step_edit_router._require_step_editor_actor(db, s_cookie)
        assert exc_student.value.status_code == 403

        with pytest.raises(HTTPException) as exc_pend:
            step_edit_router._require_step_editor_actor(db, pend_t_cookie)
        assert exc_pend.value.status_code == 403

        with pytest.raises(HTTPException) as exc_susp:
            step_edit_router._require_step_editor_actor(db, susp_t_cookie)
        assert exc_susp.value.status_code == 403

        t_user, t_scope = step_edit_router._require_step_editor_actor(db, t_cookie)
        assert t_user.role == "teacher" and t_scope == f"user:{t_user.id}"

        a_user, a_scope = step_edit_router._require_step_editor_actor(db, a_cookie)
        assert a_user.role == "admin" and a_scope == f"user:{a_user.id}"

    # VACL 3-layer defense-in-depth student rejection (`edit_bridge` + `preference_bridge` + `curator`)
    ctx01 = gaclq_vacl_fixtures["ctx01"]
    sid01 = _editable_step_ids(ctx01)[0]
    curator = VACLCuratorStore(tmp_path / "vacl_rbac.sqlite3")
    for proposal_flag in (False, True):
        stu_out = apply_verified_b7b_step_edit(
            ctx01,
            step_id=sid01,
            edited_instruction="Hạ hình chiếu vuông góc I của E lên đường thẳng KF",
            actor_role="student",
            actor_id="stu_gaclq",
            revision_id="rev-1",
            training_permission=True,
            student_proposal_mode=proposal_flag,
        )
        assert stu_out.verified_record.diagnostic_code == "STUDENT_TRAINING_DISABLED"
        assert stu_out.eligibility_receipt.eligible is False
        assert extract_98d_preference_samples(ctx01, stu_out)["excluded_reason"] == "STUDENT_TRAINING_DISABLED"
        ing = curator.ingest_feedback_and_samples(
            raw_event=stu_out.raw_event,
            verified_record=stu_out.verified_record,
            eligibility_receipt=stu_out.eligibility_receipt,
            preference_samples=[],
            problem_text=ctx01.problem_text,
        )
        assert ing["accepted"] is False and ing["reason"] == "STUDENT_TRAINING_DISABLED"


def test_gaclq_s11_downstream_reverification_pii_dedup_conflict_and_protected_sets(
    tmp_path: Path,
    gaclq_vacl_fixtures: dict[str, Any],
) -> None:
    """Verify downstream angle/quantity recompute, PII stripping, dedup/conflict quarantine, and protected set blocking."""
    ctx01 = gaclq_vacl_fixtures["ctx01"]
    ctx60 = gaclq_vacl_fixtures["ctx60"]
    sid01 = _editable_step_ids(ctx01)[0]

    # 1. Downstream dependency re-verification on angle goal (`P75_60_deep_centroid_ang`: mutating centroid step to midpoint of two given vertices recomputes downstream line & exact angle cos_sq)
    sid60 = _editable_step_ids(ctx60)[0]
    info60 = inspect_step_editability(ctx60, sid60)
    tgt60_lbl = info60.display_labels[info60.target_ids[0]]
    given60 = [p for p in sorted(ctx60.frame.points.keys()) if p != tgt60_lbl][:2]
    out60_mut = apply_verified_b7b_step_edit(
        ctx60,
        step_id=sid60,
        edited_instruction=f"Xác định trung điểm {tgt60_lbl} của {given60[0]}{given60[1]}",
        actor_role="teacher",
        actor_id="t_ds",
        revision_id="rev-1",
        training_permission=True,
    )
    er60 = out60_mut.edit_result or {}
    assert "kq_goal" in ((er60.get("dependency_summary") or {}).get("recomputed_ids") or ())
    assert "kq_goal" in ((er60.get("equivalence_info") or {}).get("mutated_downstream_ids") or ())
    assert out60_mut.verified_record.classification == "GEOMETRY_MUTATED"
    assert out60_mut.eligibility_receipt.eligible is False

    # 2. PII stripping & pseudonymization + unredacted PII blocking
    dirty_meta = {
        "full_name": "Nguyen Van A",
        "email": "teacher@school.edu.vn",
        "phone_number": "0912345678",
        "classroom_id": "11A1",
        "cccd": "001099123456",
        "nested": {"access_token": "secret", "structural_family": "Prospective_75"},
        "step_id": sid01,
    }
    clean_meta = strip_disallowed_pii_metadata(dirty_meta)
    assert clean_meta == {"nested": {"structural_family": "Prospective_75"}, "step_id": sid01}
    dig = source_actor_digest("teacher", "teacher@school.edu.vn")
    assert dig.startswith("src_") and "teacher@school.edu.vn" not in dig

    pii_out = apply_verified_b7b_step_edit(
        ctx01,
        step_id=sid01,
        edited_instruction="Hạ hình chiếu vuông góc I của E lên đường thẳng KF",
        actor_role="teacher",
        actor_id="t_pii_1",
        revision_id="rev-1",
        training_permission=True,
        client_payload={"phone": "0912345678", "email": "teacher@school.edu.vn"},
    )
    assert pii_out.verified_record.diagnostic_code == "PII_DETECTED"
    assert pii_out.eligibility_receipt.eligible is False

    # 3. Protected holdout/eval IDs & text hashes blocked (`Holdout150`, `Fresh56`, GCRPQ/CPPFV/SPCSC, `holdout69`)
    h150_case = gaclq_vacl_fixtures["holdout150_sample"][0]
    f64_case = gaclq_vacl_fixtures["fresh64_sample"][0]
    spc_text = "Cho hình chóp P.EUV có đáy là tam giác cân EU = UV = 4dm, góc EUV = 120°."
    spc_hash = hashlib.sha256(" ".join(spc_text.split()).lower().encode("utf-8")).hexdigest()

    curator = VACLCuratorStore(
        tmp_path / "gaclq_curator.sqlite3",
        protected_case_ids={str(h150_case["case_id"]), str(f64_case["case_id"]), "GCRPQ_01", "CPPFV_01", "SPCSC_IQ_01"},
        protected_text_hashes={spc_hash},
        max_submissions_per_source_window=5,
        max_source_share_in_snapshot=0.60,
    )
    assert curator.is_protected_problem(problem_id=str(h150_case["case_id"]), problem_text="x", problem_group_key="g") == "PROTECTED_CASE_ID"
    assert curator.is_protected_problem(problem_id="SPCSC_IQ_01", problem_text="x", problem_group_key="g") == "PROTECTED_CASE_ID"
    assert curator.is_protected_problem(problem_id="unlisted_id", problem_text=spc_text, problem_group_key="g") == "PROTECTED_HOLDOUT_TEXT_HASH"

    prot_out = apply_verified_b7b_step_edit(
        ctx01,
        step_id=sid01,
        edited_instruction="Hạ hình chiếu vuông góc I của E lên đường thẳng KF",
        actor_role="teacher",
        actor_id="t_prot",
        revision_id="rev-1",
        training_permission=True,
        protected_evaluation_match="PROTECTED_CASE_ID",
    )
    assert prot_out.verified_record.diagnostic_code == "PROTECTED_EVALUATION_EXCLUDED"
    assert prot_out.eligibility_receipt.eligible is False

    # 4. Auto-verified ingestion (`manual_admin_approval_required=False`), duplicate suppression & mutual conflict quarantine
    valid_t1 = apply_verified_b7b_step_edit(
        ctx01,
        step_id=sid01,
        edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)",
        actor_role="teacher",
        actor_id="t_auto_1",
        revision_id="rev-1",
        training_permission=True,
        method_cost_comparison="strict_better",
    )
    assert valid_t1.eligibility_receipt.manual_admin_approval_required is False
    ext_t1 = extract_98d_preference_samples(ctx01, valid_t1)
    assert len(ext_t1["preference_samples"]) >= 1

    ing_ok = curator.ingest_feedback_and_samples(
        raw_event=valid_t1.raw_event,
        verified_record=valid_t1.verified_record,
        eligibility_receipt=valid_t1.eligibility_receipt,
        preference_samples=ext_t1["preference_samples"],
        problem_text=ctx01.problem_text,
    )
    assert ing_ok["accepted"] is True

    # Duplicate edit from Teacher suppressed cleanly
    ing_dup = curator.ingest_feedback_and_samples(
        raw_event=valid_t1.raw_event,
        verified_record=valid_t1.verified_record,
        eligibility_receipt=valid_t1.eligibility_receipt,
        preference_samples=ext_t1["preference_samples"],
        problem_text=ctx01.problem_text,
    )
    assert ing_dup["accepted"] is False and ing_dup["curation_status"] == "DUPLICATE_FEEDBACK"

    # Conflicting reverse preference from a second Teacher quarantined automatically
    ps0 = ext_t1["preference_samples"][0]
    rev_dict = asdict(ps0)
    rev_dict["sample_id"] = "ps_gaclq_reverse_conflict"
    rev_dict["preferred_action_id"], rev_dict["comparison_action_id"] = ps0.comparison_action_id, ps0.preferred_action_id
    rev_dict["preferred_features_98"], rev_dict["comparison_features_98"] = ps0.comparison_features_98, ps0.preferred_features_98
    rev_dict["preferred_features_v5_161"], rev_dict["comparison_features_v5_161"] = ps0.comparison_features_v5_161, ps0.preferred_features_v5_161
    for tk in ("feature_names", "preferred_features_98", "comparison_features_98", "preferred_features_v5_161", "comparison_features_v5_161"):
        rev_dict[tk] = tuple(rev_dict[tk])
    valid_t2 = apply_verified_b7b_step_edit(
        ctx01,
        step_id=sid01,
        edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)",
        actor_role="admin",
        actor_id="a_conflict_2",
        revision_id="rev-1",
        training_permission=True,
        method_cost_comparison="non_preferred",
    )
    rev_dict["feedback_id"] = valid_t2.raw_event.feedback_id
    ing_conf = curator.ingest_feedback_and_samples(
        raw_event=valid_t2.raw_event,
        verified_record=valid_t2.verified_record,
        eligibility_receipt=valid_t2.eligibility_receipt,
        preference_samples=[PreferenceSampleRecord(**rev_dict)],
        problem_text=ctx01.problem_text,
    )
    assert ing_conf["accepted"] is False and ing_conf["curation_status"] == "CONFLICT_QUARANTINED"

    # Uncertain / inconclusive & resource-limited feedback excluded from training
    for kwargs_unc, expected_cls in (
        ({"simulate_inconclusive": True}, "VERIFICATION_INCONCLUSIVE"),
        ({"simulate_resource_limit": True}, "RESOURCE_LIMITED"),
    ):
        unc_out = apply_verified_b7b_step_edit(
            ctx01,
            step_id=sid01,
            edited_instruction="Hạ hình chiếu vuông góc I của E lên đường thẳng KF",
            actor_role="teacher",
            actor_id="t_unc",
            revision_id="rev-1",
            training_permission=True,
            **kwargs_unc,
        )
        assert unc_out.verified_record.classification == expected_cls
        assert unc_out.eligibility_receipt.eligible is False
        assert unc_out.eligibility_receipt.preference_training_eligible is False


def test_gaclq_s12_s13_precondition_gate_five_states_and_frozen_invariants(
    tmp_path: Path,
    gaclq_vacl_fixtures: dict[str, Any],
) -> None:
    """Verify §12 precondition halt (`INSUFFICIENT_ELIGIBLE_FEEDBACK`), §13 5-state separation, and frozen Rel98 invariants."""
    curator = VACLCuratorStore(tmp_path / "s12_curator.sqlite3", max_source_share_in_snapshot=0.60)
    reg = IsolatedModelRegistry(tmp_path / "s12_reg")
    reg.initialize_with_baseline(REL98_PATH)

    # Ingest 3 isolated fixture groups into temp curator (< PROPOSED_PRODUCTION_POLICY min_unique_groups=25, min_distinct_families=4)
    seed_specs = [
        (gaclq_vacl_fixtures["ctx01"], _editable_step_ids(gaclq_vacl_fixtures["ctx01"])[0], "Hạ hình chiếu vuông góc I của E lên (KFG)", "t_s12_1"),
        (gaclq_vacl_fixtures["ctx46"], _editable_step_for_target(gaclq_vacl_fixtures["ctx46"], "H_M"), "Hạ hình chiếu vuông góc H của M lên (M'NQ)", "t_s12_2"),
        (gaclq_vacl_fixtures["ctx_s2_04"], _editable_step_ids(gaclq_vacl_fixtures["ctx_s2_04"])[0], "Hạ hình chiếu vuông góc H của A lên (SBC)", "t_s12_3"),
    ]
    for ctx_s, sid_s, ins_s, act_s in seed_specs:
        out_s = apply_verified_b7b_step_edit(
            ctx_s,
            step_id=sid_s,
            edited_instruction=ins_s,
            actor_role="teacher",
            actor_id=act_s,
            revision_id="rev-1",
            training_permission=True,
            method_cost_comparison="strict_better",
        )
        ext_s = extract_98d_preference_samples(ctx_s, out_s)
        ing_s = curator.ingest_feedback_and_samples(
            raw_event=out_s.raw_event,
            verified_record=out_s.verified_record,
            eligibility_receipt=out_s.eligibility_receipt,
            preference_samples=ext_s["preference_samples"],
            problem_text=ctx_s.problem_text,
        )
        assert ing_s["accepted"] is True

    # State 2 under PROPOSED_PRODUCTION_POLICY: halts honestly due to insufficient eligible feedback (<25 groups, <4 families)
    prod_orch = AutonomousTrainingOrchestrator(
        work_dir=tmp_path / "orch_prod",
        curator=curator,
        registry=reg,
        parent_artifact_path=REL98_PATH,
        policy=PROPOSED_PRODUCTION_POLICY,
    )
    readiness_prod = prod_orch.check_trigger_readiness(disk_override_gib=50.0)
    assert readiness_prod["should_trigger"] is False
    assert readiness_prod["reason"] == "INSUFFICIENT_UNIQUE_GROUPS"
    tick_prod = prod_orch.run_tick(independent_items=[], regression_items=[])
    assert tick_prod["tick_executed"] is False

    # State 3 vs States 4 & 5 in isolated test sandbox: weights change, but non-improving challenger fails promotion gate!
    snap = curator.create_training_snapshot(
        parent_model_id="rel98",
        parent_weights_sha256=FROZEN_REL98_WEIGHTS_SHA256,
        normalization_sha256="gaclq_test_norm",
        historical_replay_source_ref="<ISOLATED_TEST>",
        historical_replay_sha256="none",
        historical_replay_group_count=0,
        training_config={"epochs": 3},
    )
    cand_pol, tr_rcp = train_continual_rel98_candidate(
        snapshot=snap,
        feedback_samples=curator.get_samples_by_ids(snap.eligible_sample_ids),
        parent_artifact_path=REL98_PATH,
        amocl_replay_path=None,
        output_dir=tmp_path / "cand_out",
        candidate_tag="gaclq_ut_cand",
        epochs=3,
    )
    # State 3: Weights genuinely changed in isolated candidate
    assert tr_rcp.weights_sha256 != FROZEN_REL98_WEIGHTS_SHA256
    P.validate_policy_artifact(cand_pol.artifact)

    # States 4 & 5: Champion vs Challenger on disjoint holdout/fresh slice proves 0 gain -> rejected (`promote_eligible=False`)
    champ_pol = P.load_policy_artifact(REL98_PATH, expected_sha256=FROZEN_REL98_FILE_SHA256)
    eval_rcp = evaluate_champion_vs_challenger(
        candidate_entry_id="cand_gaclq_ut",
        champion_entry_id="entry_research_baseline_rel98",
        champion_policy=champ_pol,
        candidate_policy=cand_pol,
        independent_items=gaclq_vacl_fixtures["fresh64_sample"],
        regression_items=gaclq_vacl_fixtures["holdout150_sample"],
        independent_preference_groups=[],
        eval_policy=PreregisteredEvaluationPolicy(work_units=4096, stage_b_progress_window=128),
    )
    assert eval_rcp["learning_gates_passed"] is False
    assert eval_rcp["promote_eligible"] is False
    assert eval_rcp["decision"] == "REJECTED"
    with reg.pin_active_session(work_units=4096) as handle:
        assert handle.weights_sha256 == FROZEN_REL98_WEIGHTS_SHA256

    # Frozen production & research baseline invariants preserved
    assert DEFAULT_VACL_MODE == "isolated_test"
    assert resolve_vacl_mode(None) == "isolated_test"
    assert resolve_vacl_mode("off") == "off"
    assert resolve_vacl_mode("invalid_mode") == "off"
    assert_cache_policy_at_least("176")
    assert P.DEFAULT_SEARCH_ENGINE == "optimized"
    assert P.DEFAULT_MODEL2_POLICY_PROFILE == "v5_shipped"
    assert P.operator_contract_hash_v2() == "be5d09cbf387319c"
    assert hashlib.sha256(REL98_PATH.read_bytes()).hexdigest() == FROZEN_REL98_FILE_SHA256
    assert champ_pol.artifact.get("weights_sha256") == FROZEN_REL98_WEIGHTS_SHA256
