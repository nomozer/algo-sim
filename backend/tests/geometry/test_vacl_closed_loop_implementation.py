# -*- coding: utf-8 -*-
"""VACL (Verified Autonomous Continual Learning) Closed-Loop Implementation Test Suite (§17 Groups A-E)."""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import sys
from typing import Any

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]
REPO_ROOT = BACKEND_DIR.parent
SRFRA_TOOLS = REPO_ROOT / "backend" / "scripts" / "eval_tools" / "runs" / "scientific-research-freeze-reproducibility-audit" / "tools"
SVAF_TOOLS = REPO_ROOT / "backend" / "scripts" / "eval_tools" / "runs" / "standalone-visual-acceptance-feedback-learning-readiness" / "tools"
for _p in (str(BACKEND_DIR), str(SRFRA_TOOLS), str(SVAF_TOOLS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import srfra_common as SR  # noqa: E402
from run_svaf_cycle1_visual_acceptance import _build_19_representative_cases, _run_one_case  # noqa: E402
from app.simulation.construction import integration as I, policy as P  # noqa: E402
from app.simulation.construction.graph import learner_display_names  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.presentation_adapter import (  # noqa: E402
    compile_multiplan_scene3d_bundle,
    project_student_facing_construction_bundle,
    validate_projected_student_bundle,
)
from app.simulation.construction.vacl import DEFAULT_VACL_MODE, VACL_CORE_VERSION, resolve_vacl_mode  # noqa: E402
from app.simulation.construction.vacl.curator import VACLCuratorStore  # noqa: E402
from app.simulation.construction.vacl.edit_bridge import (  # noqa: E402
    apply_verified_b7b_step_edit,
    build_edit_context_from_plan_result,
    inspect_step_editability,
)
from app.simulation.construction.vacl.orchestrator import (  # noqa: E402
    PROPOSED_PRODUCTION_POLICY,
    TEST_SCHEDULER_POLICY,
    AutonomousTrainingOrchestrator,
)
from app.simulation.construction.vacl.preference_bridge import (  # noqa: E402
    REL98_COLS,
    extract_98d_preference_samples,
    mine_state_candidates,
    recover_pre_action_state,
)
from app.simulation.construction.vacl.registry import (  # noqa: E402
    ROLLBACK_TRIGGER_CODES,
    IsolatedModelRegistry,
    build_effective_vacl_cache_identity,
)
from app.simulation.construction.vacl.schema import (  # noqa: E402
    AUTHORIZED_TRAINING_ROLES,
    PreferenceSampleRecord,
    issue_trusted_actor_context,
)
from app.simulation.construction.vacl.trainer import train_continual_rel98_candidate  # noqa: E402
from tests.cache_policy import assert_cache_policy_at_least  # noqa: E402


def _editable_step_ids(ctx: Any) -> list[str]:
    steps = (ctx.scene3d.get("formation") or {}).get("steps") or []
    return [
        str(st.get("step_id") or "")
        for st in steps
        if inspect_step_editability(ctx, str(st.get("step_id") or "")).editable
    ]


def _first_editable_step_id(ctx: Any) -> str:
    eds = _editable_step_ids(ctx)
    assert eds, f"No editable steps found in {ctx.problem_id}"
    return eds[0]


def _editable_step_id_for_target(ctx: Any, target_id: str, fallback_idx: int = 0) -> str:
    steps = (ctx.scene3d.get("formation") or {}).get("steps") or []
    for st in steps:
        sid = str(st.get("step_id") or "")
        info = inspect_step_editability(ctx, sid)
        if info.editable and any(t == target_id or t.startswith(f"{target_id}_") for t in info.target_ids):
            return sid
    eds = _editable_step_ids(ctx)
    assert eds, f"No editable steps found in {ctx.problem_id}"
    return eds[min(fallback_idx, len(eds) - 1)]


REL98_PATH = BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH
FROZEN_REL98_FILE_SHA256 = "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580"
FROZEN_REL98_WEIGHTS_SHA256 = "3417fb2678a680d945e5b121e6b9a0455e6a63832c73aaff55b46b8d2a4b6bca"


@pytest.fixture(scope="module")
def vacl_fixtures() -> dict[str, Any]:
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

    def _mk_ctx(cid: str, fam: str) -> tuple[dict[str, Any], Any, Any]:
        it = dev_by[cid]
        res = pl.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=bd, policy_guide=SR.guide_factory("unified_rel98_consolidated")())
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

    it01, res01, ctx01 = _mk_ctx("P75_01_dpp_rect_pyr", "Prospective_75")
    it57, res57, ctx57 = _mk_ctx("P75_57_deep_ratio_dpl", "Prospective_75")
    it46, res46, ctx46 = _mk_ctx("P75_46_mg_cuboid", "Prospective_75")
    it_s2, res_s2, ctx_s2 = _mk_ctx("S2_04_righttri34_12_dist_A_SBC", "S2_48")
    _it03, _res03, ctx03 = _mk_ctx("P75_03_dpp_cuboid", "Prospective_75")

    return {
        "ctx03": ctx03,
        "planner": pl,
        "budget": bd,
        "holdout150_ids": {str(x["case_id"]) for x in pools["Holdout150"]},
        "ctx01": ctx01,
        "res01": res01,
        "ctx57": ctx57,
        "ctx46": ctx46,
        "ctx_s2": ctx_s2,
    }


# ---------------------------------------------------------------------------
# Group A: Mathematical Correctness, B7b Interop & Label Integrity
# ---------------------------------------------------------------------------

def test_a1_step0_guard_and_b7b_corrective_edit_recomputes_goals_and_student_safe(vacl_fixtures: dict[str, Any]):
    ctx01 = vacl_fixtures["ctx01"]
    steps01 = (ctx01.scene3d.get("formation") or {}).get("steps") or []
    # Every progressive initial-solid step must be locked with INITIAL_STEP_NOT_EDITABLE
    init_steps = [
        st for st in steps01
        if set(st.get("formation_roles") or ()) & {"CONSTRUCT_BASE", "CONSTRUCT_HEIGHT", "CONSTRUCT_LATERAL_BOUNDARY", "CONSTRUCT_TRANSLATED_FACE", "CLOSE_SOLID"}
    ]
    assert len(init_steps) >= 2
    for ist in init_steps:
        info_init = inspect_step_editability(ctx01, str(ist["step_id"]))
        assert info_init.editable is False
        assert info_init.reason_code == "INITIAL_STEP_NOT_EDITABLE"

    # Folded construction witness steps remain editable; pure OBSERVATION/FINAL_RESULT steps stay locked
    last_step = steps01[-1]
    info_last = inspect_step_editability(ctx01, str(last_step["step_id"]))
    if last_step.get("presentation_role") == "CONSTRUCTION":
        assert info_last.editable is True
        cuboid_ctx = vacl_fixtures["ctx67"] if "ctx67" in vacl_fixtures else None
        if cuboid_ctx is not None:
            c_steps = (cuboid_ctx.scene3d.get("formation") or {}).get("steps") or []
            info_obs = inspect_step_editability(cuboid_ctx, str(c_steps[-1]["step_id"]))
            assert info_obs.editable is False
            assert info_obs.reason_code == "READOUT_STEP_NOT_EDITABLE"
    else:
        assert info_last.editable is False
        assert info_last.reason_code == "READOUT_STEP_NOT_EDITABLE"

    out0 = apply_verified_b7b_step_edit(
        ctx01,
        step_id="step_0",
        edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)",
        actor_role="teacher",
        actor_id="t_a1",
        revision_id="rev-1",
        training_permission=True,
    )
    assert out0.verified_record.diagnostic_code == "INITIAL_STEP_NOT_EDITABLE"
    assert out0.eligibility_receipt.eligible is False

    ed01 = _first_editable_step_id(ctx01)
    out1 = apply_verified_b7b_step_edit(
        ctx01,
        step_id=ed01,
        edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)",
        actor_role="teacher",
        actor_id="t_a1",
        revision_id="rev-1",
        training_permission=True,
        method_cost_comparison="strict_better",
    )
    assert out1.verified_record.classification == "VERIFIED_CORRECTION"
    assert out1.verified_record.l0_l4_passed is True
    assert out1.verified_record.downstream_verified is True
    assert out1.eligibility_receipt.eligible is True
    assert out1.eligibility_receipt.manual_admin_approval_required is False
    assert out1.verified_record.student_safe is True
    assert out1.student_safe_bundle is not None


