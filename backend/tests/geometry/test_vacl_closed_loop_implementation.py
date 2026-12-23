# -*- coding: utf-8 -*-
"""VACL (Verified Autonomous Continual Learning) Closed-Loop Implementation Test Suite (§17 Groups A-E)."""
from __future__ import annotations

import copy
from dataclasses import asdict, replace
import hashlib
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
from typing import Any

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]
REPO_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from scripts.eval_tools import benchmark_workloads as SR  # noqa: E402
from scripts.eval_tools.benchmark_workloads import (  # noqa: E402
    build_representative_scene_cases as _build_19_representative_cases,
    run_representative_scene_case as _run_one_case,
)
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
    source_actor_digest,
)
from app.simulation.construction.vacl.trainer import train_continual_rel98_candidate  # noqa: E402
from tests.cache_policy import assert_cache_policy_at_least  # noqa: E402
from tests.conftest_classroom import TEST_PASSWORD, api, login, new_client, register  # noqa: E402, F401
from tests.teacher_corrections import (  # noqa: E402
    CORRECTIONS,
    LIVE_PROBLEM,
    SHARED_FOOT_PROBLEM,
    correction,
    served_plan_context as _served_plan_context,
    teacher_edits,
)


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

    _, out1 = correction(0)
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
        actor_role="teacher", actor_id="t_ok", revision_id="rev-1", training_permission=True,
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

    ctx01, out1 = correction(0)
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
    _, out_other = correction(0, actor_id="t_conflict")
    d_inv["feedback_id"] = out_other.raw_event.feedback_id
    ing_conf = curator.ingest_feedback_and_samples(raw_event=out_other.raw_event, verified_record=out_other.verified_record, eligibility_receipt=out_other.eligibility_receipt, preference_samples=[PreferenceSampleRecord(**d_inv)], problem_text=ctx01.problem_text)
    assert ing_conf["curation_status"] == "CONFLICT_QUARANTINED"
    assert ing_conf["accepted"] is False
    # Neither side is learned while they contradict each other; the conflict ends when one side is withdrawn
    assert ps.sample_id not in {s.sample_id for s in curator.list_eligible_samples()}
    assert "ps_rev_conflict" not in {s.sample_id for s in curator.list_eligible_samples()}
    curator.withdraw_feedback({out_other.raw_event.feedback_id: "EDIT_CANCELLED"})
    assert ps.sample_id in {s.sample_id for s in curator.list_eligible_samples()}

    # Protected holdout match by ID or text hash
    assert curator.is_protected_problem(problem_id=h150_id, problem_text="x", problem_group_key="g") == "PROTECTED_CASE_ID"
    assert curator.is_protected_problem(problem_id="new_id", problem_text=h69_txt, problem_group_key="g") == "PROTECTED_HOLDOUT_TEXT_HASH"

    # PII & missing permission
    ctx01, ed01 = vacl_fixtures["ctx01"], _first_editable_step_id(vacl_fixtures["ctx01"])
    pii_out = apply_verified_b7b_step_edit(ctx01, step_id=ed01, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role="teacher", actor_id="t_pii", revision_id="rev-1", training_permission=True, client_payload={"email": "a@b.vn"})
    assert pii_out.verified_record.diagnostic_code == "PII_DETECTED"
    perm_out = apply_verified_b7b_step_edit(ctx01, step_id=ed01, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role="teacher", actor_id="t_noperm", revision_id="rev-1", training_permission=False)
    assert perm_out.verified_record.diagnostic_code == "TRAINING_PERMISSION_DENIED"


# ---------------------------------------------------------------------------
# Group B4: what live step edits of several teachers mean, and how they reach training
# ---------------------------------------------------------------------------

MIDPOINT_AB = "Xác định trung điểm H của AB, dựng mặt phẳng (α) đi qua H và vuông góc với AB."
MIDPOINT_AB_REPHRASED = "Gọi M là trung điểm của đoạn thẳng AB, dựng mặt phẳng (α) qua M vuông góc AB."
MIDPOINT_CD = "Xác định trung điểm K của CD, dựng mặt phẳng (α) đi qua K và vuông góc với AB."

@pytest.fixture()
def live_runtime(tmp_path: Path, monkeypatch):
    from app.simulation.construction.vacl.runtime import VACLRuntimeService

    monkeypatch.delenv("VACL_MODE", raising=False)
    monkeypatch.setenv("ALGOSIM_VACL_SECRET", "vacl-live-test-hmac-secret-v1")
    return VACLRuntimeService(tmp_path / "vacl_live_state")


def _submit_live(service, *, teacher: str, before: str, after: str, **overrides: Any) -> dict[str, Any]:
    from app.simulation.geometry_functions.step_editor import parse_vietnamese_construction_step

    fields: dict[str, Any] = {
        "feedback_id": f"fb_{hashlib.sha256(f'{teacher}{before}{after}'.encode('utf-8')).hexdigest()[:12]}",
        "revision_id": f"rev-{teacher}-{hashlib.sha256(after.encode('utf-8')).hexdigest()[:8]}",
        "problem_id": "live-problem",
        "problem_group_key": "group-live",
        "step_id": "mp_tt_AB",
        "previous_instruction": before,
        "edited_instruction": after,
        "previous_intent": parse_vietnamese_construction_step(before).to_dict(),
        "edited_intent": parse_vietnamese_construction_step(after).to_dict(),
        "actor_role": "teacher",
        "actor_id": teacher,
        "validation_passed": True,
        "premise_preserved": True,
        "edit_semantic_class": "METHOD_EQUIVALENT_VALID",
        "before_scene_digest": "scene-before",
        "after_scene_digest": f"scene-{hashlib.sha256(after.encode('utf-8')).hexdigest()[:8]}",
    }
    return service.ingest_live_step_edit(**{**fields, **overrides})


def _eligible(service, feedback_id: str) -> bool:
    with service.curator._connect() as conn:
        row = conn.execute("SELECT eligible FROM eligibility_receipts WHERE feedback_id = ?", (feedback_id,)).fetchone()
    return bool(row and row["eligible"])


def test_two_teachers_with_different_valid_methods_are_both_kept(live_runtime):
    base = "Dựng mặt phẳng trung trực (α) của cạnh AB"
    first = _submit_live(live_runtime, teacher="t1", before=base, after=MIDPOINT_AB)
    second = _submit_live(live_runtime, teacher="t2", before=base, after=MIDPOINT_CD)
    assert second["relation_to_prior"] == "ALTERNATIVE_VALID_METHOD"
    assert first["ingested"] is True and second["ingested"] is True
    assert _eligible(live_runtime, first["feedback_id"]) and _eligible(live_runtime, second["feedback_id"])


def test_rewording_the_same_method_is_recognised_even_with_another_point_name(live_runtime):
    base = "Dựng mặt phẳng trung trực (α) của cạnh AB"
    _submit_live(live_runtime, teacher="t1", before=base, after=MIDPOINT_AB)
    reworded = _submit_live(live_runtime, teacher="t2", before=base, after=MIDPOINT_AB_REPHRASED)
    assert reworded["relation_to_prior"] == "EQUIVALENT_PHRASING"


def test_an_opposite_choice_is_noted_and_silences_nobody(live_runtime):
    first = _submit_live(live_runtime, teacher="t1", before=MIDPOINT_CD, after=MIDPOINT_AB)
    second = _submit_live(live_runtime, teacher="t2", before=MIDPOINT_AB_REPHRASED, after=MIDPOINT_CD)
    assert second["relation_to_prior"] == "OPPOSITE_CHOICE"
    assert _eligible(live_runtime, first["feedback_id"]) and _eligible(live_runtime, second["feedback_id"])


def test_the_submission_limit_is_a_daily_window_not_a_lifetime_ban(live_runtime):
    live_runtime.curator.max_submissions_per_source_window = 1
    base = "Dựng mặt phẳng trung trực (α) của cạnh AB"
    assert _submit_live(live_runtime, teacher="t1", before=base, after=MIDPOINT_AB)["ingested"] is True
    over = _submit_live(live_runtime, teacher="t1", before=base, after=MIDPOINT_CD)
    assert (over["reason"], over["ingested"], over["eligibility_status"]) == ("RATE_LIMIT_EXCEEDED", False, "INELIGIBLE")
    with live_runtime.curator._connect() as conn:
        conn.execute("UPDATE raw_feedback_events SET created_at_utc = '2020-01-01T00:00:00+00:00'")
        conn.commit()
    later = _submit_live(live_runtime, teacher="t1", before=base, after=MIDPOINT_CD, feedback_id="fb_next_day")
    assert later["ingested"] is True


def test_refused_and_withdrawn_edits_leave_the_daily_limit_alone_until_the_abuse_cap(live_runtime):
    curator = live_runtime.curator
    curator.max_submissions_per_source_window, curator.max_events_per_source_window = 1, 5
    base = "Dựng mặt phẳng trung trực (α) của cạnh AB"
    for i in range(2):
        _submit_live(live_runtime, teacher="t1", before=base, after=MIDPOINT_AB, feedback_id=f"fb_bad_{i}", validation_passed=False)
        _submit_live(live_runtime, teacher="t1", before=base, after=MIDPOINT_AB, feedback_id=f"fb_undone_{i}")
        live_runtime.revoke_feedback(f"fb_undone_{i}")
    assert _submit_live(live_runtime, teacher="t1", before=base, after=MIDPOINT_CD)["ingested"] is True
    assert _submit_live(live_runtime, teacher="t1", before=base, after=MIDPOINT_AB, validation_passed=False)["reason"] == "RATE_LIMIT_EXCEEDED"


def _edit_on_both_paths(ctx: Any, target_id: str, edited: str) -> tuple[Any, Any]:
    """The live editor's result (or its refusal) and the B7b outcome for the same edit."""
    from app.ai.step_edit_route import execute_step_edit
    from app.simulation.geometry_functions.step_editor import StepEditRefusal

    step = next(s for s in ctx.scene3d["formation"]["steps"] if target_id in s["created_ids"])
    try:
        live: Any = execute_step_edit(
            scene3d=copy.deepcopy(ctx.scene3d), step_id=target_id, step_index=step["step_index"],
            previous_instruction=step["learner_text"], edited_instruction=edited, target_ids=[target_id], absorbed_ids=[])
    except StepEditRefusal as refusal:
        live = refusal
    outcome = apply_verified_b7b_step_edit(
        ctx, step_id=step["step_id"], edited_instruction=edited, actor_role="teacher", actor_id="t1", revision_id="rev-1",
        training_permission=True)
    return live, outcome


