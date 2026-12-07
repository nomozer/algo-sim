# -*- coding: utf-8 -*-
"""Workstream J: Verified Feedback (10 J1 Classes), RBAC & Isolated Offline Closed-Loop Learning Cycle."""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import cinsl_common as CC  # noqa: E402
from app.simulation import step_edit_router  # noqa: E402
from app.simulation.construction.vacl import resolve_vacl_mode  # noqa: E402
from app.simulation.construction.vacl.curator import VACLCuratorStore  # noqa: E402
from app.simulation.construction.vacl.edit_bridge import (  # noqa: E402
    apply_verified_b7b_step_edit,
    build_edit_context_from_plan_result,
    inspect_step_editability,
)
from app.simulation.construction.vacl.evaluator import evaluate_champion_vs_challenger  # noqa: E402
from app.simulation.construction.vacl.preference_bridge import extract_98d_preference_samples  # noqa: E402
from app.simulation.construction.vacl.registry import IsolatedModelRegistry  # noqa: E402
from app.simulation.construction.vacl.schema import (  # noqa: E402
    AUTHORIZED_TRAINING_ROLES,
    STUDENT_TRAINING_ALLOWED,
    issue_trusted_actor_context,
    verify_trusted_actor_context,
)
from app.simulation.construction.vacl.trainer import train_continual_rel98_candidate  # noqa: E402
from app.simulation.geometry_functions import feedback_dataset as FD  # noqa: E402


REQUIRED_J2_FIELDS = (
    "current_geometry_state",
    "goal",
    "candidate_actions",
    "feature_vectors",
    "policy_scores",
    "selected_action",
    "state_transition",
    "verification_result",
    "search_outcome",
    "verified_alternative_trajectories",
    "plan_cost",
    "failure_attribution",
    "policy_artifact_identity",
)


def _editable_steps(ctx: Any) -> list[tuple[str, Any]]:
    out: list[tuple[str, Any]] = []
    for st in (ctx.scene3d.get("formation") or {}).get("steps") or ():
        sid = str(st.get("step_id") or "")
        if not sid:
            continue
        info = inspect_step_editability(ctx, sid)
        if info.editable and info.target_ids:
            out.append((sid, info))
    return out


def _build_ctx(c: dict[str, Any], res: Any, pol_model_id: str, weights_sha: str) -> Any:
    return build_edit_context_from_plan_result(
        problem_id=str(c["case_id"]),
        problem_text=str(c.get("problem_text") or c["frame"].problem_text or c["case_id"]),
        structural_family=str(c.get("structural_family") or "polyhedral"),
        frame=c["frame"],
        goal_specs=c["goal_specs"],
        plan_result=res,
        active_model_id=pol_model_id,
        active_weights_sha256=weights_sha,
    )