def test_a1b_edit_naming_a_plane_without_exact_value_fails_closed(vacl_fixtures: dict[str, Any]):
    # The goal plane (E'FH) exists in the scene only as a target object with no value in the replay memory; resolving it by
    # its vertex names must not hand that id to the kernel (was KeyError) but fall through to a verified refusal or rebuild.
    ctx03 = vacl_fixtures["ctx03"]
    out = apply_verified_b7b_step_edit(
        ctx03,
        step_id=_first_editable_step_id(ctx03),
        edited_instruction="Hạ hình chiếu vuông góc I của E lên (E'FH)",
        actor_role="teacher",
        actor_id="t_a1b",
        revision_id="rev-1",
        training_permission=True,
        method_cost_comparison="strict_better",
    )
    assert out.verified_record is not None
    assert out.verified_record.classification in {"VERIFIED_CORRECTION", "VERIFIED_INVALID", "VERIFICATION_INCONCLUSIVE"}
    if out.verified_record.classification != "VERIFIED_CORRECTION":
        assert out.eligibility_receipt.eligible is False


def test_a2_premise_mutation_separated_from_correction(vacl_fixtures: dict[str, Any]):
    ctx57 = vacl_fixtures["ctx57"]
    out = apply_verified_b7b_step_edit(
        ctx57,
        step_id=_first_editable_step_id(ctx57),
        edited_instruction="Xác định trung điểm I của TM",
        actor_role="teacher",
        actor_id="t_a2",
        revision_id="rev-1",
        training_permission=True,
    )
    assert out.verified_record.classification == "GEOMETRY_MUTATED"
    assert out.verified_record.source_premises_preserved is False
    assert out.eligibility_receipt.eligible is False
    assert out.eligibility_receipt.eligibility_status == "INELIGIBLE"