@pytest.mark.parametrize("plan_index, target_id, edited", [
    (0, "M_S_C", "Xác định trung điểm I của SA"),       # I is the centre: the midpoint of SA is not
    (0, "O_base", "Gọi O là trung điểm của AB"),         # O carries the axis: it would miss the centre
    (1, "M_S_A", "Lấy M là trung điểm của đoạn CD"),     # M carries the mediator plane: it would miss the centre
])
def test_an_edit_that_loses_the_circumscribed_centre_is_refused_on_both_paths(plan_index, target_id, edited):
    ctx = _served_plan_context(LIVE_PROBLEM, plan_index)
    live, outcome = _edit_on_both_paths(ctx, target_id, edited)
    assert getattr(live, "error_code", live) == "DOWNSTREAM_CIRCUMSCRIBED_SPHERE_BROKEN"
    assert outcome.verified_record.classification == "VERIFIED_INVALID"
    assert outcome.eligibility_receipt.preference_training_eligible is False
    assert extract_98d_preference_samples(ctx, outcome)["preference_samples"] == []


def test_an_edit_that_moves_what_the_problem_asks_about_is_not_a_correction():
    ctx = _served_plan_context(
        "Cho hình lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác đều cạnh 2 và AA' = 3. Tính khoảng cách từ A đến mặt phẳng (A'BC).")
    live, outcome = _edit_on_both_paths(ctx, "mp_target", "Dựng mặt phẳng (A'B'C)")
    assert live["equivalence_info"]["alternative_auxiliary_ids"] == []
    assert outcome.verified_record.classification == "GEOMETRY_MUTATED"
    assert outcome.eligibility_receipt.eligible is False


def test_another_helper_point_with_the_same_result_is_a_valid_method_on_both_paths():
    ctx = _served_plan_context(LIVE_PROBLEM, 1)
    live, outcome = _edit_on_both_paths(ctx, "M_S_A", "Lấy M là trung điểm của đoạn SB")
    info = live["equivalence_info"]
    assert (info["primary_equivalent"], info["mutated_downstream_ids"], info["alternative_auxiliary_ids"]) == (False, [], ["M_S_A"])
    assert outcome.verified_record.classification == "VERIFIED_CORRECTION"
    assert extract_98d_preference_samples(ctx, outcome)["preference_samples"]


REGULAR_BASE_SPHERE_PROBLEM = (
    "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 6, SA vuông góc với (ABC) và SA = 8. "
    "Gọi (S) là mặt cầu ngoại tiếp hình chóp S.ABC. Tính thể tích khối cầu (S).")
BLACK_BOX_FOOT_PROBLEM = (
    "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, SA vuông góc với (ABCD) và SA = 4. "
    "Tính khoảng cách từ C đến mặt phẳng (SBD).")


@pytest.mark.parametrize("problem, plan_index, target_id, edited, learned, reason", [
    # The teacher chooses SB although SC gives a shorter plan: the choice is learned, the shorter plan is not held against it
    (*CORRECTIONS[0], {("op.midpoint_segment(a=S,b=B)", "op.midpoint_segment(a=S,b=A)")}, None),
    # A missing step: the foot on BC comes before the foot on the plane
    (*CORRECTIONS[1], {("op.project_point_to_line(line=ln_B_C,point=A)", "op.project_point_to_plane(plane=mat_SBC,point=A)")}, None),
    # The planner has no such move here: a gap of the planner, not a ranking mistake of Model 2
    (LIVE_PROBLEM, 1, "O_base", "Lấy O là trung điểm của AC; lấy K là trung điểm của BC", set(), "PLANNER_ADMISSION_GAP"),
    (BLACK_BOX_FOOT_PROBLEM, 0, "mp_target", "Lấy O là trung điểm của BD; dựng mặt phẳng (SBD)", set(), "PLANNER_ADMISSION_GAP"),
    # A redundant step: what the plan builds anyway reaches the goal without it
    (SHARED_FOOT_PROBLEM, 1, "M_A", "Bỏ bước này", {("op.project_point_to_plane(plane=mat_SBC,point=A)", "op.project_point_to_line(line=ln_B_C,point=A)")}, None),
    # Here the centre is the midpoint of SC, so the plan does without the midpoint of SA
    (LIVE_PROBLEM, 1, "M_S_A", "Bỏ bước này", {("op.midpoint_segment(a=S,b=C)", "op.midpoint_segment(a=S,b=A)")}, None),
    # Here another midpoint would have to take its place, and the teacher did not say which
    (REGULAR_BASE_SPHERE_PROBLEM, 0, "M_S_A", "Bỏ bước này", set(), "STEP_STILL_NEEDED_FOR_THE_GOAL"),
    # Every continuation still needs the step, or builds the same foot in another way: the report teaches nothing
    (SHARED_FOOT_PROBLEM, 0, "H_A", "Bỏ bước này", set(), "STEP_STILL_NEEDED_FOR_THE_GOAL"),
    (BLACK_BOX_FOOT_PROBLEM, 0, "mp_target", "Bỏ bước này", set(), "STEP_STILL_NEEDED_FOR_THE_GOAL"),
])
def test_model2_learns_what_the_teacher_meant_and_nothing_else(problem, plan_index, target_id, edited, learned, reason):
    ctx = _served_plan_context(problem, plan_index)
    outcome = teacher_edits(ctx, target_id, edited)
    found = extract_98d_preference_samples(ctx, outcome)
    pairs = {(s.preferred_action_id, s.comparison_action_id) for s in found["preference_samples"]}
    assert (pairs, found["excluded_reason"]) == (learned, reason), outcome.verified_record.diagnostic_code


@pytest.mark.parametrize("problem_text, semantic_class", [
    (LIVE_PROBLEM, "METHOD_EQUIVALENT_VALID"),
    (LIVE_PROBLEM.replace("Tính thể tích", "Mặt cầu (S) cắt đáy theo một đường tròn. Tính thể tích"), "METHOD_EQUIVALENT_VALID"),
    (f"{LIVE_PROBLEM} Gọi M là trung điểm của SA.", "PREMISE_MUTATING_EXPLORATORY"),
    (f"{LIVE_PROBLEM} Mặt phẳng (MBC) cắt SD tại N.", "PREMISE_MUTATING_EXPLORATORY"),
    ("", "PREMISE_MUTATING_EXPLORATORY"),
])
def test_a_helper_the_problem_names_is_a_premise_not_a_free_choice(problem_text, semantic_class):
    from app.simulation.geometry_functions.feedback_dataset import classify_edit_semantic_class, problem_names_object

    live, _ = _edit_on_both_paths(_served_plan_context(LIVE_PROBLEM, 1), "M_S_A", "Lấy M là trung điểm của đoạn SB")
    assert classify_edit_semantic_class(
        validation_result=live["validation_result"], execution_result=live,
        problem_defines_target=problem_names_object(problem_text, "M"))[0] == semantic_class


def _submit_model2_step_edit(service, *, teacher: str = "t1", after: str = "Lấy M là trung điểm của đoạn SB", **overrides: Any) -> dict[str, Any]:
    """The edit a teacher makes on the second plan the product serves for `LIVE_PROBLEM`."""
    return _submit_live(service, teacher=teacher, before="Lấy M là trung điểm của đoạn SA", after=after,
                        **{"step_id": "M_S_A", "scene_step_text": "Lấy M là trung điểm của đoạn SA.", "problem_text": LIVE_PROBLEM,
                           **overrides})


def test_a_live_edit_reaches_training_and_only_through_the_server(live_runtime):
    submitted = _submit_model2_step_edit(live_runtime)
    assert submitted["training_extraction"] == "PENDING"
    assert live_runtime.curator.list_eligible_samples() == []

    cycle = live_runtime.run_improvement_cycle(epochs=1)
    assert cycle["executed"] is True, cycle
    assert cycle["eligible_feedback_ids"] == [submitted["feedback_id"]]
    assert cycle["promoted_in_isolated_registry"] is False
    samples = live_runtime.curator.list_eligible_samples()
    assert samples and {len(s.preferred_features_98) for s in samples} == {98}
    assert {s.source_actor_digest for s in samples} == {source_actor_digest("teacher", "t1")}


@pytest.mark.parametrize("error_code, classification, negative", [
    ("UNSUPPORTED_STEP_SYNTAX", "UNSUPPORTED_CONTRACT", False),   # the editor cannot read it; its mathematics is unknown
    ("DOWNSTREAM_CIRCUMSCRIBED_SPHERE_BROKEN", "VERIFIED_INVALID", True),
])
def test_only_a_proven_mistake_is_kept_as_wrong_mathematics(live_runtime, error_code, classification, negative):
    sent = _submit_model2_step_edit(
        live_runtime, after="Lấy M là trung điểm của đoạn CD", validation_passed=False,
        edit_semantic_class="GEOMETRICALLY_INVALID_REFUSED", error_code=error_code)
    assert (sent["classification"], sent["negative_fixture_recorded"], sent["ingested"]) == (classification, negative, False)
    assert sent["recorded_for_diagnostics"] is True
    assert live_runtime.extract_pending_live_samples() == {"extracted": 0, "diagnostic_only": 0}


@pytest.mark.parametrize("sentence, is_report", [
    ("Bỏ bước này", True),
    ("Xóa bước 3.", True),
    ("Loại bỏ điểm M", True),
    ("Bỏ đoạn SM đi", True),
    ("Bỏ bước này vì thừa", True),
    ("Xóa bước dựng mặt phẳng trung trực (α) vì không cần thiết", True),
    ("Bỏ bước này vì hình vẽ sai vị trí điểm M", False),
    ("Xóa bước này vì đề cho SA = 9 chứ không phải 8", False),
    ("Bỏ điểm M và lấy N là trung điểm của SB", False),
    ("Bỏ điểm M rồi lấy N là trung điểm của SB", False),
    ("Bỏ điểm M. Lấy N là trung điểm của SB", False),
    ("Bỏ điểm M, dùng N là trung điểm của SB", False),
])
def test_only_a_bare_request_to_drop_the_step_is_a_redundancy_report(sentence, is_report):
    from app.simulation.geometry_functions.step_editor import is_step_deletion_request

    assert is_step_deletion_request(sentence) is is_report
    if not is_report:
        ctx = _served_plan_context(SHARED_FOOT_PROBLEM, 1)
        outcome = teacher_edits(ctx, "M_A", sentence)
        assert extract_98d_preference_samples(ctx, outcome)["preference_samples"] == []


NAMES = str.maketrans("ABCS", "NPQM")


@pytest.mark.parametrize("other, same", [
    (SHARED_FOOT_PROBLEM.translate(NAMES).replace("Qho", "Cho"), True),
    (SHARED_FOOT_PROBLEM.replace("cạnh 2", "cạnh 4").replace("SA = 3", "SA = 6"), True),
    (SHARED_FOOT_PROBLEM.replace("cạnh 2", "cạnh 2a").replace("SA = 3", "SA = 3a"), True),
    (SHARED_FOOT_PROBLEM.replace("SA = 3", "SA = 4"), False),
    (SHARED_FOOT_PROBLEM.replace("từ A đến mặt phẳng (SBC)", "từ B đến mặt phẳng (SAC)"), False),
])
def test_a_problem_under_other_names_or_in_another_size_is_the_same_problem(other, same):
    key = _served_plan_context(SHARED_FOOT_PROBLEM).problem_group_key
    assert (_served_plan_context(other).problem_group_key == key) is same