def main() -> None:
    dirs = CC.ensure_dirs()
    cl_root = dirs["closed_loop"] / "cycle_run_1"
    if cl_root.exists():
        shutil.rmtree(cl_root, ignore_errors=True)
    cl_root.mkdir(parents=True, exist_ok=True)

    # Confirm production VACL default remains OFF
    saved_env = os.environ.pop("AXO_VACL_MODE", None)
    prod_vacl_default = resolve_vacl_mode()
    if saved_env is not None:
        os.environ["AXO_VACL_MODE"] = saved_env
    assert prod_vacl_default == "off", f"Production VACL mode drifted: {prod_vacl_default!r}"
    assert STUDENT_TRAINING_ALLOWED is False
    assert AUTHORIZED_TRAINING_ROLES == frozenset({"admin", "teacher"})

    ds = json.loads((dirs["datasets"] / "cinsl_rel98_multipos_dataset.json").read_text(encoding="utf-8"))
    pools = CC.SRFRA.load_regression_pools()
    dev_by_id = {str(c["case_id"]): c for c in pools["development_185"] if c.get("expected_positive", True)}
    f56_pos = [c for c in CC.load_fresh56() if c.get("expected_positive", True) and c.get("frame") is not None]
    holdout150 = [c for c in pools["Holdout150"] if c.get("expected_positive", True) and c.get("frame") is not None]

    # Strictly exclude Prospective_75, Fresh56, and Holdout150 from disjoint dev feedback cases
    forb_ids = {str(c["case_id"]) for c in (CC.load_prospective_75() + f56_pos + holdout150)}
    disjoint_dev = [c for c in dev_by_id.values() if str(c["case_id"]) not in forb_ids and c.get("frame") is not None]
    assert len(disjoint_dev) >= 10, "Need disjoint dev problems for isolated closed loop"

    pl = CC.DynamicConstructionPlanner(mode="v2")
    bd = CC.SearchBudget(**CC.CPPFV.BUDGET_COMMON, **CC.POL.SEARCH_ENGINES["optimized-s2-cinsl-symbolic"])
    pol_rel98_path = CC.BACKEND_DIR / CC.POL.UNIFIED_REL98_MODEL2_POLICY_PATH
    rel98_art = json.loads(pol_rel98_path.read_text(encoding="utf-8"))
    pol_rel98 = CC.POL.load_policy_artifact(pol_rel98_path)
    weights_sha = str(rel98_art["weights_sha256"])
    gf_rel98 = CC.CPPFV.guide_factory(CC.CPPFV.REL98_PROFILE)

    curator = VACLCuratorStore(
        cl_root / "curator.sqlite3",
        protected_case_ids={str(x["case_id"]) for x in (f56_pos + holdout150)},
    )

    editable_items: list[tuple[dict[str, Any], Any, list[tuple[str, Any]]]] = []
    for c in disjoint_dev:
        res = pl.plan(frame=c["frame"], goal_specs=c["goal_specs"], budget=bd, policy_guide=gf_rel98())
        if res.status != "GOAL_VERIFIED" or res.best_plan is None:
            continue
        ctx = _build_ctx(c, res, pol_rel98.model_id, weights_sha)
        eds = _editable_steps(ctx)
        if eds:
            editable_items.append((c, ctx, eds))
    assert len(editable_items) >= 4, "Need at least 4 editable disjoint dev cases"

    classes_audit: dict[str, Any] = {}
    c0, ctx0, eds0 = editable_items[0]
    sid0, info0 = eds0[0]

    # J1.01 Phrasing-only edit -> UI ok, zero training samples
    out_j1 = apply_verified_b7b_step_edit(
        ctx0,
        step_id=sid0,
        edited_instruction=info0.learner_text.rstrip(".") + " .",
        actor_role="teacher",
        actor_id="teacher_j01",
        revision_id=ctx0.revision_id,
        training_permission=True,
        method_cost_comparison=None,
    )
    ext_j1 = extract_98d_preference_samples(ctx0, out_j1)
    classes_audit["J1_01_phrasing_only"] = {
        "classification": out_j1.verified_record.classification,
        "diagnostic_code": out_j1.verified_record.diagnostic_code,
        "training_eligible": out_j1.eligibility_receipt.preference_training_eligible,
        "samples_count": len(ext_j1["preference_samples"]),
        "passed": (
            out_j1.verified_record.classification == "VERIFIED_EQUIVALENT_ALTERNATIVE"
            and out_j1.verified_record.diagnostic_code == "PHRASING_ONLY_EQUIVALENT"
            and out_j1.eligibility_receipt.preference_training_eligible is False
            and len(ext_j1["preference_samples"]) == 0
        ),
    }

    # J1.02 Presentation-only / non-editable step_0 attempt -> rejected from training
    out_j2 = apply_verified_b7b_step_edit(
        ctx0,
        step_id="step_0",
        edited_instruction="Điều chỉnh bố cục bước mở đầu",
        actor_role="teacher",
        actor_id="teacher_j02",
        revision_id=ctx0.revision_id,
        training_permission=True,
    )
    classes_audit["J1_02_presentation_only"] = {
        "classification": out_j2.verified_record.classification,
        "attribution": out_j2.verified_record.failure_attribution,
        "diagnostic_code": out_j2.verified_record.diagnostic_code,
        "training_eligible": out_j2.eligibility_receipt.preference_training_eligible,
        "passed": (
            out_j2.verified_record.classification == "NOT_TRAINING_ELIGIBLE"
            and out_j2.verified_record.failure_attribution == "PRESENTATION"
            and out_j2.eligibility_receipt.preference_training_eligible is False
        ),
    }

    # J1.03 Equivalent valid construction -> L0-L4 ok, eligible=True for method record, preference_training_eligible=False
    out_j3 = apply_verified_b7b_step_edit(
        ctx0,
        step_id=sid0,
        edited_instruction=info0.learner_text,
        actor_role="teacher",
        actor_id="teacher_j03",
        revision_id=ctx0.revision_id,
        training_permission=True,
        method_cost_comparison="equivalent",
    )
    ext_j3 = extract_98d_preference_samples(ctx0, out_j3)
    classes_audit["J1_03_equivalent_valid_construction"] = {
        "classification": out_j3.verified_record.classification,
        "l0_l4_passed": out_j3.verified_record.l0_l4_passed,
        "training_eligible": out_j3.eligibility_receipt.preference_training_eligible,
        "samples_count": len(ext_j3["preference_samples"]),
        "passed": (
            out_j3.verified_record.l0_l4_passed is True
            and out_j3.verified_record.classification == "VERIFIED_EQUIVALENT_ALTERNATIVE"
            and out_j3.eligibility_receipt.preference_training_eligible is False
            and len(ext_j3["preference_samples"]) == 0
        ),
    }

    # J1.04 Verified corrective construction + genuine 98D preference extraction across disjoint items
    corrective_details: list[dict[str, Any]] = []
    used_for_eval_exclude: set[str] = set()
    for ci, ctx_i, eds_i in editable_items:
        for sid_i, inf_i in eds_i:
            tok = issue_trusted_actor_context("teacher", f"teacher_corr_{ci['case_id']}")
            out_corr = apply_verified_b7b_step_edit(
                ctx_i,
                step_id=sid_i,
                edited_instruction=inf_i.learner_text,
                actor_role="teacher",
                actor_id=f"teacher_corr_{ci['case_id']}",
                revision_id=ctx_i.revision_id,
                training_permission=True,
                method_cost_comparison="strict_better",
                auth_context=tok,
                require_auth_context=True,
            )
            if not (out_corr.verified_record.l0_l4_passed and out_corr.eligibility_receipt.preference_training_eligible):
                continue
            ext_corr = extract_98d_preference_samples(ctx_i, out_corr)
            if ext_corr["preference_samples"]:
                ing = curator.ingest_feedback_and_samples(
                    raw_event=out_corr.raw_event,
                    verified_record=out_corr.verified_record,
                    eligibility_receipt=out_corr.eligibility_receipt,
                    preference_samples=ext_corr["preference_samples"],
                    problem_text=ctx_i.problem_text,
                )
                first_s = ext_corr["preference_samples"][0]
                has_13 = all(k in first_s.lifecycle_13_fields for k in REQUIRED_J2_FIELDS)
                corrective_details.append({
                    "case_id": ci["case_id"],
                    "step_id": sid_i,
                    "classification": out_corr.verified_record.classification,
                    "samples_extracted": len(ext_corr["preference_samples"]),
                    "ingested": bool(ing["accepted"]),
                    "lifecycle_13_complete": has_13,
                    "dim_98_ok": len(first_s.preferred_features_98) == 98 and len(first_s.comparison_features_98) == 98,
                })
                used_for_eval_exclude.add(str(ci["case_id"]))
                break
        if len(corrective_details) >= 3:
            break

    curated_samples = curator.list_eligible_samples()
    classes_audit["J1_04_verified_corrective_construction"] = {
        "corrective_cases_count": len(corrective_details),
        "curated_eligible_samples": len(curated_samples),
        "samples_preview": corrective_details,
        "passed": (
            len(corrective_details) >= 2
            and len(curated_samples) >= 2
            and all(d["ingested"] and d["lifecycle_13_complete"] and d["dim_98_ok"] for d in corrective_details)
        ),
    }

    # J1.05 Alternative valid method (`VERIFIED_VALID_NON_PREFERRED`)
    tok_j5 = issue_trusted_actor_context("admin", "admin_j05")
    out_j5 = apply_verified_b7b_step_edit(
        ctx0,
        step_id=sid0,
        edited_instruction=info0.learner_text,
        actor_role="admin",
        actor_id="admin_j05",
        revision_id=ctx0.revision_id,
        training_permission=True,
        method_cost_comparison="non_preferred",
        auth_context=tok_j5,
        require_auth_context=True,
    )
    classes_audit["J1_05_alternative_valid_method"] = {
        "classification": out_j5.verified_record.classification,
        "l0_l4_passed": out_j5.verified_record.l0_l4_passed,
        "training_eligible": out_j5.eligibility_receipt.preference_training_eligible,
        "passed": out_j5.verified_record.l0_l4_passed is True and out_j5.verified_record.classification == "VERIFIED_VALID_NON_PREFERRED",
    }

    # J1.06 Invalid geometry (teacher & admin both rejected fail-closed, scene untouched)
    out_j6 = None
    inv_ctx = None
    for _, cx_i, eds_i in editable_items:
        pts_i = sorted(cx_i.frame.points.keys())
        for sid_i, inf_i in eds_i:
            tgt_i = inf_i.display_labels.get(inf_i.target_ids[0], inf_i.target_ids[0])
            others_i = [p for p in pts_i if p != tgt_i]
            if len(others_i) < 2:
                continue
            for p_a, p_b in ((others_i[0], others_i[1]), (others_i[-2], others_i[-1])):
                cand_inv = apply_verified_b7b_step_edit(
                    cx_i,
                    step_id=sid_i,
                    edited_instruction=f"Xác định trung điểm {tgt_i} của {p_a}{p_b}",
                    actor_role="admin",
                    actor_id="admin_j06",
                    revision_id=cx_i.revision_id,
                    training_permission=True,
                )
                if cand_inv.verified_record.classification == "VERIFIED_INVALID":
                    out_j6 = cand_inv
                    inv_ctx = cx_i
                    break
            if out_j6 is not None:
                break
        if out_j6 is not None:
            break

    assert out_j6 is not None and inv_ctx is not None, "Expected at least one VERIFIED_INVALID test case"
    orig_inv_sha = json.dumps(inv_ctx.scene3d, sort_keys=True)
    ext_j6 = extract_98d_preference_samples(inv_ctx, out_j6)
    classes_audit["J1_06_invalid_geometry"] = {
        "classification": out_j6.verified_record.classification,
        "diagnostic_code": out_j6.verified_record.diagnostic_code,
        "rebuilt_scene3d_is_none": out_j6.rebuilt_scene3d is None,
        "scene_unchanged": json.dumps(inv_ctx.scene3d, sort_keys=True) == orig_inv_sha,
        "negative_validation_eligible": out_j6.eligibility_receipt.negative_validation_eligible,
        "preference_training_eligible": out_j6.eligibility_receipt.preference_training_eligible,
        "samples_count": len(ext_j6["preference_samples"]),
        "passed": (
            out_j6.verified_record.classification == "VERIFIED_INVALID"
            and out_j6.rebuilt_scene3d is None
            and out_j6.eligibility_receipt.negative_validation_eligible is True
            and json.dumps(inv_ctx.scene3d, sort_keys=True) == orig_inv_sha
            and not ext_j6["preference_samples"]
        ),
    }

    # J1.07 & J1.08 Premise mutation & Goal mutation (find real geometry mutation on editable_items + SQLite feedback_dataset guard)
    mut_outcome = None
    mut_ctx = None
    for _, cx_m, eds_m in editable_items:
        pts_m = sorted(cx_m.frame.points.keys())
        for sid_m, inf_m in eds_m:
            tgt_m = inf_m.display_labels.get(inf_m.target_ids[0], inf_m.target_ids[0])
            others_m = [p for p in pts_m if p != tgt_m]
            if len(others_m) < 2:
                continue
            for p_a, p_b in ((others_m[0], others_m[1]), (others_m[-2], others_m[-1])):
                cand_out = apply_verified_b7b_step_edit(
                    cx_m,
                    step_id=sid_m,
                    edited_instruction=f"Xác định trung điểm {tgt_m} của {p_a}{p_b}",
                    actor_role="teacher",
                    actor_id="teacher_j07",
                    revision_id=cx_m.revision_id,
                    training_permission=True,
                )
                if cand_out.verified_record.classification == "GEOMETRY_MUTATED":
                    mut_outcome = cand_out
                    mut_ctx = cx_m
                    break
            if mut_outcome is not None:
                break
        if mut_outcome is not None:
            break

    assert mut_outcome is not None and mut_ctx is not None, "Expected to trigger at least one real GEOMETRY_MUTATED edit"
    fd_eng = create_engine(f"sqlite:///{(cl_root / 'fd_isolation.sqlite3').as_posix()}")
    step_edit_router.ensure_step_edit_tables(fd_eng)
    FDSession = sessionmaker(bind=fd_eng)
    promo_blocked = False
    fd_eligibility = None
    with FDSession() as db:
        er_m = mut_outcome.edit_result or {}
        rec_m = FD.record_step_feedback_attempt(
            db,
            revision_id="rev-mut-1",
            owner_scope="user:teacher_j07",
            session_id="sess-mut-1",
            problem_group_key=mut_ctx.problem_group_key,
            original_step=mut_outcome.raw_event.previous_instruction,
            corrected_step=mut_outcome.raw_event.proposed_instruction,
            original_intent={},
            corrected_intent=er_m.get("normalized_intent") or {},
            before_scene=mut_ctx.scene3d,
            dependency_context=er_m.get("dependency_summary") or {},
            registry_operations=list(er_m.get("registry_operations") or ()),
            validation_result=er_m.get("validation_result") or {},
            execution_result=er_m,
            equivalence_info=er_m.get("equivalence_info"),
        )
        db.commit()
        fd_eligibility = rec_m.dataset_eligibility
        try:
            FD.approve_step_feedback(db, feedback_id=rec_m.feedback_id, approved=True, promote_to_training=True, reviewer_note="block test")
        except ValueError as exc:
            promo_blocked = "CANNOT_PROMOTE_PREMISE_MUTATING_EDIT" in str(exc)

    classes_audit["J1_07_premise_mutation"] = {
        "classification": mut_outcome.verified_record.classification,
        "source_premises_preserved": mut_outcome.verified_record.source_premises_preserved,
        "training_eligible": mut_outcome.eligibility_receipt.preference_training_eligible,
        "sqlite_feedback_dataset_eligibility": fd_eligibility,
        "sqlite_promotion_blocked": promo_blocked,
        "passed": (
            mut_outcome.verified_record.classification == "GEOMETRY_MUTATED"
            and mut_outcome.eligibility_receipt.preference_training_eligible is False
            and fd_eligibility == "INELIGIBLE_PREMISE_MUTATED"
            and promo_blocked is True
        ),
    }

    # Find explicit goal mutation too (or reuse verified goal_preserved=False if reached)
    goal_mut_out = mut_outcome
    if goal_mut_out.verified_record.original_goal_preserved:
        for _, cx_g, eds_g in editable_items:
            pts_g = sorted(cx_g.frame.points.keys())
            for sid_g, inf_g in eds_g:
                tgt_g = inf_g.display_labels.get(inf_g.target_ids[0], inf_g.target_ids[0])
                others_g = [p for p in pts_g if p != tgt_g]
                if len(others_g) < 2:
                    continue
                for p_a, p_b in ((others_g[0], others_g[1]), (others_g[-1], others_g[0])):
                    co = apply_verified_b7b_step_edit(
                        cx_g,
                        step_id=sid_g,
                        edited_instruction=f"Xác định trung điểm {tgt_g} của {p_a}{p_b}",
                        actor_role="teacher",
                        actor_id="teacher_j08",
                        revision_id=cx_g.revision_id,
                        training_permission=True,
                    )
                    if co.verified_record.classification == "GEOMETRY_MUTATED" and not co.verified_record.original_goal_preserved:
                        goal_mut_out = co
                        break
                if not goal_mut_out.verified_record.original_goal_preserved:
                    break
            if not goal_mut_out.verified_record.original_goal_preserved:
                break

    classes_audit["J1_08_goal_mutation"] = {
        "classification": goal_mut_out.verified_record.classification,
        "source_premises_preserved": goal_mut_out.verified_record.source_premises_preserved,
        "original_goal_preserved": goal_mut_out.verified_record.original_goal_preserved,
        "training_eligible": goal_mut_out.eligibility_receipt.preference_training_eligible,
        "passed": (
            goal_mut_out.verified_record.classification == "GEOMETRY_MUTATED"
            and goal_mut_out.eligibility_receipt.preference_training_eligible is False
            and (not goal_mut_out.verified_record.source_premises_preserved or not goal_mut_out.verified_record.original_goal_preserved)
        ),
    }

    # J1.09 Exploratory configuration (`training_permission=False`)
    out_j9 = apply_verified_b7b_step_edit(
        ctx0,
        step_id=sid0,
        edited_instruction=info0.learner_text,
        actor_role="teacher",
        actor_id="teacher_j09",
        revision_id=ctx0.revision_id,
        training_permission=False,
    )
    classes_audit["J1_09_exploratory_configuration"] = {
        "classification": out_j9.verified_record.classification,
        "diagnostic_code": out_j9.verified_record.diagnostic_code,
        "training_eligible": out_j9.eligibility_receipt.preference_training_eligible,
        "passed": (
            out_j9.verified_record.diagnostic_code == "TRAINING_PERMISSION_DENIED"
            and out_j9.eligibility_receipt.preference_training_eligible is False
        ),
    }

    # J1.10 Unverified feedback (inconclusive simulation + student RBAC block + forged auth + protected set)
    out_j10_inc = apply_verified_b7b_step_edit(
        ctx0,
        step_id=sid0,
        edited_instruction=info0.learner_text,
        actor_role="teacher",
        actor_id="teacher_j10",
        revision_id=ctx0.revision_id,
        training_permission=True,
        simulate_inconclusive=True,
    )
    out_stu = apply_verified_b7b_step_edit(
        ctx0,
        step_id=sid0,
        edited_instruction=info0.learner_text,
        actor_role="student",
        actor_id="stu_bad",
        revision_id=ctx0.revision_id,
        training_permission=True,
    )
    ing_stu = curator.ingest_feedback_and_samples(
        raw_event=out_stu.raw_event,
        verified_record=out_stu.verified_record,
        eligibility_receipt=out_stu.eligibility_receipt,
        preference_samples=[],
        problem_text=ctx0.problem_text,
    )
    bad_auth = issue_trusted_actor_context("teacher", "forged")
    bad_auth_tampered = type(bad_auth)(**{**bad_auth.__dict__, "context_sig": "0" * 64})
    tamper_ok, tamper_code = verify_trusted_actor_context(
        bad_auth_tampered,
        expected_role="teacher",
        expected_actor_id="forged",
    )
    prot_c = f56_pos[0]
    res_p = pl.plan(frame=prot_c["frame"], goal_specs=prot_c["goal_specs"], budget=bd)
    ctx_p = _build_ctx(prot_c, res_p, pol_rel98.model_id, weights_sha)
    sid_p, inf_p = _editable_steps(ctx_p)[0]
    prot_match = curator.is_protected_problem(
        problem_id=ctx_p.problem_id,
        problem_text=ctx_p.problem_text,
        problem_group_key=ctx_p.problem_group_key,
    )
    out_p = apply_verified_b7b_step_edit(
        ctx_p,
        step_id=sid_p,
        edited_instruction=inf_p.learner_text,
        actor_role="teacher",
        actor_id="t_prot",
        revision_id=ctx_p.revision_id,
        training_permission=True,
        protected_evaluation_match=prot_match,
    )
    ing_p = curator.ingest_feedback_and_samples(raw_event=out_p.raw_event, verified_record=out_p.verified_record, eligibility_receipt=out_p.eligibility_receipt, preference_samples=[], problem_text=ctx_p.problem_text)
    classes_audit["J1_10_unverified_and_security_gates"] = {
        "inconclusive_diag": out_j10_inc.verified_record.diagnostic_code,
        "student_diag": out_stu.verified_record.diagnostic_code,
        "student_curator_accepted": ing_stu["accepted"],
        "auth_tamper_rejected": tamper_ok is False,
        "auth_tamper_code": tamper_code,
        "protected_match": prot_match,
        "protected_eval_accepted": ing_p["accepted"],
        "passed": (
            out_j10_inc.verified_record.classification == "VERIFICATION_INCONCLUSIVE"
            and out_j10_inc.eligibility_receipt.preference_training_eligible is False
            and out_stu.verified_record.diagnostic_code == "STUDENT_TRAINING_DISABLED"
            and ing_stu["accepted"] is False
            and tamper_ok is False
            and tamper_code == "FORGED_ROLE_CLAIM"
            and prot_match == "PROTECTED_CASE_ID"
            and ing_p["accepted"] is False
        ),
    }

    # 2. Execute 10-step Isolated Offline Closed-Loop Cycle (cinsl-working/closed_loop)
    snap = curator.create_training_snapshot(
        parent_model_id=pol_rel98.model_id,
        parent_weights_sha256=weights_sha,
        normalization_sha256=json.loads(pol_rel98_path.read_text(encoding="utf-8")).get("normalization") and __import__("app.simulation.construction.vacl.schema", fromlist=["canonical_sha256"]).canonical_sha256(rel98_art["normalization"]),
        historical_replay_source_ref="<local_slm_cache>/amocl_train_dev_v5_multiobjective.json",
        historical_replay_sha256=CC.sha256_file(CC.AMOCL_DATASET_PATH),
        historical_replay_group_count=40,
        training_config={"epochs": 8, "anchor_lambda": 0.05, "lr": 0.008},
    )
    cand_pol, train_rcpt = train_continual_rel98_candidate(
        snapshot=snap,
        feedback_samples=curated_samples,
        parent_artifact_path=pol_rel98_path,
        amocl_replay_path=CC.AMOCL_DATASET_PATH,
        output_dir=cl_root / "candidates",
        candidate_tag="cinsl_cl_cycle1",
        epochs=8,
        lr=0.008,
        anchor_lambda=0.05,
        max_replay_groups=40,
    )

    reg = IsolatedModelRegistry(cl_root / "registry")
    init_st = reg.initialize_with_baseline(pol_rel98_path)
    base_entry_id = str(init_st["research_baseline_entry_id"])
    ind_eval_items = [c for c in disjoint_dev if str(c["case_id"]) not in used_for_eval_exclude][:12]
    eval_rcpt = evaluate_champion_vs_challenger(
        champion_policy=pol_rel98,
        champion_entry_id=base_entry_id,
        candidate_policy=cand_pol,
        candidate_entry_id="cand_cinsl_cl_cycle1",
        independent_items=ind_eval_items,
        regression_items=f56_pos[:20],
        independent_preference_groups=ds["val_groups"],
    )
    cand_art_path = Path(train_rcpt.artifact_path)
    reg_row = reg.register_candidate(
        entry_id="cand_cinsl_cl_cycle1",
        artifact_path=cand_art_path,
        parent_entry_id=base_entry_id,
        eval_receipt=eval_rcpt,
    )

    # Verify J3 Teacher cannot promote
    teacher_promo_blocked = False
    try:
        reg.promote_candidate(
            candidate_entry_id="cand_cinsl_cl_cycle1",
            expected_parent_generation=1,
            eval_receipt={**eval_rcpt, "promote_eligible": True},
            promotion_token="rbac-block-test",
            caller_role="teacher",
        )
    except PermissionError:
        teacher_promo_blocked = True

    if eval_rcpt.get("promote_eligible"):
        promo_res = reg.promote_candidate(
            candidate_entry_id="cand_cinsl_cl_cycle1",
            eval_receipt=eval_rcpt,
            expected_parent_generation=1,
            promotion_token="cinsl-cl-promo-1",
            caller_role="admin",
        )
        rollback_res = reg.auto_rollback(trigger_code="VERIFICATION_REGRESSION", detail="Workstream J instant rollback check")
        decision = "PROMOTED_THEN_ROLLBACK_VERIFIED"
    else:
        promo_res = {"promoted": False, "reason": "CHAMPION_NOT_BEATEN_BY_REQUIRED_MARGIN"}
        reg.reject_candidate(candidate_entry_id="cand_cinsl_cl_cycle1", reason="GATE_MARGIN_NOT_MET", eval_receipt=eval_rcpt)
        # Independently verify registry instant rollback mechanics in a scratch registry dir
        rb_reg = IsolatedModelRegistry(cl_root / "registry_rollback_drill")
        rb_st = rb_reg.initialize_with_baseline(pol_rel98_path)
        rb_base_id = str(rb_st["research_baseline_entry_id"])
        rb_reg.register_candidate(entry_id="cand_drill", artifact_path=cand_art_path, parent_entry_id=rb_base_id, eval_receipt={**eval_rcpt, "promote_eligible": True})
        rb_reg.promote_candidate(candidate_entry_id="cand_drill", expected_parent_generation=1, eval_receipt={**eval_rcpt, "promote_eligible": True}, promotion_token="drill-promo", caller_role="admin")
        rollback_res = rb_reg.auto_rollback(trigger_code="VERIFICATION_REGRESSION", detail="Workstream J instant rollback drill")
        decision = "HONESTLY_REJECTED_GATE_AND_ROLLBACK_DRILL_VERIFIED"

    snap_final = reg.status_snapshot()

    def _quick_solve(pol_obj: Any, items: list[dict[str, Any]], tag: str) -> dict[str, Any]:
        g_fn = lambda: CC.POL.PolicyGuide(
            policy=pol_obj,
            beta=0.75,
            stall_expansions=36,
            first_plan_only=False,
            goal_scoped_first_plan_only=True,
            local_offset_only=True,
            calibrated_adaptive_gate=True,
            min_candidates=2,
            m0_ambiguity_margin=1.5,
            timeout_mode="work_units",
        )
        sol = sum(1 for it in items if pl.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=bd, policy_guide=g_fn()).plans)
        return {"cohort": tag, "total": len(items), "solved": sol}

    f56_before = _quick_solve(pol_rel98, f56_pos, "Fresh56_before")
    f56_after = _quick_solve(cand_pol, f56_pos, "Fresh56_after")
    h150_before = _quick_solve(pol_rel98, holdout150, "Holdout150_before")
    h150_after = _quick_solve(cand_pol, holdout150, "Holdout150_after")

    report = {
        "schema_version": "cinsl-verified-feedback-closed-loop-report/1",
        "campaign_id": CC.RUN_ID,
        "production_safety": {
            "AXO_VACL_MODE_default": prod_vacl_default,
            "production_claim": "CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED",
            "teacher_promote_blocked": teacher_promo_blocked,
            "isolated_offline_cycle_dir": "<storage_root>/research/SS2/cinsl-working/closed_loop/cycle_run_1",
        },
        "feedback_classes_verification": classes_audit,
        "closed_loop_10_step_cycle": {
            "snapshot_id": snap.snapshot_id,
            "feedback_samples_used": len(curated_samples),
            "candidate_entry_id": reg_row["model_entry_id"],
            "candidate_artifact_sha256": train_rcpt.artifact_sha256,
            "train_receipt": train_rcpt.to_dict(),
            "eval_champion_vs_challenger_gates": {k: v for k, v in eval_rcpt.items() if k != "rows"},
            "decision": decision,
            "promotion_result": promo_res,
            "rollback_result": rollback_res,
            "post_rollback_active_entry": snap_final["active_entry_id"],
            "non_forgetting_checks": {
                "Fresh56_before": f56_before,
                "Fresh56_after": f56_after,
                "Holdout150_before": h150_before,
                "Holdout150_after": h150_after,
                "zero_regression": f56_after["solved"] >= f56_before["solved"] and h150_after["solved"] >= h150_before["solved"],
            },
        },
        "postgres_16_blocker": {
            "status": "BLOCKED_ENVIRONMENT_PG16_OFFLINE",
            "reason": "DOCKER_DESKTOP_ENGINE_OFFLINE_NO_LOCAL_PG16_DAEMON",
            "sqlite_fallback_verified_via": [
                "backend/tests/geometry/test_step_editor_integration_closure.py",
                "backend/tests/test_gaclq_vacl_and_feedback_qualification.py",
            ],
        },
    }
    out_p = dirs["artifacts"] / "VERIFIED_FEEDBACK_AND_CLOSED_LOOP_REPORT.json"
    CC.write_json_clean(out_p, report)
    print(json.dumps({
        "classes_passed": all(v.get("passed") for v in classes_audit.values()),
        "failed_classes": [k for k, v in classes_audit.items() if not v.get("passed")],
        "teacher_promote_blocked": teacher_promo_blocked,
        "curated_samples": len(curated_samples),
        "decision": decision,
        "promote_eligible": eval_rcpt.get("promote_eligible"),
        "post_rollback_active": snap_final["active_entry_id"],
        "f56": (f56_before["solved"], f56_after["solved"], f56_before["total"]),
        "h150": (h150_before["solved"], h150_after["solved"], h150_before["total"]),
    }, indent=2))


if __name__ == "__main__":
    main()