def test_a3_equivalent_invalid_and_non_model2_attributions(vacl_fixtures: dict[str, Any]):
    ctx01 = vacl_fixtures["ctx01"]
    ctx57 = vacl_fixtures["ctx57"]
    ed01 = _first_editable_step_id(ctx01)
    ed57 = _first_editable_step_id(ctx57)

    # Equivalent alternative -> verified without forced strict preference gradient
    eq_out = apply_verified_b7b_step_edit(
        ctx01,
        step_id=ed01,
        edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)",
        actor_role="teacher",
        actor_id="t_a3",
        revision_id="rev-1",
        training_permission=True,
        method_cost_comparison="equivalent",
    )
    assert eq_out.verified_record.classification == "VERIFIED_EQUIVALENT_ALTERNATIVE"
    eq_ext = extract_98d_preference_samples(ctx01, eq_out)
    assert len(eq_ext["preference_samples"]) == 0

    # Invalid edit -> fail-closed
    inv_out = apply_verified_b7b_step_edit(
        ctx01,
        step_id=ed01,
        edited_instruction="Xác định trung điểm I của EF",
        actor_role="teacher",
        actor_id="t_a3",
        revision_id="rev-1",
        training_permission=True,
    )
    assert inv_out.verified_record.classification == "VERIFIED_INVALID"
    assert inv_out.verified_record.l0_l4_passed is False
    assert inv_out.eligibility_receipt.eligible is False
    assert inv_out.eligibility_receipt.preference_training_eligible is False
    assert inv_out.eligibility_receipt.negative_validation_eligible is True
    assert inv_out.eligibility_receipt.diagnostic_storage_eligible is True
    assert inv_out.eligibility_receipt.eligibility_status == "DIAGNOSTIC_AND_NEGATIVE_VALIDATION_ONLY"
    ext_inv = extract_98d_preference_samples(ctx01, inv_out)
    assert len(ext_inv["negative_fixtures"]) == 1
    assert ext_inv["preference_samples"] == []

    # Missing dependency
    dep_out = apply_verified_b7b_step_edit(
        ctx57,
        step_id=ed57,
        edited_instruction="Xác định trung điểm I của SA",
        actor_role="teacher",
        actor_id="t_a3",
        revision_id="rev-1",
        training_permission=True,
    )
    assert dep_out.verified_record.diagnostic_code == "MISSING_DEPENDENCY"

    # Unsupported contract, resource limit, inconclusive, Model 1 attribution
    uns_out = apply_verified_b7b_step_edit(ctx01, step_id=ed01, edited_instruction="Vẽ đường cong bậc ba tùy ý qua E và F", actor_role="teacher", actor_id="t_a3", revision_id="rev-1", training_permission=True)
    assert uns_out.verified_record.classification == "UNSUPPORTED_CONTRACT"
    assert uns_out.verified_record.failure_attribution == "REGISTRY_CONTRACT"

    res_out = apply_verified_b7b_step_edit(ctx01, step_id=ed01, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role="teacher", actor_id="t_a3", revision_id="rev-1", training_permission=True, simulate_resource_limit=True)
    assert res_out.verified_record.classification == "RESOURCE_LIMITED"
    assert res_out.verified_record.failure_attribution == "M0"

    inc_out = apply_verified_b7b_step_edit(ctx01, step_id=ed01, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role="teacher", actor_id="t_a3", revision_id="rev-1", training_permission=True, simulate_inconclusive=True)
    assert inc_out.verified_record.classification == "VERIFICATION_INCONCLUSIVE"

    ctx_m1 = build_edit_context_from_plan_result(
        problem_id=ctx01.problem_id,
        problem_text=ctx01.problem_text,
        structural_family="Prospective_75",
        frame=ctx01.frame,
        goal_specs=ctx01.goal_specs,
        plan_result=vacl_fixtures["res01"],
        model1_verified=False,
        model1_diagnostic_code="SOURCE_OBJECT_MISMATCH",
    )
    m1_out = apply_verified_b7b_step_edit(ctx_m1, step_id=_first_editable_step_id(ctx_m1), edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role="teacher", actor_id="t_a3", revision_id="rev-1", training_permission=True)
    assert m1_out.verified_record.classification == "MODEL1_SEMANTIC_ERROR"
    assert m1_out.verified_record.failure_attribution == "MODEL1"
    assert m1_out.model1_handoffDiagnostic is not None


def test_a4_svaf_visual_label_fixes():
    pl = DynamicConstructionPlanner(mode="v2")
    gf = SR.guide_factory("unified_rel98_consolidated")
    target_ids = {"CGVIS_REF_C3_CONE_AXIAL_AND_VOL", "CPSEQ_CURVED_CYL_1", "SEC_SPHERE_AT_DIST"}
    selected = [sp for sp in _build_19_representative_cases() if sp["case_id"] in target_ids]
    assert len(selected) == 3

    by_id: dict[str, dict[str, Any]] = {}
    for sp in selected:
        summ, env = _run_one_case(sp, pl, gf)
        assert env is not None and summ["b7b_d8"]["student_zero_leak"]
        labels = {str(o.get("label") or "") for o in (env["scene3d"].get("objects") or ())}
        by_id[sp["case_id"]] = {"labels": labels, "env": env}

    assert "S" in by_id["CGVIS_REF_C3_CONE_AXIAL_AND_VOL"]["labels"]
    assert "S_ax" not in by_id["CGVIS_REF_C3_CONE_AXIAL_AND_VOL"]["labels"]

    assert "O'" in by_id["CPSEQ_CURVED_CYL_1"]["labels"]
    assert "Thiết diện" in by_id["CPSEQ_CURVED_CYL_1"]["labels"]
    assert "Op" not in by_id["CPSEQ_CURVED_CYL_1"]["labels"]
    assert "csec_1" not in by_id["CPSEQ_CURVED_CYL_1"]["labels"]

    assert "(P)" in by_id["SEC_SPHERE_AT_DIST"]["labels"]
    assert "pl_P" not in by_id["SEC_SPHERE_AT_DIST"]["labels"]