def _lesson(sample, number: int, problem: str):
    """`sample` as another lesson: what Model 2 sees of it depends on `number` only."""
    return replace(sample, sample_id=f"ps_{number}_{problem}", problem_group_key=problem,
                   preferred_features_98=(float(number), *sample.preferred_features_98[1:]))


def test_copies_of_a_lesson_are_never_taught_in_one_problem_and_judged_in_another():
    from app.simulation.construction.vacl.runtime import _held_out_feedback

    ctx, outcome = correction(1)
    sample, = extract_98d_preference_samples(ctx, outcome)["preference_samples"]
    lessons = {n: [_lesson(sample, n, f"problem-{n}-{copy}") for copy in range(10)] for n in range(40)}
    held = _held_out_feedback([s for copies in lessons.values() for s in copies])
    ids = [set(group["sample_ids"]) for group in held]
    assert 2 <= len(held) <= 16
    assert all(any(group == {s.sample_id for s in copies} for copies in lessons.values()) for group in ids)
    assert {len(group["preference_pairs"]) for group in held} == {1}  # ten copies are one judgement, not ten
    # A new lesson does not move the others to the other side
    more = _held_out_feedback([_lesson(sample, 99, "problem-99"), *(s for copies in lessons.values() for s in copies)])
    assert [group for group in map(lambda g: set(g["sample_ids"]), more) if "ps_99_problem-99" not in group] == ids
    # Two lessons on one problem stay together
    pair = [_lesson(sample, 1000 + n, f"both-{n // 2}") for n in range(60)]
    assert {len(group["sample_ids"]) for group in _held_out_feedback(pair)} == {2}


def test_a_candidate_is_judged_on_lessons_it_was_not_taught(live_runtime, monkeypatch):
    from app.simulation.construction.vacl import runtime as runtime_mod
    from app.simulation.construction.vacl.evaluator import PreregisteredEvaluationPolicy, evaluate_champion_vs_challenger

    taught = {index: correction(index, actor_id=f"t{index}") for index in range(1, len(CORRECTIONS))}
    prisms = {outcome.verified_record.feedback_id for index, (_, outcome) in taught.items() if index in (2, 4)}
    monkeypatch.setattr(runtime_mod, "_judges_candidates", lambda sample: sample.feedback_id in prisms)
    for ctx, out in taught.values():
        live_runtime.curator.ingest_feedback_and_samples(
            raw_event=out.raw_event, verified_record=out.verified_record, eligibility_receipt=out.eligibility_receipt,
            preference_samples=extract_98d_preference_samples(ctx, out)["preference_samples"], problem_text=ctx.problem_text)
    cycle = live_runtime.run_improvement_cycle()
    ranking, gates = cycle["eval_receipt"]["preference_ranking_eval"], cycle["eval_receipt"]["learning_gates"]
    # Pyramids teach, prisms judge: the champion ranks the teacher's way last there, the candidate first
    assert (ranking["champion"]["groups"], ranking["champion"]["pair_acc"], ranking["candidate"]["pair_acc"]) == (1, 0.0, 1.0)
    assert cycle["train_receipt"]["feedback_samples_count"] == len(taught) - len(prisms)
    # One lesson is no evidence yet, so the champion stays; enough of them would count
    assert gates["L1_meaningful_gain_on_independent_eval"] is False
    judged = live_runtime.run_improvement_cycle(eval_policy=PreregisteredEvaluationPolicy(min_pref_groups=1))
    assert judged["eval_receipt"]["decision"] == "PROMOTE_ELIGIBLE", judged["eval_receipt"]["rejection_reason"]
    assert judged["promoted_in_isolated_registry"] is False  # only an administrator promotes

    # Whatever else a model gains, it may not rank the teachers' choices worse than the model it replaces
    independent, regression = runtime_mod._builtin_disjoint_eval_cohorts()
    better = P.load_policy_artifact(live_runtime.state_dir / "candidates" / judged["train_receipt"]["artifact_path"])
    worse = evaluate_champion_vs_challenger(
        champion_policy=better, champion_entry_id="better", candidate_policy=P.load_policy_artifact(REL98_PATH), candidate_entry_id="worse",
        independent_items=independent, regression_items=regression,
        independent_preference_groups=runtime_mod._held_out_feedback(live_runtime.curator.list_eligible_samples()))
    assert worse["learning_gates"]["L6_teachers_choices_ranked_no_worse"] is False


def test_pending_live_edits_survive_a_restart_and_withdrawal_removes_them(live_runtime):
    from app.simulation.construction.vacl.runtime import VACLRuntimeService

    kept = _submit_model2_step_edit(live_runtime)
    restarted = VACLRuntimeService(live_runtime.state_dir)
    assert restarted.extract_pending_live_samples()["extracted"] == 1
    assert restarted.extract_pending_live_samples() == {"extracted": 0, "diagnostic_only": 0}
    assert restarted.revoke_feedback(kept["feedback_id"], reason="EDIT_CANCELLED") is True
    assert restarted.curator.list_eligible_samples() == []
    assert restarted.run_improvement_cycle(epochs=1)["reason"] == "NO_ELIGIBLE_PREFERENCE_SAMPLES"


def test_a_withdrawn_live_edit_is_never_extracted(live_runtime):
    submitted = _submit_model2_step_edit(live_runtime)
    live_runtime.revoke_feedback(submitted["feedback_id"])
    assert live_runtime.extract_pending_live_samples() == {"extracted": 0, "diagnostic_only": 0}
    assert live_runtime.curator.list_eligible_samples() == []


@pytest.mark.parametrize("overrides, reason", [
    ({"problem_text": ""}, "PROBLEM_TEXT_MISSING"),
    ({"problem_text": f"{LIVE_PROBLEM} Liên hệ co.giao@example.test"}, "PROBLEM_TEXT_HAS_PII"),
    ({"has_earlier_edits": True}, "EARLIER_EDIT_IN_SESSION"),
])
def test_a_live_edit_without_enough_data_stays_diagnostic(live_runtime, overrides, reason):
    submitted = _submit_model2_step_edit(live_runtime, **overrides)
    assert (submitted["training_extraction"], submitted["training_extraction_reason"]) == ("DIAGNOSTIC_ONLY", reason)
    assert live_runtime.extract_pending_live_samples() == {"extracted": 0, "diagnostic_only": 0}


@pytest.mark.parametrize("overrides", [
    {"step_id": "td_cau_sph_1_1"},
    {"scene_step_text": "Lấy M là trung điểm của đoạn BD."},
    {"problem_text": "Cho tam giác ABC. Hãy kể một câu chuyện."},
    {"after": "Gọi M là trung điểm của SA"},
    {"after": "Lấy M là trung điểm của đoạn CD"},
])
def test_a_live_edit_outside_the_model2_decision_stays_diagnostic(live_runtime, overrides):
    assert _submit_model2_step_edit(live_runtime, **overrides)["training_extraction"] == "PENDING"
    assert live_runtime.extract_pending_live_samples() == {"extracted": 0, "diagnostic_only": 1}
    assert live_runtime.curator.list_eligible_samples() == []


def test_a_withdrawn_suggestion_can_be_submitted_again(live_runtime):
    first = _submit_model2_step_edit(live_runtime)
    live_runtime.revoke_feedback(first["feedback_id"])
    again = _submit_model2_step_edit(live_runtime, feedback_id="fb_again", revision_id="rev-again")
    assert (again["ingested"], again["training_extraction"]) == (True, "PENDING")


def test_the_same_suggestion_sent_many_times_at_once_counts_once(live_runtime):
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(
            lambda i: _submit_model2_step_edit(live_runtime, feedback_id=f"fb_replay_{i}", revision_id=f"rev-replay-{i}"), range(8)))
    assert all(r["ingested"] for r in results)
    live_runtime.extract_pending_live_samples()
    assert len({s.feedback_id for s in live_runtime.curator.list_eligible_samples()}) == 1


@pytest.mark.parametrize("withdraw_before_extraction", [True, False])
def test_the_same_edit_of_another_teacher_counts_once_the_first_is_withdrawn(live_runtime, withdraw_before_extraction):
    first = _submit_model2_step_edit(live_runtime)
    second = _submit_model2_step_edit(live_runtime, teacher="t2")
    if not withdraw_before_extraction:
        live_runtime.extract_pending_live_samples()
        assert {s.feedback_id for s in live_runtime.curator.list_eligible_samples()} == {first["feedback_id"]}
    live_runtime.revoke_feedback(first["feedback_id"])
    live_runtime.extract_pending_live_samples()
    assert {s.feedback_id for s in live_runtime.curator.list_eligible_samples()} == {second["feedback_id"]}


def test_feedback_that_cannot_be_learned_from_does_not_block_the_same_edit_from_another_teacher(live_runtime):
    _submit_model2_step_edit(live_runtime, has_earlier_edits=True)
    clean = _submit_model2_step_edit(live_runtime, teacher="t2")
    live_runtime.extract_pending_live_samples()
    assert {s.feedback_id for s in live_runtime.curator.list_eligible_samples()} == {clean["feedback_id"]}


def test_a_claimed_opposite_edit_cannot_remove_another_teachers_samples(live_runtime):
    honest = _submit_model2_step_edit(live_runtime)
    # Sends the plan's own step back unchanged, claiming that it used to say what the other teacher wrote
    _submit_live(live_runtime, teacher="t2", before="Lấy M là trung điểm của đoạn SB", after="Lấy M là trung điểm của đoạn SA",
                 step_id="M_S_A", scene_step_text="Lấy M là trung điểm của đoạn SB.", problem_text=LIVE_PROBLEM)
    live_runtime.extract_pending_live_samples()
    assert {s.feedback_id for s in live_runtime.curator.list_eligible_samples()} == {honest["feedback_id"]}


def test_a_live_edit_is_stored_with_its_problem_or_not_at_all(live_runtime):
    import sqlite3

    with live_runtime.curator._connect() as conn:
        conn.execute("DROP TABLE live_edit_sources")
        conn.commit()
    with pytest.raises(sqlite3.OperationalError):
        _submit_model2_step_edit(live_runtime)
    live_runtime.curator._init_schema()
    assert live_runtime.curator.eligible_pool_summary()["total_raw_events"] == 0
    assert _submit_model2_step_edit(live_runtime)["training_extraction"] == "PENDING"