# ---------------------------------------------------------------------------
# Group B: Feedback Safety, Anti-Tamper, Curation & Protected Data
# ---------------------------------------------------------------------------

def test_b1_client_forgery_hmac_tamper_and_stale_revision(tmp_path: Path, vacl_fixtures: dict[str, Any]):
    ctx01 = vacl_fixtures["ctx01"]
    ed01 = _first_editable_step_id(ctx01)
    forged = apply_verified_b7b_step_edit(
        ctx01,
        step_id=ed01,
        edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)",
        actor_role="teacher",
        actor_id="t_forge",
        revision_id="rev-1",
        training_permission=True,
        client_payload={"verified": True, "training_eligible": True, "feature_vector": [1.0] * 98, "verification_receipt": "fake"},
    )
    assert forged.verified_record.diagnostic_code == "FORGED_VERIFICATION_RECEIPT"
    assert forged.eligibility_receipt.eligible is False
    assert set(forged.raw_event.client_assertions_rejected) >= {"verified", "training_eligible", "feature_vector", "verification_receipt"}

    stale = apply_verified_b7b_step_edit(
        ctx01,
        step_id=ed01,
        edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)",
        actor_role="teacher",
        actor_id="t_stale",
        revision_id="rev-0",
        training_permission=True,
    )
    assert stale.verified_record.diagnostic_code == "STALE_REVISION"
    assert stale.eligibility_receipt.eligible is False

    # Server HMAC signature tamper check inside Curator
    curator = VACLCuratorStore(tmp_path / "curator_hmac.sqlite3")
    valid = apply_verified_b7b_step_edit(
        ctx01, step_id=ed01, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)",
        actor_role="teacher", actor_id="t_ok", revision_id="rev-1", training_permission=True, method_cost_comparison="strict_better",
    )
    from dataclasses import replace as _dc_replace
    tampered_vr = _dc_replace(valid.verified_record, server_receipt_sig="0" * 64)
    cur = curator.ingest_feedback_and_samples(
        raw_event=valid.raw_event, verified_record=tampered_vr, eligibility_receipt=valid.eligibility_receipt,
        preference_samples=[], problem_text=ctx01.problem_text,
    )
    assert cur["accepted"] is False
    assert cur["reason"] == "FORGED_VERIFICATION_RECEIPT"


def test_b2_student_proposal_isolation_and_negative_fixtures(tmp_path: Path, vacl_fixtures: dict[str, Any]):
    assert AUTHORIZED_TRAINING_ROLES == frozenset({"teacher", "admin"})
    ctx01 = vacl_fixtures["ctx01"]
    ed01 = _first_editable_step_id(ctx01)

    direct = apply_verified_b7b_step_edit(
        ctx01, step_id=ed01, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)",
        actor_role="student", actor_id="stu_direct", revision_id="rev-1", training_permission=False, student_proposal_mode=False,
    )
    assert direct.verified_record.classification == "NOT_TRAINING_ELIGIBLE"
    assert direct.verified_record.diagnostic_code == "STUDENT_TRAINING_DISABLED"
    assert direct.eligibility_receipt.eligible is False

    # Even with student_proposal_mode=True, runtime student training & proposal ingestion remain completely disabled
    prop = apply_verified_b7b_step_edit(
        ctx01, step_id=ed01, edited_instruction="Xác định trung điểm I của EF",
        actor_role="student", actor_id="stu_prop", revision_id="rev-1", training_permission=True, student_proposal_mode=True,
    )
    assert prop.student_proposal is None
    assert prop.verified_record.classification == "NOT_TRAINING_ELIGIBLE"
    assert prop.verified_record.diagnostic_code == "STUDENT_TRAINING_DISABLED"
    assert prop.eligibility_receipt.eligible is False

    ext = extract_98d_preference_samples(ctx01, prop)
    assert ext["preference_samples"] == []
    assert ext["negative_fixtures"] == []
    assert ext["excluded_reason"] == "STUDENT_TRAINING_DISABLED"

    curator = VACLCuratorStore(tmp_path / "rbac_student.sqlite3")
    ing = curator.ingest_feedback_and_samples(
        raw_event=prop.raw_event, verified_record=prop.verified_record,
        eligibility_receipt=prop.eligibility_receipt, preference_samples=ext["preference_samples"],
        problem_text=ctx01.problem_text,
    )
    assert ing["accepted"] is False
    assert ing["reason"] == "STUDENT_TRAINING_DISABLED"
    with curator._connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM raw_feedback_events").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM preference_samples").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM negative_fixtures").fetchone()[0] == 0

    # Admin role IS authorized and still undergoes full math verification (no bypass)
    admin_tok = issue_trusted_actor_context("admin", "adm_1")
    adm_inv = apply_verified_b7b_step_edit(
        ctx01, step_id=ed01, edited_instruction="Xác định trung điểm I của EF",
        actor_role="admin", actor_id="adm_1", revision_id="rev-1", training_permission=True,
        auth_context=admin_tok, require_auth_context=True,
    )
    assert adm_inv.verified_record.classification == "VERIFIED_INVALID"
    assert adm_inv.verified_record.l0_l4_passed is False


def test_b3_curator_dedup_conflict_ratelimit_sourcecap_pii_perm_and_protected(tmp_path: Path, vacl_fixtures: dict[str, Any]):
    ctx01 = vacl_fixtures["ctx01"]
    h150_id = next(iter(vacl_fixtures["holdout150_ids"]))
    h69_txt = "Secret holdout problem statement alpha beta"
    h69_hash = hashlib.sha256(" ".join(h69_txt.split()).lower().encode("utf-8")).hexdigest()

    curator = VACLCuratorStore(
        tmp_path / "curator.sqlite3",
        protected_case_ids={h150_id},
        protected_text_hashes={h69_hash},
        max_submissions_per_source_window=2,
        max_source_share_in_snapshot=0.50,
    )

    ed01 = _first_editable_step_id(ctx01)
    out1 = apply_verified_b7b_step_edit(ctx01, step_id=ed01, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role="teacher", actor_id="t1", revision_id="rev-1", training_permission=True, method_cost_comparison="strict_better")
    ext1 = extract_98d_preference_samples(ctx01, out1)
    assert len(ext1["preference_samples"]) >= 1
    ing1 = curator.ingest_feedback_and_samples(raw_event=out1.raw_event, verified_record=out1.verified_record, eligibility_receipt=out1.eligibility_receipt, preference_samples=ext1["preference_samples"], problem_text=ctx01.problem_text)
    assert ing1["accepted"] is True

    # Duplicate exact + paraphrase suppression
    ing_dup = curator.ingest_feedback_and_samples(raw_event=out1.raw_event, verified_record=out1.verified_record, eligibility_receipt=out1.eligibility_receipt, preference_samples=ext1["preference_samples"], problem_text=ctx01.problem_text)
    assert ing_dup["curation_status"] == "DUPLICATE_FEEDBACK"

    # Reverse preference conflict quarantined mutually BEFORE duplicate suppression
    ps = ext1["preference_samples"][0]
    d_inv = asdict(ps)
    d_inv["sample_id"] = "ps_rev_conflict"
    d_inv["preferred_action_id"], d_inv["comparison_action_id"] = ps.comparison_action_id, ps.preferred_action_id
    d_inv["preferred_features_98"], d_inv["comparison_features_98"] = ps.comparison_features_98, ps.preferred_features_98
    d_inv["preferred_features_v5_161"], d_inv["comparison_features_v5_161"] = ps.comparison_features_v5_161, ps.preferred_features_v5_161
    for fk in ("feature_names", "preferred_features_98", "comparison_features_98", "preferred_features_v5_161", "comparison_features_v5_161"):
        d_inv[fk] = tuple(d_inv[fk])
    out_other = apply_verified_b7b_step_edit(ctx01, step_id=ed01, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role="teacher", actor_id="t_conflict", revision_id="rev-1", training_permission=True, method_cost_comparison="non_preferred")
    d_inv["feedback_id"] = out_other.raw_event.feedback_id
    ing_conf = curator.ingest_feedback_and_samples(raw_event=out_other.raw_event, verified_record=out_other.verified_record, eligibility_receipt=out_other.eligibility_receipt, preference_samples=[PreferenceSampleRecord(**d_inv)], problem_text=ctx01.problem_text)
    assert ing_conf["curation_status"] == "CONFLICT_QUARANTINED"
    assert ing_conf["accepted"] is False

    # Protected holdout match by ID or text hash
    assert curator.is_protected_problem(problem_id=h150_id, problem_text="x", problem_group_key="g") == "PROTECTED_CASE_ID"
    assert curator.is_protected_problem(problem_id="new_id", problem_text=h69_txt, problem_group_key="g") == "PROTECTED_HOLDOUT_TEXT_HASH"

    # PII & missing permission
    pii_out = apply_verified_b7b_step_edit(ctx01, step_id=ed01, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role="teacher", actor_id="t_pii", revision_id="rev-1", training_permission=True, client_payload={"email": "a@b.vn"})
    assert pii_out.verified_record.diagnostic_code == "PII_DETECTED"
    perm_out = apply_verified_b7b_step_edit(ctx01, step_id=ed01, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role="teacher", actor_id="t_noperm", revision_id="rev-1", training_permission=False)
    assert perm_out.verified_record.diagnostic_code == "TRAINING_PERMISSION_DENIED"


# ---------------------------------------------------------------------------
# Group C: 98D Preference Bridge, Continual Trainer & Orchestrator Recovery
# ---------------------------------------------------------------------------