def _force_gate_open(monkeypatch, during_evaluation=lambda: None) -> None:
    """Only timing is under test: the evaluation always passes, after `during_evaluation` ran."""
    from app.simulation.construction.vacl import runtime as runtime_mod

    real = runtime_mod.evaluate_champion_vs_challenger

    def _evaluate(**kwargs: Any) -> dict[str, Any]:
        receipt = real(**kwargs)
        during_evaluation()
        return {**receipt, "promote_eligible": True, "decision": "PROMOTE_ELIGIBLE", "rejection_reason": None}

    monkeypatch.setattr(runtime_mod, "evaluate_champion_vs_challenger", _evaluate)


@pytest.mark.parametrize("happens, reason", [
    (lambda service, fb: service.revoke_feedback(fb), "FEEDBACK_CHANGED_DURING_CYCLE"),
    (lambda service, fb: service.rollback_active(), "STALE_GENERATION"),
])
def test_nothing_is_promoted_when_its_ground_moved_during_the_cycle(live_runtime, monkeypatch, happens, reason):
    fb = _submit_model2_step_edit(live_runtime)["feedback_id"]
    _force_gate_open(monkeypatch, lambda: happens(live_runtime, fb))
    cycle = live_runtime.run_improvement_cycle(epochs=1, allow_promote=True)
    assert (cycle["promoted_in_isolated_registry"], cycle["lifecycle_decision"]["reason"]) == (False, reason)
    assert cycle["verified_improvement_achieved"] is False
    snapshot = live_runtime.registry.status_snapshot()
    assert snapshot["active_entry_id"] == snapshot["research_baseline"]["model_entry_id"]


def test_the_same_feedback_is_not_promoted_twice(live_runtime, monkeypatch):
    _submit_model2_step_edit(live_runtime)
    _force_gate_open(monkeypatch)
    assert live_runtime.run_improvement_cycle(epochs=1, allow_promote=True)["promoted_in_isolated_registry"] is True
    again = live_runtime.run_improvement_cycle(epochs=1, allow_promote=True)
    assert (again["executed"], again["reason"]) == (False, "NO_NEW_FEEDBACK_SINCE_PROMOTION")


@pytest.mark.parametrize("damage", ["feedback_store_lost", "model_file_unreadable"])
def test_a_model_whose_lessons_cannot_be_checked_does_not_stay_active(live_runtime, monkeypatch, damage):
    _submit_model2_step_edit(live_runtime)
    _force_gate_open(monkeypatch)
    assert live_runtime.run_improvement_cycle(epochs=1, allow_promote=True)["promoted_in_isolated_registry"] is True
    if damage == "feedback_store_lost":
        with live_runtime.curator._connect() as conn:
            conn.execute("DELETE FROM training_snapshots")
            conn.commit()
    else:
        Path(live_runtime.registry.status_snapshot()["active"]["artifact_path"]).write_text("{broken", encoding="utf-8")
    assert live_runtime.run_improvement_cycle(epochs=1)["executed"] is True
    assert live_runtime.registry.status_snapshot()["active_entry_id"] == "entry_research_baseline_rel98"


def test_a_passing_failure_does_not_lose_the_edit_and_a_lasting_one_does_not_come_back_for_ever(live_runtime, monkeypatch):
    from app.simulation.construction.vacl import runtime as runtime_mod

    def _out_of_memory(*_: Any, **__: Any):
        raise MemoryError

    for repaired in (True, False):
        _submit_model2_step_edit(live_runtime, teacher=f"t{repaired}")
        with monkeypatch.context() as broken:
            broken.setattr(runtime_mod.DynamicConstructionPlanner, "plan", _out_of_memory)
            assert live_runtime.extract_pending_live_samples() == {"extracted": 0, "diagnostic_only": 0}
            if not repaired:
                assert live_runtime.extract_pending_live_samples() == {"extracted": 0, "diagnostic_only": 1}
        assert live_runtime.extract_pending_live_samples()["extracted"] == int(repaired)


def test_a_source_over_its_limit_leaves_one_note_not_one_per_message(live_runtime):
    live_runtime.curator.max_events_per_source_window = 2
    for i in range(8):
        _submit_model2_step_edit(live_runtime, feedback_id=f"fb_flood_{i}", revision_id=f"rev-flood-{i}")
    summary = live_runtime.curator.eligible_pool_summary()
    assert (summary["total_raw_events"], summary["quarantined_count"]) == (2, 1)


def test_only_the_last_rejected_models_are_kept_on_disk(live_runtime):
    from app.simulation.construction.vacl.evaluator import PreregisteredEvaluationPolicy

    _submit_model2_step_edit(live_runtime)
    for _ in range(4):
        live_runtime.run_improvement_cycle(epochs=1, eval_policy=PreregisteredEvaluationPolicy(max_retained_rejections=2))
    assert len(list((live_runtime.state_dir / "candidates").glob("*.json"))) == 2


def test_a_model_trained_on_withdrawn_feedback_does_not_stay_active(live_runtime, monkeypatch):
    first = _submit_model2_step_edit(live_runtime)
    _force_gate_open(monkeypatch)
    promoted = live_runtime.run_improvement_cycle(epochs=1, allow_promote=True)
    assert promoted["promoted_in_isolated_registry"] is True
    live_runtime.revoke_feedback(first["feedback_id"])
    second = _submit_model2_step_edit(live_runtime, teacher="t2")
    cycle = live_runtime.run_improvement_cycle(epochs=1)
    assert cycle["eligible_feedback_ids"] == [second["feedback_id"]]
    assert cycle["train_receipt"]["parent_weights_sha256"] == FROZEN_REL98_WEIGHTS_SHA256
    assert cycle["active_entry_id_after"] == "entry_research_baseline_rel98"


def test_withdrawing_much_feedback_is_one_step_and_touches_only_its_problems(live_runtime, monkeypatch):
    for i in range(6):
        _submit_model2_step_edit(live_runtime, feedback_id=f"fb_many_{i}", revision_id=f"rev-many-{i}")
    other = _submit_model2_step_edit(live_runtime, teacher="t2")
    live_runtime.extract_pending_live_samples()
    settled: list[set[str]] = []
    real = VACLCuratorStore._settle_samples
    monkeypatch.setattr(VACLCuratorStore, "_settle_samples", lambda self, conn, groups: (settled.append(set(groups)), real(self, conn, groups))[1])
    live_runtime.withdraw_actors(["t1"])
    assert len(settled) == 1 and len(settled[0]) == 1
    assert {s.feedback_id for s in live_runtime.curator.list_eligible_samples()} == {other["feedback_id"]}


@pytest.fixture()
def live_api(api, monkeypatch, tmp_path):  # noqa: F811
    """A teacher and an administrator on the real API, and the teacher's edit of one step."""
    from app.accounts import router as accounts_router, service as accounts_service
    from app.simulation.construction.vacl.runtime import reset_vacl_runtime_cache

    monkeypatch.delenv("VACL_MODE", raising=False)
    monkeypatch.setenv("VACL_STATE_DIR", str(tmp_path / "vacl_state"))
    monkeypatch.setenv("ALGOSIM_VACL_SECRET", "vacl-live-test-hmac-secret-v1")
    reset_vacl_runtime_cache()
    with accounts_router.SessionLocal() as db:
        accounts_service.upsert_or_rotate_admin_credentials(db, password=TEST_PASSWORD, email="admin@example.test", create_if_missing=True)
        db.commit()
    teacher, admin = new_client(api), new_client(api)
    who = register(teacher, email="teacher@example.test", name="Giáo viên", role="teacher", teacher_code="MA-GIAO-VIEN-TEST")
    assert login(admin, email="admin@example.test").status_code == 200

    session = f"vacl-{tmp_path.name}"  # the router remembers cancelled requests of a session in memory

    def edit(text: str, request_id: str, status: int = 200, problem: str = LIVE_PROBLEM, target_id: str = "M_S_A") -> dict[str, Any]:
        scene3d = _served_plan_context(problem, 1).scene3d
        step = next(s for s in scene3d["formation"]["steps"] if target_id in s["created_ids"])
        sent = teacher.post("/api/simulation/steps/edit", json={
            "session_id": session, "problem_key": "live", "step_id": target_id, "step_index": step["step_index"],
            "client_request_id": request_id, "previous_instruction": step["learner_text"], "edited_instruction": text,
            "target_ids": [target_id], "problem_text": problem, "scene3d": scene3d})
        assert sent.status_code == status, sent.text
        return sent.json()

    yield SimpleNamespace(teacher=teacher, admin=admin, teacher_id=who.json()["user"]["id"], session=session, edit=edit)
    reset_vacl_runtime_cache()


@pytest.mark.parametrize("ending", ["rejected", "cancelled"])
def test_a_report_of_a_redundant_step_is_learned_until_it_is_withdrawn(live_api, ending):
    from app.simulation.construction.vacl.runtime import get_vacl_runtime

    sent = live_api.edit("Bỏ bước này", "r1", 422, SHARED_FOOT_PROBLEM, "M_A")["vacl_ingestion"]
    assert (sent["classification"], sent["training_extraction"]) == ("REDUNDANT_STEP_REPORT", "PENDING")
    cycle = live_api.admin.post("/api/simulation/vacl/cycles/run", json={"epochs": 1})
    assert cycle.status_code == 200, cycle.text
    assert cycle.json()["eligible_feedback_ids"] == [sent["feedback_id"]]
    assert {s.pair_evidence_kind for s in get_vacl_runtime().curator.list_eligible_samples()} == {"VERIFIED_STEP_NOT_NEEDED"}

    if ending == "rejected":
        withdrawn = live_api.admin.post(f"/api/simulation/feedback/{sent['feedback_id']}/approve", json={"approved": False})
    else:
        withdrawn = live_api.teacher.post("/api/simulation/steps/cancel", json={"session_id": live_api.session, "client_request_id": "r1"})
    assert withdrawn.status_code == 200, withdrawn.text
    assert not _eligible(get_vacl_runtime(), sent["feedback_id"])  # at once, not at the next cycle
    cycle = live_api.admin.post("/api/simulation/vacl/cycles/run", json={"epochs": 1})
    assert (cycle.status_code, cycle.json()["detail"]) == (422, "NO_ELIGIBLE_PREFERENCE_SAMPLES")