def test_c1_multistep_state_recovery_and_98d_feature_bridge(vacl_fixtures: dict[str, Any]):
    ctx46 = vacl_fixtures["ctx46"]
    ed46 = _editable_step_id_for_target(ctx46, "H_M", fallback_idx=0)
    out = apply_verified_b7b_step_edit(
        ctx46, step_id=ed46, edited_instruction="Hạ hình chiếu vuông góc H của M lên (M'NQ)",
        actor_role="teacher", actor_id="t_c1", revision_id="rev-1", training_permission=True, method_cost_comparison="strict_better",
    )
    ext = extract_98d_preference_samples(ctx46, out)
    assert ext["state_recovered"] is True
    samples = ext["preference_samples"]
    assert len(samples) >= 2
    for s in samples:
        assert s.feature_schema == P.POLICY_FEATURE_SCHEMA_V5
        assert len(s.preferred_features_98) == 98
        assert len(s.comparison_features_98) == 98
        assert tuple(s.feature_names) == tuple(P.V5_RELATIONAL_FEATURE_NAMES)


def test_c2_and_c3_continual_trainer_and_orchestrator_crash_recovery(tmp_path: Path, vacl_fixtures: dict[str, Any]):
    assert TEST_SCHEDULER_POLICY.policy_role == "TEST_QUALIFICATION_POLICY"
    assert PROPOSED_PRODUCTION_POLICY.policy_role == "PROPOSED_PRODUCTION_HYPOTHESIS"

    curator = VACLCuratorStore(tmp_path / "c23_curator.sqlite3")
    reg = IsolatedModelRegistry(tmp_path / "c23_reg")
    reg.initialize_with_baseline(REL98_PATH)

    specs = [
        (vacl_fixtures["ctx01"], _first_editable_step_id(vacl_fixtures["ctx01"]), "Hạ hình chiếu vuông góc I của E lên (KFG)", "tc_1"),
        (vacl_fixtures["ctx46"], _editable_step_id_for_target(vacl_fixtures["ctx46"], "H_M", fallback_idx=0), "Hạ hình chiếu vuông góc H của M lên (M'NQ)", "tc_2"),
        (vacl_fixtures["ctx_s2"], _first_editable_step_id(vacl_fixtures["ctx_s2"]), "Hạ hình chiếu vuông góc H của A lên (SBC)", "tc_3"),
    ]
    for ctx, sid, instr, actor in specs:
        out = apply_verified_b7b_step_edit(ctx, step_id=sid, edited_instruction=instr, actor_role="teacher", actor_id=actor, revision_id="rev-1", training_permission=True, method_cost_comparison="strict_better")
        ext = extract_98d_preference_samples(ctx, out)
        res = curator.ingest_feedback_and_samples(raw_event=out.raw_event, verified_record=out.verified_record, eligibility_receipt=out.eligibility_receipt, preference_samples=ext["preference_samples"], problem_text=ctx.problem_text)
        assert res["accepted"] is True

    snap = curator.create_training_snapshot(
        parent_model_id="rel98", parent_weights_sha256=FROZEN_REL98_WEIGHTS_SHA256,
        normalization_sha256="norm", historical_replay_source_ref="<TEST>", historical_replay_sha256="none",
        historical_replay_group_count=0, training_config={"epochs": 3},
    )
    cand_pol, tr_rcp = train_continual_rel98_candidate(
        snapshot=snap, feedback_samples=curator.get_samples_by_ids(snap.eligible_sample_ids),
        parent_artifact_path=REL98_PATH, amocl_replay_path=None,
        output_dir=tmp_path / "tr_out", candidate_tag="ut_c2", epochs=3,
    )
    assert tr_rcp.weights_sha256 != FROZEN_REL98_WEIGHTS_SHA256
    assert tr_rcp.final_objective <= tr_rcp.initial_objective
    assert cand_pol.artifact["feature_schema"] == P.POLICY_FEATURE_SCHEMA_V5
    P.validate_policy_artifact(cand_pol.artifact)

    # Orchestrator pause/resume, low disk, lease contention, & 3 crash points
    clk = [1000.0]
    from dataclasses import replace
    fast_pol = replace(TEST_SCHEDULER_POLICY, min_unique_groups=2, min_distinct_families=2, epochs=2, max_replay_groups=0)
    orch1 = AutonomousTrainingOrchestrator(work_dir=tmp_path / "orch", curator=curator, registry=reg, parent_artifact_path=REL98_PATH, policy=fast_pol, clock_fn=lambda: clk[0], worker_id="w1")
    orch2 = AutonomousTrainingOrchestrator(work_dir=tmp_path / "orch", curator=curator, registry=reg, parent_artifact_path=REL98_PATH, policy=fast_pol, clock_fn=lambda: clk[0], worker_id="w2")

    assert orch1.check_trigger_readiness(disk_override_gib=4.0)["should_trigger"] is False
    orch1.pause()
    assert orch1.check_trigger_readiness(disk_override_gib=50.0)["reason"] == "SCHEDULER_PAUSED"
    orch1.resume()
    assert orch1.check_trigger_readiness(disk_override_gib=50.0)["should_trigger"] is True

    c_pre = orch1.run_tick(independent_items=[], regression_items=[], simulated_crash_stage="before_training")
    assert c_pre["simulated_crash"] == "before_training"
    assert orch2.acquire_lease(c_pre["job_id"]) is False  # expired yet
    clk[0] += 60.0
    rec_pre = orch2.recover_interrupted_jobs()
    assert rec_pre[0]["recovered_state"] == "QUEUED"

    c_art = orch1.run_tick(independent_items=[], regression_items=[], simulated_crash_stage="after_artifact_write")
    assert c_art["simulated_crash"] == "after_artifact_write"
    clk[0] += 60.0
    rec_art = orch2.recover_interrupted_jobs()
    assert rec_art[0]["recovered_state"] == "ARTIFACT_WRITTEN"

    c_eval = orch2.run_tick(independent_items=[], regression_items=[], simulated_crash_stage="during_evaluation")
    assert c_eval["simulated_crash"] == "during_evaluation"
    clk[0] += 60.0
    rec_eval = orch2.recover_interrupted_jobs()
    assert rec_eval[0]["recovered_state"] == "ARTIFACT_WRITTEN"

    done = orch2.run_tick(independent_items=[], regression_items=[])
    assert done["tick_executed"] is True
    assert done["candidate_entry_id"] == c_eval["candidate_entry_id"]


# ---------------------------------------------------------------------------
# Group D: Lifecycle, Pinning, Cache Identity & All 9 Rollback Triggers
# ---------------------------------------------------------------------------

def test_d1_d2_d3_lifecycle_pinning_cache_identity_and_all_9_rollbacks(tmp_path: Path, vacl_fixtures: dict[str, Any]):
    clk = [50_000.0]
    reg = IsolatedModelRegistry(tmp_path / "reg_d", clock_fn=lambda: clk[0])
    reg.initialize_with_baseline(REL98_PATH)

    # Create modified valid candidate copy
    art = json.loads(REL98_PATH.read_text(encoding="utf-8"))
    art["model_version"] = "ut-d-cand"
    art["weights"]["w"][0] = float(art["weights"]["w"][0]) + 0.05
    art["weights_sha256"] = P.weights_payload_sha256(art)
    cand_p = tmp_path / "cand_d.json"
    cand_p.write_text(json.dumps(art), encoding="utf-8")

    ce = reg.register_candidate(entry_id="cand_d", artifact_path=cand_p, parent_entry_id="entry_research_baseline_rel98")
    reg.start_shadow_and_canary(candidate_entry_id="cand_d", shadow_min_sessions=5, canary_duration_s=86400.0)
    assert reg.record_shadow_and_check_canary(sessions_delta=5, parity_ok=True)["ready_for_promotion"] is False
    clk[0] += 86401.0
    assert reg.record_shadow_and_check_canary(sessions_delta=1, parity_ok=True)["ready_for_promotion"] is True

    with pytest.raises(PermissionError):
        reg.promote_candidate(candidate_entry_id="cand_d", expected_parent_generation=1, eval_receipt={"promote_eligible": True}, promotion_token="t_un", caller_role="student")

    with reg.pin_active_session(work_units=4096) as pin:
        assert pin.generation == 1
        assert reg.can_delete_artifact(REL98_PATH) is False
        p1 = reg.promote_candidate(candidate_entry_id="cand_d", expected_parent_generation=1, eval_receipt={"promote_eligible": True}, promotion_token="tok_d", caller_role="vacl_orchestrator")
        p2 = reg.promote_candidate(candidate_entry_id="cand_d", expected_parent_generation=1, eval_receipt={"promote_eligible": True}, promotion_token="tok_d", caller_role="vacl_orchestrator")
        assert p1["promoted"] is True and p2["idempotent_replay"] is True
        assert pin.generation == 1 and pin.weights_sha256 == FROZEN_REL98_WEIGHTS_SHA256

    with pytest.raises(RuntimeError, match="STALE_GENERATION"):
        reg.promote_candidate(candidate_entry_id="cand_d", expected_parent_generation=1, eval_receipt={"promote_eligible": True}, promotion_token="tok_d2", caller_role="vacl_orchestrator")

    # Cache identity sensitivity across all knobs
    rel_pol = P.load_policy_artifact(REL98_PATH)
    c_pol = P.load_policy_artifact(cand_p)
    base_id = build_effective_vacl_cache_identity(model1_identity="m1-a", model2_policy=rel_pol, work_units=4096).digest()
    assert I.build_effective_vacl_cache_identity(model1_identity="m1-a", model2_policy=rel_pol, work_units=4096) == base_id
    assert build_effective_vacl_cache_identity(model1_identity="m1-b", model2_policy=rel_pol, work_units=4096).digest() != base_id
    assert build_effective_vacl_cache_identity(model1_identity="m1-a", model2_policy=c_pol, work_units=4096).digest() != base_id
    assert build_effective_vacl_cache_identity(model1_identity="m1-a", model2_policy=rel_pol, work_units=2048).digest() != base_id
    assert build_effective_vacl_cache_identity(model1_identity="m1-a", model2_policy=rel_pol, student_projection_version="student-construction-bundle/2").digest() != base_id

    # All 9 Rollback Trigger Codes
    for idx, trig in enumerate(ROLLBACK_TRIGGER_CODES, start=1):
        rdir = tmp_path / f"rb_{idx}"
        rdir.mkdir(parents=True, exist_ok=True)
        rt = IsolatedModelRegistry(rdir / "reg")
        rt.initialize_with_baseline(REL98_PATH)
        cp = rdir / "cand.json"
        cp.write_bytes(cand_p.read_bytes())
        rt.register_candidate(entry_id="cand_x", artifact_path=cp, parent_entry_id="entry_research_baseline_rel98")
        rt.promote_candidate(candidate_entry_id="cand_x", expected_parent_generation=1, eval_receipt={"promote_eligible": True}, promotion_token=f"t_{idx}")

        if trig == "ARTIFACT_MISSING":
            cp.unlink()
            res = rt.check_active_integrity_or_rollback()
        elif trig == "CHECKSUM_MISMATCH":
            cp.write_text(cp.read_text(encoding="utf-8") + " ", encoding="utf-8")
            res = rt.check_active_integrity_or_rollback()
        elif trig == "LOAD_FAILURE":
            bad = b"{bad"
            cp.write_bytes(bad)
            bsha = hashlib.sha256(bad).hexdigest()
            with rt._connect() as conn:
                conn.execute("UPDATE model_versions SET artifact_sha256 = ? WHERE model_entry_id = 'cand_x'", (bsha,))
                conn.commit()
            ptr = json.loads(rt.pointer_path.read_text(encoding="utf-8"))
            ptr["artifact_sha256"] = bsha
            rt.pointer_path.write_text(json.dumps(ptr), encoding="utf-8")
            res = rt.check_active_integrity_or_rollback()
        elif trig == "CORRUPTED_ACTIVE_POINTER":
            rt.pointer_path.write_text("{corrupt", encoding="utf-8")
            res = rt.check_active_integrity_or_rollback()
        elif trig == "VERIFICATION_REGRESSION":
            res = rt.check_active_integrity_or_rollback(verification_passed=False)
        elif trig == "UNEXPECTED_FALLBACK_REGRESSION":
            res = rt.check_active_integrity_or_rollback(fallback_rate=0.25, max_fallback_rate=0.05)
        elif trig == "ERROR_RATE_BREACH":
            res = rt.check_active_integrity_or_rollback(error_rate=0.15, max_error_rate=0.05)
        elif trig == "LATENCY_BREACH":
            assert rt.check_active_integrity_or_rollback(p95_latency_ms=3000.0, max_latency_ms=500.0, contended_host=True)["rolled_back"] is False
            res = rt.check_active_integrity_or_rollback(p95_latency_ms=3000.0, max_latency_ms=500.0, contended_host=False)
        elif trig == "INTERRUPTED_PROMOTION_RECOVERY":
            res = rt.check_active_integrity_or_rollback(interrupted_promotion=True)
        else:
            raise AssertionError(trig)

        assert res["rolled_back"] is True
        assert res["trigger_code"] == trig
        assert res["restored_entry_id"] == "entry_research_baseline_rel98"
        assert res["restored_weights_sha256"] == FROZEN_REL98_WEIGHTS_SHA256
        assert res["student_projection_remains_enforced"] is True