def test_a_correction_sent_without_an_edit_session_can_be_withdrawn_by_its_teacher(live_api, api):  # noqa: F811
    from app.ai.local_geometry_parser import parse_geometry_problem_locally
    from app.simulation.construction.vacl.runtime import get_vacl_runtime

    sent = live_api.teacher.post("/api/simulation/vacl/feedback/b7b-edit", json={
        "problem_id": "x1", "problem_text": SHARED_FOOT_PROBLEM, "edited_instruction": CORRECTIONS[1][3],
        "raw_facts_payload": parse_geometry_problem_locally(SHARED_FOOT_PROBLEM).payload}).json()
    assert _eligible(get_vacl_runtime(), sent["feedback_id"]), sent
    other = new_client(api)
    register(other, email="other@example.test", name="Giáo viên khác", role="teacher", teacher_code="MA-GIAO-VIEN-TEST")
    withdraw = f"/api/simulation/feedback/{sent['feedback_id']}/approve"
    assert other.post(withdraw, json={"approved": False}).status_code == 404
    assert _eligible(get_vacl_runtime(), sent["feedback_id"])
    assert live_api.teacher.post(withdraw, json={"approved": False}).status_code == 200
    assert not _eligible(get_vacl_runtime(), sent["feedback_id"])


def test_an_edit_replaced_while_its_model_is_evaluated_is_not_promoted(live_api, monkeypatch):
    live_api.edit("Lấy M là trung điểm của đoạn SB", "r1")
    _force_gate_open(monkeypatch, lambda: live_api.edit("Lấy M là trung điểm của đoạn SA", "r2"))
    cycle = live_api.admin.post("/api/simulation/vacl/cycles/run", json={"epochs": 1, "allow_promote": True})
    assert cycle.status_code == 200, cycle.text
    assert (cycle.json()["promoted_in_isolated_registry"], cycle.json()["lifecycle_decision"]["reason"]) == (
        False, "FEEDBACK_CHANGED_DURING_CYCLE")


def test_an_edit_saved_while_a_cycle_checks_the_older_ones_is_kept(live_api, monkeypatch):
    from app.simulation import step_edit_router
    from app.simulation.construction.vacl.runtime import get_vacl_runtime

    saved: list[dict[str, Any]] = []
    real = step_edit_router.actor_digests

    def _during_the_check(actor_id: str) -> set[str]:
        if not saved:
            saved.append({})  # the edit itself must not come back here
            saved[0] = live_api.edit("Lấy M là trung điểm của đoạn SB", "r1")
        return real(actor_id)

    monkeypatch.setattr(step_edit_router, "actor_digests", _during_the_check)
    live_api.admin.post("/api/simulation/vacl/cycles/run", json={"epochs": 1})
    assert saved and _eligible(get_vacl_runtime(), saved[0]["feedback_id"])


def test_a_new_signing_secret_does_not_erase_what_teachers_sent(live_api, monkeypatch):
    """Without a fixed secret every restart of a development server has a new one."""
    from app.simulation.construction.vacl.runtime import reset_vacl_runtime_cache

    sent = live_api.edit("Lấy M là trung điểm của đoạn SB", "r1")
    monkeypatch.setenv("ALGOSIM_VACL_SECRET", "vacl-live-test-hmac-secret-v2")
    reset_vacl_runtime_cache()
    cycle = live_api.admin.post("/api/simulation/vacl/cycles/run", json={"epochs": 1})
    assert cycle.status_code == 200, cycle.text
    assert cycle.json()["eligible_feedback_ids"] == [sent["feedback_id"]]


@pytest.mark.parametrize("bulk", [False, True])
def test_an_account_that_could_not_be_deleted_keeps_its_feedback(live_api, bulk):
    from sqlalchemy import event
    from sqlalchemy.exc import IntegrityError
    from sqlalchemy.orm import Session

    from app.persistence.classroom_models import User
    from app.simulation.construction.vacl.runtime import get_vacl_runtime

    sent = live_api.edit("Lấy M là trung điểm của đoạn SB", "r1")

    def _still_linked(session, *_):
        if any(isinstance(row, User) for row in session.deleted):
            raise IntegrityError("DELETE FROM users", {}, Exception("still linked"))

    event.listen(Session, "before_flush", _still_linked)
    try:
        refused = (
            live_api.admin.post("/api/admin/users/bulk", json={"action": "delete", "userIds": [live_api.teacher_id]})
            if bulk
            else live_api.admin.delete(f"/api/admin/users/{live_api.teacher_id}")
        )
    finally:
        event.remove(Session, "before_flush", _still_linked)
    assert refused.status_code == 409, refused.text
    assert live_api.teacher.get("/api/auth/me").status_code == 200
    assert _eligible(get_vacl_runtime(), sent["feedback_id"])


@pytest.mark.parametrize("ending", ["rejected", "cancelled_while_off", "edited_again", "account_deleted", "account_deleted_while_off"])
def test_feedback_that_no_longer_stands_is_never_trained_on(live_api, monkeypatch, ending):
    from app.simulation.construction.vacl.runtime import get_vacl_runtime

    teacher, admin, edit = live_api.teacher, live_api.admin, live_api.edit
    first = edit("Lấy M là trung điểm của đoạn SB", "r1")
    assert first["vacl_ingestion"]["training_extraction"] == "PENDING"
    approve = f"/api/simulation/feedback/{first['feedback_id']}/approve"
    if ending == "rejected":
        assert admin.post(approve, json={"approved": False}).status_code == 200
    elif ending == "cancelled_while_off":
        monkeypatch.setenv("VACL_MODE", "off")
        assert teacher.post("/api/simulation/steps/cancel", json={"session_id": live_api.session, "client_request_id": "r1"}).json()["rolled_back_commit"]
        monkeypatch.delenv("VACL_MODE")
        assert admin.post(approve, json={"approved": True, "promote_to_training": True}).status_code == 422
    elif ending == "edited_again":
        edit("Lấy M là trung điểm của đoạn SA", "r2")
    elif ending == "account_deleted_while_off":
        with get_vacl_runtime().curator._connect() as conn:  # the other intake path has no row in the main database
            conn.execute("UPDATE raw_feedback_events SET source_kind = 'b7b_step_edit'")
            conn.commit()
        monkeypatch.setenv("VACL_MODE", "off")
        assert admin.delete(f"/api/admin/users/{live_api.teacher_id}").status_code == 200
        monkeypatch.delenv("VACL_MODE")
    else:
        assert admin.delete(f"/api/admin/users/{live_api.teacher_id}").status_code == 200
        with get_vacl_runtime().curator._connect() as conn:  # gone at once, not at the next cycle
            assert conn.execute("SELECT COUNT(*) FROM live_edit_sources WHERE problem_text != ''").fetchone()[0] == 0

    cycle = admin.post("/api/simulation/vacl/cycles/run", json={"epochs": 1})
    assert (cycle.status_code, cycle.json()["detail"]) == (422, "NO_ELIGIBLE_PREFERENCE_SAMPLES")
    with get_vacl_runtime().curator._connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM live_edit_sources WHERE problem_text != ''").fetchone()[0] == 0


def test_a_teacher_never_waits_for_a_running_training_cycle(live_runtime):
    from concurrent.futures import ThreadPoolExecutor

    # The lock is re-entrant, so the cycle must be held by another thread than the one that submits
    with live_runtime._cycle_lock, ThreadPoolExecutor(1) as pool:
        assert pool.submit(_submit_model2_step_edit, live_runtime).result(timeout=20)["ingested"] is True


def test_a_live_edit_on_a_protected_problem_text_writes_nothing(live_runtime):
    live_runtime.curator.protected_text_hashes.add(
        hashlib.sha256(" ".join(LIVE_PROBLEM.split()).lower().encode("utf-8")).hexdigest())
    submitted = _submit_model2_step_edit(live_runtime)
    assert submitted["eligibility_status"] == "EXCLUDED_PROTECTED"
    assert live_runtime.curator.eligible_pool_summary()["total_raw_events"] == 0


# ---------------------------------------------------------------------------
# Group C: 98D Preference Bridge, Continual Trainer & Orchestrator Recovery
# ---------------------------------------------------------------------------

def test_c1_multistep_state_recovery_and_98d_feature_bridge():
    ext = extract_98d_preference_samples(*correction(0))  # the third move of its plan
    assert ext["state_recovered"] is True
    samples = ext["preference_samples"]
    assert len(samples) == 1
    for s in samples:
        assert s.feature_schema == P.POLICY_FEATURE_SCHEMA_V5
        assert len(s.preferred_features_98) == 98
        assert len(s.comparison_features_98) == 98
        assert tuple(s.feature_names) == tuple(P.V5_RELATIONAL_FEATURE_NAMES)


def test_continual_trainer_changes_weights_and_keeps_the_feature_schema(tmp_path: Path):
    curator = VACLCuratorStore(tmp_path / "c23_curator.sqlite3")
    reg = IsolatedModelRegistry(tmp_path / "c23_reg")
    reg.initialize_with_baseline(REL98_PATH)

    for index in range(len(CORRECTIONS)):
        ctx, out = correction(index, actor_id=f"tc_{index}")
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
        # Two generations later nothing points at cand_d any more, but the active model was trained from it.
        parent, gen = "cand_d", 2
        for name in ("cand_e", "cand_f"):
            art["model_version"], art["weights"]["w"][0] = name, float(art["weights"]["w"][0]) + 0.05
            art["weights_sha256"] = P.weights_payload_sha256(art)
            child_p = tmp_path / f"{name}.json"
            child_p.write_text(json.dumps(art), encoding="utf-8")
            reg.register_candidate(entry_id=name, artifact_path=child_p, parent_entry_id=parent)
            reg.start_shadow_and_canary(candidate_entry_id=name, shadow_min_sessions=1, canary_duration_s=0.0)
            reg.record_shadow_and_check_canary(sessions_delta=1, parity_ok=True)
            reg.promote_candidate(candidate_entry_id=name, expected_parent_generation=gen, eval_receipt={"promote_eligible": True}, promotion_token=f"tok_{name}", caller_role="vacl_orchestrator")
            parent, gen = name, gen + 1
        assert reg.can_delete_artifact(cand_p) is False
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
        elif trig == "TRAINING_FEEDBACK_WITHDRAWN":
            assert [row["model_entry_id"] for row in rt.active_lineage()] == ["cand_x"]
            res = rt.auto_rollback(trigger_code=trig, detail="")
            assert rt.active_lineage() == []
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
    assert resolve_vacl_mode() == "isolated_test"
    monkeypatch.setenv("VACL_MODE", " Isolated_Test ")
    assert resolve_vacl_mode() == "isolated_test"
    assert resolve_vacl_mode("off") == "off"
    monkeypatch.setenv("VACL_MODE", "off")
    assert resolve_vacl_mode() == "off"
    monkeypatch.setenv("VACL_MODE", "unsupported")
    assert resolve_vacl_mode() == "off"


def test_e1_production_defaults_and_frozen_research_preserved(monkeypatch):
    from app import main as app_main

    assert VACL_CORE_VERSION == "vacl-core/1"
    assert DEFAULT_VACL_MODE == "isolated_test"
    monkeypatch.delenv("VACL_MODE", raising=False)
    assert resolve_vacl_mode(None) == "isolated_test"
    assert resolve_vacl_mode("off") == "off"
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