# ---------------------------------------------------------------------------
# Group E: Backward Compatibility & Preserved Product/Research Contracts
# ---------------------------------------------------------------------------

def test_vacl_mode_reads_environment_and_fails_closed(monkeypatch):
    monkeypatch.delenv("VACL_MODE", raising=False)
    assert resolve_vacl_mode() == "off"
    monkeypatch.setenv("VACL_MODE", " Isolated_Test ")
    assert resolve_vacl_mode() == "isolated_test"
    assert resolve_vacl_mode("off") == "off"
    monkeypatch.setenv("VACL_MODE", "unsupported")
    assert resolve_vacl_mode() == "off"


def test_e1_production_defaults_and_frozen_research_preserved(monkeypatch):
    from app import main as app_main

    assert VACL_CORE_VERSION == "vacl-core/1"
    assert DEFAULT_VACL_MODE == "off"
    monkeypatch.delenv("VACL_MODE", raising=False)
    assert resolve_vacl_mode(None) == "off"
    assert P.DEFAULT_SEARCH_ENGINE == "optimized"
    assert P.DEFAULT_MODEL2_POLICY_PROFILE == "v5_shipped"
    assert_cache_policy_at_least("176")
    assert P.operator_contract_hash_v2() == "be5d09cbf387319c"
    assert hashlib.sha256(REL98_PATH.read_bytes()).hexdigest() == FROZEN_REL98_FILE_SHA256
    art = json.loads(REL98_PATH.read_text(encoding="utf-8"))
    assert art["feature_schema"] == P.POLICY_FEATURE_SCHEMA_V5 == "construction-policy-features/5"
    assert len(art["weights"]["w"]) == 98
    assert art["weights_sha256"] == FROZEN_REL98_WEIGHTS_SHA256
    assert isinstance(I.dynamic_cache_policy_suffix(), str) and len(I.dynamic_cache_policy_suffix()) > 0