# ---------------------------------------------------------------------------
# Group F: End-to-End Controlled VACL Activation (All 8 Mandatory Scenarios)
# ---------------------------------------------------------------------------

def test_f_end_to_end_controlled_vacl_eight_scenarios(tmp_path: Path, monkeypatch):
    """End-to-end verification of controlled VACL activation across HTTP, SQLAlchemy, Curator, Trainer, Evaluator & Rollback.

    Covers all 8 scenarios:
      1. Teacher submits valid construction-step improvement -> verified & ingested into VACL.
      2. Teacher submits mathematically invalid step -> refused 422, negative fixture only, cannot be approved.
      3. Teacher tries to delete a step with downstream dependents -> refused 422 MISSING_DEPENDENCY with blocked_dependents.
      4. Two teachers' different valid methods are both kept, and no claim about the earlier text can quarantine a colleague.
      5. Valid feedback -> trained challenger causing regression or failing gates -> REJECTED, stable champion untouched.
      6. Integrity regression / admin rollback -> atomically restores stable champion with exact weights SHA-256.
      7. Unauthorized users (guest 401, student 403, non-admin teacher 403 on admin endpoints, forged client fields) -> rejected.
      8. Verified teacher B7b feedback genuinely updates candidate weights in isolated improvement cycle while preserving
         shipped v5_shipped & frozen Rel98 artifacts byte-for-byte.
    """
    import uuid
    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine, select
    from sqlalchemy.orm import sessionmaker

    from app import main as app_main
    from app.accounts import router as accounts_router, service as accounts_service
    from app.persistence import db as db_mod
    import app.persistence.classroom_models  # noqa: F401
    from app.persistence.step_edit_models import VerifiedStepFeedbackRecord, ensure_step_edit_tables
    from app.simulation import step_edit_router
    from app.simulation.construction.vacl.evaluator import evaluate_champion_vs_challenger
    from app.simulation.construction.vacl.runtime import (
        _builtin_disjoint_eval_cohorts,
        get_vacl_runtime,
        reset_vacl_runtime_cache,
    )
    from tests.frozen_circumsphere_sample import with_frozen_circumsphere

    monkeypatch.delenv("VACL_MODE", raising=False)
    monkeypatch.setenv("VACL_STATE_DIR", str(tmp_path / "vacl_e2e_state"))
    monkeypatch.setenv("ALGOSIM_VACL_SECRET", "vacl-e2e-test-hmac-secret-v1")
    monkeypatch.setenv("ALGOSIM_TEACHER_SIGNUP_CODE", "MA-GIAO-VIEN-TEST")
    reset_vacl_runtime_cache()

    db_file = tmp_path / "vacl_e2e.db"
    eng = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    db_mod.Base.metadata.create_all(eng)
    ensure_step_edit_tables(eng)
    TestSession = sessionmaker(bind=eng, autoflush=False, autocommit=False)
    monkeypatch.setattr(accounts_router, "SessionLocal", TestSession)
    monkeypatch.setattr(app_main, "SessionLocal", TestSession)
    monkeypatch.setattr(step_edit_router, "SessionLocal", TestSession)
    with step_edit_router._SESSION_LOCKS_GUARD:
        step_edit_router._SESSION_LOCKS.clear()
        step_edit_router._CANCELLED_REQUESTS.clear()
        step_edit_router._LATEST_CLIENT_SEQ.clear()
        step_edit_router._LAST_COMMIT_SNAPSHOT.clear()
    accounts_router._AUTH_RATE_BUCKETS.clear()

    with TestSession() as db:
        accounts_service.upsert_or_rotate_admin_credentials(
            db, password=TEST_PASSWORD, email="admin.vacl@example.test", display_name="Admin VACL", create_if_missing=True
        )
        db.commit()

    def _make_client() -> TestClient:
        return TestClient(app_main.app)

    adv_path = REPO_ROOT / "frontend" / "src" / "data" / "advanced-geometry-samples.json"
    raw_adv = json.loads(adv_path.read_text(encoding="utf-8"))
    items_adv = raw_adv.get("samples", raw_adv) if isinstance(raw_adv, dict) else raw_adv
    s11_scene = next(
        it["envelope"]["scene3d"]
        for it in with_frozen_circumsphere(items_adv)
        if isinstance(it, dict) and it.get("id") == "chop-mat-cau-ngoai-tiep"
    )
    v5_path = BACKEND_DIR / P.DEFAULT_MODEL2_POLICY_PATH
    v5_sha_before = hashlib.sha256(v5_path.read_bytes()).hexdigest()
    rel98_sha_before = hashlib.sha256(REL98_PATH.read_bytes()).hexdigest()

    def _edit_body(session_id: str, edited_instruction: str, *, extra: dict[str, Any] | None = None) -> dict[str, Any]:
        body: dict[str, Any] = {
            "session_id": session_id,
            "problem_key": "chop-mat-cau-ngoai-tiep",
            "step_id": "mp_tt_AB",
            "step_index": 7,
            "previous_instruction": "Dựng mặt phẳng trung trực (α) của cạnh AB",
            "edited_instruction": edited_instruction,
            "target_ids": ["mp_tt_AB"],
            "absorbed_ids": ["M_AB"],
            "scene3d": copy.deepcopy(s11_scene),
        }
        if extra:
            body.update(extra)
        return body

    try:
        with _make_client() as guest, _make_client() as student, _make_client() as teacher1, _make_client() as teacher2, _make_client() as admin:
            assert register(student, email="student.vacl@example.test", name="Học sinh VACL", role="student").status_code == 200
            assert register(teacher1, email="teacher1.vacl@example.test", name="Giáo viên 1", role="teacher", teacher_code="MA-GIAO-VIEN-TEST").status_code == 200
            assert register(teacher2, email="teacher2.vacl@example.test", name="Giáo viên 2", role="teacher", teacher_code="MA-GIAO-VIEN-TEST").status_code == 200
            r_adm = admin.post("/api/auth/login", json={"identifier": "admin.vacl@example.test", "password": TEST_PASSWORD})
            assert r_adm.status_code == 200, r_adm.text

            # --- Scenario 7: Unauthorized access blocked (Guest 401, Student 403, Teacher 403 on Admin VACL endpoints) ---
            assert guest.get("/api/simulation/vacl/status").status_code == 401
            assert guest.get("/api/simulation/vacl/audit").status_code == 401
            assert guest.post("/api/simulation/vacl/feedback/b7b-edit", json={"problem_id": "g", "problem_text": "p", "raw_facts_payload": {}, "edited_instruction": "e"}).status_code == 401
            assert guest.post("/api/simulation/vacl/cycles/run", json={}).status_code == 401
            assert guest.post("/api/simulation/vacl/rollback", json={}).status_code == 401

            assert student.post("/api/simulation/steps/edit", json=_edit_body("stu-s1", "Dựng mặt phẳng (α) qua trung điểm H của AB và vuông góc AB.")).status_code == 403
            assert student.get("/api/simulation/vacl/status").status_code == 403
            assert student.get("/api/simulation/vacl/audit").status_code == 403
            assert student.post("/api/simulation/vacl/feedback/b7b-edit", json={"problem_id": "s", "problem_text": "p", "raw_facts_payload": {}, "edited_instruction": "e"}).status_code == 403
            assert student.post("/api/simulation/vacl/cycles/run", json={}).status_code == 403
            assert student.post("/api/simulation/vacl/rollback", json={}).status_code == 403

            assert teacher1.get("/api/simulation/vacl/status").status_code == 200
            assert teacher1.get("/api/simulation/vacl/audit").status_code == 403
            assert teacher1.post("/api/simulation/vacl/cycles/run", json={}).status_code == 403
            assert teacher1.post("/api/simulation/vacl/rollback", json={}).status_code == 403

            # --- Scenario 2 (run BEFORE Scenario 1 to prove invalid edits NEVER flip feedback_accepted_successfully=True) ---
            sid_bad = f"vacl-bad-{uuid.uuid4().hex[:8]}"
            r_bad = teacher1.post(
                "/api/simulation/steps/edit",
                json=_edit_body(sid_bad, "Dựng mặt phẳng (α) đi qua ba điểm thẳng hàng A, B, A."),
            )
            assert r_bad.status_code == 422, r_bad.text
            d_bad = r_bad.json()
            assert d_bad["status"] == "rolled_back"
            assert d_bad["vacl_ingestion"]["classification"] == "VERIFIED_INVALID"
            assert d_bad["vacl_ingestion"]["ingested"] is False
            assert d_bad["vacl_ingestion"]["negative_fixture_recorded"] is True
            # Cannot approve a mathematically invalid step
            assert admin.post(f"/api/simulation/feedback/{d_bad['feedback_id']}/approve", json={"approved": True, "promote_to_training": True}).status_code == 422
            # Status must STILL report feedback_accepted_successfully=False when only invalid events exist!
            st_after_bad = teacher1.get("/api/simulation/vacl/status").json()
            assert st_after_bad["states"]["vacl_activated"] is True
            assert st_after_bad["states"]["feedback_accepted_successfully"] is False

            # --- Scenario 3: Teacher attempts to delete a step with downstream dependent objects -> 422 MISSING_DEPENDENCY ---
            sid_del = f"vacl-del-{uuid.uuid4().hex[:8]}"
            r_del = teacher1.post(
                "/api/simulation/steps/edit",
                json=_edit_body(sid_del, "Xóa bước dựng mặt phẳng trung trực (α)"),
            )
            assert r_del.status_code == 422, r_del.text
            d_del = r_del.json()
            assert d_del["error_code"] == "MISSING_DEPENDENCY"
            assert len(d_del["details"].get("blocked_dependents") or ()) > 0
            # The scene stays as it is, but the teacher's opinion about the step is not a mathematical mistake
            assert d_del["vacl_ingestion"]["classification"] == "REDUNDANT_STEP_REPORT"
            assert d_del["vacl_ingestion"]["negative_fixture_recorded"] is False

            # --- Scenario 1: Teacher submits valid construction-step improvement -> verified & ingested into VACL ---
            sid_t1 = f"vacl-t1-{uuid.uuid4().hex[:8]}"
            r_ok = teacher1.post(
                "/api/simulation/steps/edit",
                json=_edit_body(sid_t1, "Xác định trung điểm H của AB, dựng mặt phẳng (α) đi qua H và vuông góc với AB."),
            )
            assert r_ok.status_code == 200, r_ok.text
            d_ok = r_ok.json()
            assert d_ok["status"] == "committed"
            assert d_ok["feedback_status"] == "GEOMETRY_VERIFIED"
            assert d_ok["vacl_ingestion"]["active"] is True
            assert d_ok["vacl_ingestion"]["vacl_mode"] == "isolated_test"
            assert d_ok["vacl_ingestion"]["ingested"] is True
            assert d_ok["vacl_ingestion"]["eligibility_status"] == "ELIGIBLE"
            fb_t1_id = d_ok["feedback_id"]
            assert teacher1.get("/api/simulation/vacl/status").json()["states"]["feedback_accepted_successfully"] is True

            # Teacher can approve own verified feedback (promote_to_training=False), but gets 403 on promote_to_training=True
            assert teacher1.post(f"/api/simulation/feedback/{fb_t1_id}/approve", json={"approved": True, "promote_to_training": False}).status_code == 200
            assert teacher1.post(f"/api/simulation/feedback/{fb_t1_id}/approve", json={"approved": True, "promote_to_training": True}).status_code == 403

            # --- Scenario 4a: Geometrically equivalent paraphrase by Teacher 2 MUST NOT falsely trigger CONFLICT_QUARANTINED ---
            sid_para = f"vacl-para-{uuid.uuid4().hex[:8]}"
            r_para = teacher2.post(
                "/api/simulation/steps/edit",
                json=_edit_body(sid_para, "Gọi H là trung điểm của đoạn thẳng AB, dựng mặt phẳng (α) qua H vuông góc AB."),
            )
            assert r_para.status_code == 200, r_para.text
            d_para = r_para.json()
            assert d_para["dataset_eligibility"] != "CONFLICT_QUARANTINED"
            assert d_para["vacl_ingestion"]["curation_status"] != "CONFLICT_QUARANTINED"
            with TestSession() as db:
                fb1_still_ok = db.execute(select(VerifiedStepFeedbackRecord).where(VerifiedStepFeedbackRecord.feedback_id == fb_t1_id)).scalar_one()
                assert fb1_still_ok.dataset_eligibility != "CONFLICT_QUARANTINED"

            # --- Scenario 4b: Two teachers submit DIFFERENT verified methods on the same step -> both stay eligible ---
            # Midpoint K of CD and midpoint H of AB both yield the exact plane x=2: two valid constructions, no contradiction.
            sid_t2 = f"vacl-t2-{uuid.uuid4().hex[:8]}"
            r_alt = teacher2.post(
                "/api/simulation/steps/edit",
                json=_edit_body(sid_t2, "Xác định trung điểm K của CD, dựng mặt phẳng (α) đi qua K và vuông góc với AB."),
            )
            assert r_alt.status_code == 200, r_alt.text
            d_alt = r_alt.json()
            assert d_alt["vacl_ingestion"]["relation_to_prior"] == "ALTERNATIVE_VALID_METHOD"
            assert d_alt["vacl_ingestion"]["ingested"] is True
            assert d_alt["dataset_eligibility"] != "CONFLICT_QUARANTINED"
            with TestSession() as db:
                fb1_row = db.execute(select(VerifiedStepFeedbackRecord).where(VerifiedStepFeedbackRecord.feedback_id == fb_t1_id)).scalar_one()
                assert fb1_row.dataset_eligibility != "CONFLICT_QUARANTINED"

            # --- Scenario 4c: Teacher 2 claims to undo teacher 1's change on an unchanged plan -> nobody is quarantined ---
            r_conflict = teacher2.post(
                "/api/simulation/steps/edit",
                json=_edit_body(
                    f"vacl-t2-undo-{uuid.uuid4().hex[:8]}",
                    "Dựng mặt phẳng trung trực (α) của cạnh AB",
                    extra={"previous_instruction": "Xác định trung điểm H của AB, dựng mặt phẳng (α) đi qua H và vuông góc với AB."},
                ),
            )
            assert r_conflict.status_code == 200, r_conflict.text
            assert r_conflict.json()["vacl_ingestion"]["relation_to_prior"] != "OPPOSITE_CHOICE"  # the scene says otherwise
            with TestSession() as db:
                fb1_row = db.execute(select(VerifiedStepFeedbackRecord).where(VerifiedStepFeedbackRecord.feedback_id == fb_t1_id)).scalar_one()
                assert fb1_row.dataset_eligibility != "CONFLICT_QUARANTINED"

            # --- Scenario 7b: Forged client verification assertions AND nested privilege-escalation keys rejected 403 ---
            r_forge = teacher1.post(
                "/api/simulation/vacl/feedback/b7b-edit",
                json={
                    "problem_id": "vacl_forge_test",
                    "problem_text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA vuông góc với đáy và SA = 2. Tính khoảng cách từ A đến (SCD).",
                    "raw_facts_payload": {"facts": []},
                    "edited_instruction": "Hạ hình chiếu vuông góc H của A lên SD.",
                    "client_payload": {"verified": True, "training_eligible": True},
                },
            )
            assert r_forge.status_code == 403
            r_priv = teacher1.post(
                "/api/simulation/vacl/feedback/b7b-edit",
                json={
                    "problem_id": "vacl_priv_test",
                    "problem_text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA vuông góc với đáy và SA = 2. Tính khoảng cách từ A đến (SCD).",
                    "raw_facts_payload": {"facts": []},
                    "edited_instruction": "Hạ hình chiếu vuông góc H của A lên SD.",
                    "client_payload": {"nested": {"is_admin": True, "bypass_verification": True}},
                },
            )
            assert r_priv.status_code == 403

            # --- Scenario 7c: Protected evaluation token (H-1) quarantined fail-closed with ZERO raw_feedback_events writes ---
            svc = get_vacl_runtime()
            raw_count_before_prot = svc.curator.eligible_pool_summary()["total_raw_events"]
            r_prot = teacher1.post(
                "/api/simulation/vacl/feedback/b7b-edit",
                json={
                    "problem_id": "hybrid-independent-h1_case_01",
                    "problem_text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc (ABCD), SA = 2a. Tính khoảng cách từ A đến (SCD).",
                    "raw_facts_payload": {"facts": []},
                    "edited_instruction": "Hạ hình chiếu vuông góc H của A lên SD.",
                },
            )
            assert r_prot.status_code == 200
            d_prot = r_prot.json()
            assert d_prot["accepted"] is False
            assert d_prot["eligibility_status"] == "EXCLUDED_PROTECTED"
            assert svc.curator.eligible_pool_summary()["total_raw_events"] == raw_count_before_prot

            # --- Scenario 8: Verified teacher B7b feedback -> phrasing excluded, real edit yields 98D prefs ---
            b7b_text = (
                "Cho hình chóp T.PQRU có đáy PQRU là hình vuông cạnh 6a, TP vuông góc với (PQRU) và TP = 8a. "
                "Gọi (S) là mặt cầu ngoại tiếp hình chóp T.PQRU. Tính thể tích khối cầu (S)."
            )
            b7b_facts = {
                "schema_version": "typed-fact-next/2",
                "problem_text": b7b_text,
                "length_unit": "a",
                "solids": [
                    {"solid_id": "s1", "solid_type": "pyramid", "notation": "T.PQRU", "quote": "Cho hình chóp T.PQRU"},
                    {"solid_id": "sph", "solid_type": "sphere", "notation": "(S)", "quote": "Gọi (S) là mặt cầu ngoại tiếp hình chóp T.PQRU."},
                ],
                "premises": [
                    {"kind": "regular_polygon", "args": {"vertices": ["P", "Q", "R", "U"], "side": "6a"}, "quote": "đáy PQRU là hình vuông cạnh 6a", "solid_id": "s1"},
                    {"kind": "perpendicular_line_plane", "args": {"line": ["T", "P"], "plane": ["P", "Q", "R", "U"]}, "quote": "TP vuông góc với (PQRU)", "solid_id": "s1"},
                    {"kind": "segment_length", "args": {"segment": ["T", "P"], "value": "8a"}, "quote": "TP = 8a", "solid_id": "s1"},
                ],
                "relations": [
                    {"relation_id": "r1", "kind": "circumscribes", "solid_a": "sph", "solid_b": "s1", "quote": "Gọi (S) là mặt cầu ngoại tiếp hình chóp T.PQRU."},
                ],
                "derived_sections": [],
                "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình chóp T.PQRU"}],
                "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid": "sph"}, "solid_id": "sph", "quote": "Tính thể tích khối cầu (S)"}],
                "described_points": [],
            }
            # 8a. Pure phrasing-only B7b edit -> excluded from Model 2 preference training 
            r_b7b_phr = teacher2.post(
                "/api/simulation/vacl/feedback/b7b-edit",
                json={
                    "problem_id": "vacl_e2e_pyr_tpqru_phrasing",
                    "problem_text": b7b_text,
                    "raw_facts_payload": b7b_facts,
                    "step_id": "step_5",
                    "edited_instruction": "Xác định trung điểm I của TR",
                    "structural_family": "pyramid_circumsphere",
                },
            )
            assert r_b7b_phr.status_code == 200, r_b7b_phr.text
            d_b7b_phr = r_b7b_phr.json()
            assert d_b7b_phr["preference_samples_extracted"] == 0
            assert d_b7b_phr["diagnostic_code"] == "PHRASING_ONLY_EQUIVALENT"

            # 8b. A centre that is no longer equidistant is refused. Another helper is learned because the teacher chose it,
            #     even though both plans are equally long: the length of a plan is not what the teacher judged.
            from app.ai.local_geometry_parser import parse_geometry_problem_locally

            equally_long_text = (
                "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 6, SA vuông góc với (ABC) và SA = 8. "
                "Gọi (S) là mặt cầu ngoại tiếp hình chóp S.ABC. Tính thể tích khối cầu (S).")
            for text, facts, edited, classification, learned, why_nothing_is_learned in (
                (b7b_text, b7b_facts, "Xác định trung điểm I của TP", "VERIFIED_INVALID", 0, "NEGATIVE_VALIDATION_ONLY_NOT_PREFERENCE_TRAINING"),
                (equally_long_text, parse_geometry_problem_locally(equally_long_text).payload, "Lấy M là trung điểm của đoạn SB",
                 "VERIFIED_CORRECTION", 1, None),
            ):
                r_b7b = teacher1.post(
                    "/api/simulation/vacl/feedback/b7b-edit",
                    json={
                        "problem_id": f"vacl_e2e_{classification.lower()}",
                        "problem_text": text,
                        "raw_facts_payload": facts,
                        "step_id": "step_5",
                        "edited_instruction": edited,
                        "structural_family": "pyramid_circumsphere",
                    },
                )
                assert r_b7b.status_code == 200, r_b7b.text
                d_b7b = r_b7b.json()
                assert (d_b7b["preference_samples_extracted"], d_b7b["classification"], d_b7b["extraction_excluded_reason"]) == (
                    learned, classification, why_nothing_is_learned), d_b7b

            # 8c. A teacher edits a plan the product serves, through the ordinary editor -> queued, then extracted by the cycle
            live_text = LIVE_PROBLEM.replace("cạnh 6", "cạnh 4").replace("SA = 8", "SA = 6")
            live_edit = {
                "problem_key": "vacl-live-problem",
                "step_id": "M_S_A",
                "step_index": 5,
                "previous_instruction": "Dựng trung điểm M của đoạn SA",
                "edited_instruction": "Lấy M là trung điểm của đoạn SB",
                "target_ids": ["M_S_A"],
                "scene3d": _served_plan_context(live_text, 1).scene3d,
            }
            # Without the problem text the server cannot rule out that M is a premise, so nothing may be learned from the edit
            blind = {"session_id": f"vacl-blind-{uuid.uuid4().hex[:8]}", "client_request_id": f"blind-{uuid.uuid4().hex[:12]}"}
            r_blind = teacher2.post("/api/simulation/steps/edit", json={**live_edit, **blind})
            assert r_blind.status_code == 200, r_blind.text
            assert r_blind.json()["edit_semantic_class"] == "PREMISE_MUTATING_EXPLORATORY"
            assert r_blind.json()["vacl_ingestion"]["training_extraction"] == "DIAGNOSTIC_ONLY"
            # The editor withdraws an isolated edit: the original scene stays and the same suggestion can be sent again
            assert teacher2.post("/api/simulation/steps/cancel", json=blind).json()["rolled_back_commit"] is True
            assert teacher2.get(f"/api/simulation/sessions/{blind['session_id']}/state").json()["committed_scene"] is None

            r_live = teacher2.post(
                "/api/simulation/steps/edit",
                json={**live_edit, "session_id": f"vacl-live-{uuid.uuid4().hex[:8]}", "problem_text": live_text})
            assert r_live.status_code == 200, r_live.text
            d_live = r_live.json()
            assert d_live["edit_semantic_class"] == "METHOD_EQUIVALENT_VALID"
            assert d_live["vacl_ingestion"]["training_extraction"] == "PENDING", d_live["vacl_ingestion"]
            assert teacher2.get("/api/simulation/vacl/status").json()["feedback_intake"]["live_edits_awaiting_extraction"] == 1

            # Verify multi-family disjoint eval cohorts + structural group-key exclusion + empty-cohort fail-closed!
            ind_items, reg_items = _builtin_disjoint_eval_cohorts()
            assert len(ind_items) >= 3 and len(reg_items) >= 2
            assert len({it["family"] for it in ind_items}) >= 3
            assert len({it["family"] for it in reg_items}) >= 2
            first_ind_gkey = ind_items[0]["problem_group_key"]
            ind_filtered, _ = _builtin_disjoint_eval_cohorts({first_ind_gkey})
            assert all(it["problem_group_key"] != first_ind_gkey for it in ind_filtered)
            empty_cyc = svc.run_improvement_cycle(independent_items=[], regression_items=reg_items)
            assert empty_cyc["executed"] is False and empty_cyc["reason"] == "EMPTY_EVALUATION_COHORT"

            # Admin runs controlled VACL improvement cycle over curated 98D feedback
            r_cyc = admin.post("/api/simulation/vacl/cycles/run", json={"epochs": 3, "allow_promote": True})
            assert r_cyc.status_code == 200, r_cyc.text
            d_cyc = r_cyc.json()
            assert d_cyc["executed"] is True
            assert set(d_cyc["eligible_feedback_ids"]) == {d_b7b["feedback_id"], d_live["feedback_id"]}
            assert teacher2.get("/api/simulation/vacl/status").json()["feedback_intake"]["live_edits_awaiting_extraction"] == 0
            assert d_cyc["weights_changed"] is True
            assert d_cyc["train_receipt"]["weight_l2_diff_from_parent"] > 0.0
            assert d_cyc["shipped_runtime_champion_preserved"] is True
            # Honest learning gate: two feedback problems do not pass strict independent gain gate -> REJECTED & champion stays stable!
            assert d_cyc["eval_receipt"]["decision"] == "REJECTED"
            assert d_cyc["promoted_in_isolated_registry"] is False
            assert d_cyc["active_entry_id_after"] == "entry_research_baseline_rel98"

            # --- Scenario 5: Valid feedback but candidate causes regression / gate breach -> REJECTED, champion preserved ---
            champ_pol = P.load_policy_artifact(REL98_PATH, expected_sha256=FROZEN_REL98_FILE_SHA256)
            regressed_art = copy.deepcopy(champ_pol.artifact)
            regressed_art["model_id"] = "axo-vacl-regressed-sim"
            regressed_art["weights"]["w"] = [-10.0 * float(x) for x in regressed_art["weights"]["w"]]
            regressed_art["weights_sha256"] = P.weights_payload_sha256(regressed_art)
            regressed_path = tmp_path / "regressed_cand.json"
            regressed_path.write_text(json.dumps(regressed_art, indent=2), encoding="utf-8")
            regressed_pol = P.load_policy_artifact(regressed_path)
            regressed_eval = evaluate_champion_vs_challenger(
                champion_policy=champ_pol,
                champion_entry_id="entry_research_baseline_rel98",
                candidate_policy=regressed_pol,
                candidate_entry_id="cand_regressed_inverted",
                independent_items=ind_items,
                regression_items=reg_items,
                previous_checkpoint_recoverable=True,
            )
            assert regressed_eval["promote_eligible"] is False
            assert regressed_eval["decision"] == "REJECTED"
            bad_eval = evaluate_champion_vs_challenger(
                champion_policy=champ_pol,
                champion_entry_id="entry_research_baseline_rel98",
                candidate_policy=regressed_pol,
                candidate_entry_id="cand_regressed_sim",
                independent_items=ind_items,
                regression_items=reg_items,
                unauthorized_data_count=1,
                previous_checkpoint_recoverable=True,
            )
            assert bad_eval["hard_gates_passed"] is False
            assert bad_eval["promote_eligible"] is False
            assert bad_eval["decision"] == "REJECTED"
            with pytest.raises(ValueError):
                svc.registry.promote_candidate(
                    candidate_entry_id=d_cyc["candidate_entry_id"],
                    expected_parent_generation=svc.registry.status_snapshot()["generation"],
                    eval_receipt=bad_eval,
                    promotion_token="tok_must_fail_unqualified",
                    caller_role="admin",
                )

            # --- Scenario 6: Promote a qualified candidate in isolated registry, then rollback cleanly & verify stale state cleared ---
            cand_id = d_cyc["candidate_entry_id"]
            synth_passing_eval = {**d_cyc["eval_receipt"], "promote_eligible": True, "hard_gates_passed": True, "learning_gates_passed": True, "decision": "PROMOTE_ELIGIBLE"}
            promo = svc.registry.promote_candidate(
                candidate_entry_id=cand_id,
                expected_parent_generation=svc.registry.status_snapshot()["generation"],
                eval_receipt=synth_passing_eval,
                promotion_token="tok_isolated_rollback_verify",
                caller_role="admin",
            )
            assert promo["promoted"] is True
            assert svc.registry.status_snapshot()["active_entry_id"] == cand_id
            # Simulate last_cycle verified_improvement_achieved=True prior to rollback, then prove rollback clears it!
            lc = svc._read_last_cycle() or {}
            lc["verified_improvement_achieved"] = True
            svc._write_last_cycle(lc)

            r_rb = admin.post(
                "/api/simulation/vacl/rollback",
                json={"trigger_code": "VERIFICATION_REGRESSION", "detail": "Candidate failed post-promotion verification."},
            )
            assert r_rb.status_code == 200, r_rb.text
            d_rb = r_rb.json()
            assert d_rb["rolled_back"] is True
            assert d_rb["restored_entry_id"] == "entry_research_baseline_rel98"
            assert d_rb["restored_weights_sha256"] == FROZEN_REL98_WEIGHTS_SHA256

            # Verify 5 strictly separated states & zero-PII HMAC-keyed audit trail
            st_body = admin.get("/api/simulation/vacl/status").json()
            assert st_body["vacl_mode"] == "isolated_test"
            assert st_body["states"]["vacl_activated"] is True
            assert st_body["states"]["feedback_accepted_successfully"] is True
            assert st_body["states"]["verified_improvement_achieved"] is False
            assert st_body["states"]["candidate_promoted_to_isolated_registry"] is False
            assert st_body["states"]["candidate_promoted_to_production_runtime"] is False
            assert st_body["states"]["continual_learning_research_confirmed"] is False

            audit_body = admin.get("/api/simulation/vacl/audit").json()
            audit_text = json.dumps(audit_body, ensure_ascii=False)
            assert "teacher1.vacl@example.test" not in audit_text
            assert "teacher2.vacl@example.test" not in audit_text
            # Verify actor_digest uses server-keyed HMAC (not plain unsalted sha256)
            for rr in audit_body["raw_feedback_events"]:
                unsalted = "src_" + hashlib.sha256(f"{rr['actor_role']}::1".encode("utf-8")).hexdigest()[:20]
                assert rr["actor_digest"] != unsalted
            assert any(e["event_type"] == "AUTO_ROLLBACK" for e in audit_body["lifecycle_events"])
            assert len(audit_body["training_snapshots"]) >= 1
            assert len(audit_body["quarantined_records"]) >= 1

            # Verify feedback/status keeps backward-compatible MODEL_NOT_TRAINED for parser + exposes honest vacl block
            fs_body = admin.get("/api/simulation/feedback/status").json()
            assert fs_body["model_status"] == "MODEL_NOT_TRAINED"
            assert fs_body["vacl"]["vacl_mode"] == "isolated_test"

            # Verify VACL_MODE=off kill-switch performs ZERO disk I/O and fails closed 503 on mutating endpoints!
            off_dir = tmp_path / "vacl_off_must_not_exist"
            monkeypatch.setenv("VACL_MODE", "off")
            monkeypatch.setenv("VACL_STATE_DIR", str(off_dir))
            reset_vacl_runtime_cache()
            assert teacher1.get("/api/simulation/vacl/status").json()["vacl_mode"] == "off"
            assert teacher1.post("/api/simulation/vacl/feedback/b7b-edit", json={"problem_id": "x", "problem_text": "p", "raw_facts_payload": {}, "edited_instruction": "e"}).status_code == 503
            assert admin.post("/api/simulation/vacl/cycles/run", json={}).status_code == 503
            assert admin.post("/api/simulation/vacl/rollback", json={}).status_code == 503
            assert not off_dir.exists()
    finally:
        accounts_router._AUTH_RATE_BUCKETS.clear()
        eng.dispose()
        reset_vacl_runtime_cache()

    # Frozen baselines & shipped champion untouched byte-for-byte on disk!
    assert hashlib.sha256(v5_path.read_bytes()).hexdigest() == v5_sha_before
    assert hashlib.sha256(REL98_PATH.read_bytes()).hexdigest() == rel98_sha_before
