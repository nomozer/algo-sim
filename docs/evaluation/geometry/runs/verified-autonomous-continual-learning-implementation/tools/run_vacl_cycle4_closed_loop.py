# -*- coding: utf-8 -*-
"""VACL Cycle 4: Closed-Loop Qualification Cycles L1, L2, L3 & L4 (Full Honest End-to-End Verification)."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["GEMINI_API_KEY"] = ""

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import vacl_common as V  # noqa: E402
from build_csisv_fresh_corpus import hydrate_csisv_spec  # noqa: E402
from app.simulation.construction import integration as I, policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.presentation_adapter import (  # noqa: E402
    compile_multiplan_scene3d_bundle,
    project_student_facing_construction_bundle,
    validate_projected_student_bundle,
)
from app.simulation.construction.vacl.curator import VACLCuratorStore  # noqa: E402
from app.simulation.construction.vacl.edit_bridge import (  # noqa: E402
    apply_verified_b7b_step_edit,
    build_edit_context_from_plan_result,
)
from app.simulation.construction.vacl.evaluator import (  # noqa: E402
    PreregisteredEvaluationPolicy,
    evaluate_champion_vs_challenger,
    persist_rejection_receipt,
)
from app.simulation.construction.vacl.orchestrator import (  # noqa: E402
    AutonomousTrainingOrchestrator,
    TEST_SCHEDULER_POLICY,
)
from app.simulation.construction.vacl.preference_bridge import extract_98d_preference_samples  # noqa: E402
from app.simulation.construction.vacl.registry import (  # noqa: E402
    IsolatedModelRegistry,
    ROLLBACK_TRIGGER_CODES,
    build_effective_vacl_cache_identity,
)


L1_FEEDBACK_SPECS: tuple[tuple[str, str, str, str, str], ...] = (
    ("P75_01_dpp_rect_pyr", "step_1", "Hạ hình chiếu vuông góc I của E lên (KFG)", "teacher_l1_a", "strict_better"),
    ("P75_02_dpp_rtri_pyr", "step_1", "Hạ hình chiếu vuông góc H của M lên (TNP)", "teacher_l1_b", "strict_better"),
    ("P75_46_mg_cuboid", "step_3", "Hạ hình chiếu vuông góc H của M lên (M'NQ)", "teacher_l1_c", "strict_better"),
    ("S2_04_righttri34_12_dist_A_SBC", "step_1", "Hạ hình chiếu vuông góc H của A lên (SBC)", "teacher_l1_d", "strict_better"),
    ("S2_32_righttri34_12_multigoal_dist_dihedral", "step_1", "Hạ hình chiếu vuông góc H của A lên (SBC)", "teacher_l1_a", "strict_better"),
    ("REL_POINT_REFLECTION", "step_2", "Hạ hình chiếu vuông góc H của E lên (SCD)", "teacher_l1_b", "strict_better"),
)


def _norm_txt(txt: str) -> str:
    return " ".join((txt or "").split()).strip().lower()


def _make_degraded_candidate_artifact(src_path: Path, dst_path: Path) -> Path:
    art = json.loads(Path(src_path).read_text(encoding="utf-8"))
    art["model_id"] = "vacl-deliberately-degraded-negated"
    art["model_version"] = "0.0.1-degraded"
    art["weights"]["w"] = [-float(x) for x in art["weights"]["w"]]
    art["weights_sha256"] = P.weights_payload_sha256(art)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    dst_path.write_text(json.dumps(art, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return dst_path


def _verify_active_student_safe(reg: IsolatedModelRegistry, sample_item: dict[str, Any]) -> dict[str, Any]:
    with reg.pin_active_session(work_units=4096) as handle:
        pl = DynamicConstructionPlanner(mode="v2")
        bd = SearchBudget(max_plans=3, **V.BUDGET_COMMON, **P.SEARCH_ENGINES[V.CPSEQ_ENGINE])
        pr = pl.plan(frame=sample_item["frame"], goal_specs=sample_item["goal_specs"], budget=bd, policy_guide=V.guide_factory(V.REL98_PROFILE)())
        bundle = compile_multiplan_scene3d_bundle(sample_item["frame"], pr.plans)
        stud = project_student_facing_construction_bundle(bundle)
        target_ans = {k: str(v) for p in pr.plans for k, v in (p.answers or {}).items() if v is not None}
        chk = validate_projected_student_bundle(stud, target_answers=target_ans, given_texts=(sample_item["problem_text"],))
        return {
            "pinned_model_version": handle.model_version,
            "pinned_weights_sha256": handle.weights_sha256,
            "pinned_cache_identity": handle.cache_identity,
            "solved": pr.status == "GOAL_VERIFIED",
            "student_proj_valid": bool(chk.get("valid")),
            "student_zero_leak": not bool(chk.get("leaks")),
        }


def _run_cycle_l1_l2(
    *,
    work_dir: Path,
    rel98_path: Path,
    dev_by_id: dict[str, dict[str, Any]],
    fresh56_items: list[dict[str, Any]],
    holdout150_items: list[dict[str, Any]],
    disjoint_pref_groups: list[dict[str, Any]],
    protected_cids: set[str],
    protected_hashes: set[str],
) -> tuple[dict[str, Any], dict[str, Any], Path]:
    l12_dir = work_dir / "l12"
    shutil.rmtree(l12_dir, ignore_errors=True)
    l12_dir.mkdir(parents=True, exist_ok=True)

    curator = VACLCuratorStore(
        l12_dir / "curator.sqlite3",
        protected_case_ids=protected_cids,
        protected_text_hashes=protected_hashes,
        max_source_share_in_snapshot=0.50,
    )
    registry = IsolatedModelRegistry(l12_dir / "registry")
    registry.initialize_with_baseline(rel98_path)

    planner = DynamicConstructionPlanner(mode="v2")
    bd = SearchBudget(max_plans=3, **V.BUDGET_COMMON, **P.SEARCH_ENGINES[V.CPSEQ_ENGINE])

    ingested_events: list[dict[str, Any]] = []
    for cid, step_id, instr, actor_id, cmp_kind in L1_FEEDBACK_SPECS:
        it = dev_by_id[cid]
        pt = str(it.get("problem_text") or "")
        res = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=bd, policy_guide=V.guide_factory(V.REL98_PROFILE)())
        assert res.status == "GOAL_VERIFIED" and res.best_plan is not None, f"Failed L1 setup plan on {cid}"
        ctx = build_edit_context_from_plan_result(
            problem_id=cid,
            problem_text=pt,
            structural_family=str(it.get("cohort") or "dev185"),
            frame=it["frame"],
            goal_specs=it["goal_specs"],
            plan_result=res,
        )
        out = apply_verified_b7b_step_edit(
            ctx,
            step_id=step_id,
            edited_instruction=instr,
            actor_role="teacher",
            actor_id=actor_id,
            revision_id="rev-1",
            training_permission=True,
            method_cost_comparison=cmp_kind,
        )
        ext = extract_98d_preference_samples(ctx, out)
        cur = curator.ingest_feedback_and_samples(
            raw_event=out.raw_event,
            verified_record=out.verified_record,
            eligibility_receipt=out.eligibility_receipt,
            preference_samples=ext["preference_samples"],
            negative_fixtures=ext["negative_fixtures"],
            problem_text=pt,
        )
        assert out.eligibility_receipt.eligible and cur["accepted"] and len(ext["preference_samples"]) > 0, f"L1 ingest failed for {cid}: {cur}"
        ingested_events.append({
            "case_id": cid,
            "family": ctx.structural_family,
            "actor_id": actor_id,
            "step_id": step_id,
            "classification": out.verified_record.classification,
            "manual_admin_approval_required": out.eligibility_receipt.manual_admin_approval_required,
            "pairs_admitted": len(cur["admitted_sample_ids"]),
            "state_sig": (ext.get("recovery_meta") or {}).get("pre_action_state_sig"),
        })

    pool_summary = curator.eligible_pool_summary()
    eval_policy = PreregisteredEvaluationPolicy(work_units=4096, stage_b_progress_window=128)
    orch = AutonomousTrainingOrchestrator(
        work_dir=l12_dir / "orchestrator",
        curator=curator,
        registry=registry,
        parent_artifact_path=rel98_path,
        amocl_replay_path=V.AMOCL_DATASET_PATH,
        policy=TEST_SCHEDULER_POLICY,
        eval_policy=eval_policy,
    )
    tick = orch.run_tick(
        independent_items=fresh56_items,
        regression_items=holdout150_items,
        independent_preference_groups=disjoint_pref_groups,
        host_contended=True,
    )
    assert tick["tick_executed"] is True, f"L1/L2 orchestrator tick did not run: {tick}"

    tr = tick["train_receipt"]
    ev = tick["eval_receipt"]
    lc = tick["lifecycle_decision"]
    reg_after = registry.status_snapshot()
    promoted = ev["promote_eligible"] and tick["final_state"] == "COMPLETED_PROMOTED"
    learning_verdict = (
        "CONTINUAL_LEARNING_IMPROVEMENT_ESTABLISHED"
        if promoted
        else "CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED"
    )

    cand_artifact_path = Path(tr["artifact_path"])

    # Separately test shadow/canary/promotion/pinning mechanics in an isolated registry dir
    # using an explicitly labeled test-scoped gate receipt (NOT real L2 learning gain).
    mech_dir = work_dir / "l2_mechanics"
    shutil.rmtree(mech_dir, ignore_errors=True)
    mech_reg_clock = [1_000_000.0]
    mech_reg = IsolatedModelRegistry(mech_dir / "registry", clock_fn=lambda: mech_reg_clock[0])
    mech_reg.initialize_with_baseline(rel98_path)
    mech_cand = mech_reg.register_candidate(entry_id="cand_mech_v2", artifact_path=cand_artifact_path, parent_entry_id="entry_research_baseline_rel98")
    mech_reg.start_shadow_and_canary(candidate_entry_id=mech_cand["model_entry_id"], shadow_min_sessions=5, canary_duration_s=86400.0)
    sh1 = mech_reg.record_shadow_and_check_canary(sessions_delta=5, parity_ok=True)
    assert sh1["ready_for_promotion"] is False, "Canary elapsed 0s must not be ready!"
    mech_reg_clock[0] += 86401.0
    sh2 = mech_reg.record_shadow_and_check_canary(sessions_delta=1, parity_ok=True)
    assert sh2["ready_for_promotion"] is True, "Canary after 24h controlled clock & >=5 sessions must be ready!"

    # Test unauthorized caller refusal + STALE_GENERATION refusal
    unauth_blocked = False
    try:
        mech_reg.promote_candidate(
            candidate_entry_id=mech_cand["model_entry_id"],
            expected_parent_generation=1,
            eval_receipt={"promote_eligible": True, "test_scoped_synthetic_gate_only": True},
            promotion_token="tok_unauth",
            caller_role="student",
        )
    except PermissionError:
        unauth_blocked = True
    assert unauth_blocked is True

    # Test in-flight session pinning across promotion
    mech_cand_pol = P.load_policy_artifact(cand_artifact_path)
    rel98_pol = P.load_policy_artifact(rel98_path, expected_sha256=V.REL98_SHA256)
    synth_eval = {"promote_eligible": True, "test_scoped_synthetic_gate_only": True, "not_real_l2_gain": True}
    promo1 = None
    promo_idem = None
    pinned_gen = None
    pinned_after_promo_still_baseline = False
    with mech_reg.pin_active_session(work_units=4096) as pin:
        pinned_gen = pin.generation
        assert pin.weights_sha256 == V.REL98_WEIGHTS_SHA256
        # Candidate artifact is not yet active, wait: test pinned active cannot be deleted
        assert mech_reg.can_delete_artifact(rel98_path) is False
        promo1 = mech_reg.promote_candidate(
            candidate_entry_id=mech_cand["model_entry_id"],
            expected_parent_generation=1,
            eval_receipt=synth_eval,
            promotion_token="tok_mech_1",
            caller_role="vacl_orchestrator",
        )
        promo_idem = mech_reg.promote_candidate(
            candidate_entry_id=mech_cand["model_entry_id"],
            expected_parent_generation=1,
            eval_receipt=synth_eval,
            promotion_token="tok_mech_1",
            caller_role="vacl_orchestrator",
        )
        # Active handle opened before promotion stays consistent to generation 1!
        pinned_after_promo_still_baseline = (
            pin.generation == 1 and pin.weights_sha256 == V.REL98_WEIGHTS_SHA256
            and mech_reg.status_snapshot()["active_entry_id"] == mech_cand["model_entry_id"]
        )

    stale_blocked = False
    try:
        mech_reg.promote_candidate(
            candidate_entry_id=mech_cand["model_entry_id"],
            expected_parent_generation=1,
            eval_receipt=synth_eval,
            promotion_token="tok_mech_stale",
            caller_role="vacl_orchestrator",
        )
    except RuntimeError as exc:
        stale_blocked = "STALE_GENERATION" in str(exc)

    id_base_4096 = build_effective_vacl_cache_identity(model1_identity="model1-frozen-pin", model2_policy=rel98_pol, work_units=4096).digest()
    id_base_2048 = build_effective_vacl_cache_identity(model1_identity="model1-frozen-pin", model2_policy=rel98_pol, work_units=2048).digest()
    id_cand_4096 = build_effective_vacl_cache_identity(model1_identity="model1-frozen-pin", model2_policy=mech_cand_pol, work_units=4096).digest()
    id_proj_v2 = build_effective_vacl_cache_identity(model1_identity="model1-frozen-pin", model2_policy=rel98_pol, work_units=4096, student_projection_version="student-construction-bundle/2").digest()
    id_m1_alt = build_effective_vacl_cache_identity(model1_identity="model1-alt-pin", model2_policy=rel98_pol, work_units=4096).digest()
    id_via_integration = I.build_effective_vacl_cache_identity(model1_identity="model1-frozen-pin", model2_policy=rel98_pol, work_units=4096)

    l1_report = {
        "cycle": "L1",
        "feedback_events_ingested": len(ingested_events),
        "unique_problems_count": len({e["case_id"] for e in ingested_events}),
        "unique_families": sorted({e["family"] for e in ingested_events}),
        "distinct_actors": sorted({e["actor_id"] for e in ingested_events}),
        "events": ingested_events,
        "pool_summary": pool_summary,
        "orchestrator_job_id": tick["job_id"],
        "snapshot_id": tick["snapshot_id"],
        "candidate_entry_id": tick["candidate_entry_id"],
        "parent_weights_sha256": tr["parent_weights_sha256"],
        "candidate_weights_sha256": tr["weights_sha256"],
        "weights_actually_changed_from_rel98": tr["weights_sha256"] != V.REL98_WEIGHTS_SHA256,
        "weight_l2_diff_from_parent": tr["weight_l2_diff_from_parent"],
        "weight_max_abs_diff_from_parent": tr["weight_max_abs_diff_from_parent"],
        "initial_objective": tr["initial_objective"],
        "final_objective": tr["final_objective"],
        "objective_decreased": tr["final_objective"] < tr["initial_objective"],
        "replay_groups_count": tr["replay_groups_count"],
        "replay_pairs_count": tr["replay_pairs_count"],
        "train_wall_time_s": tr["wall_time_s"],
        "rel98_artifact_sha256_still_intact": V.sha256_file(rel98_path) == V.REL98_SHA256,
    }
    l2_report = {
        "cycle": "L2",
        "independent_eval_corpus": {"fresh56_cases": len(fresh56_items), "holdout150_regression_cases": len(holdout150_items), "disjoint_amocl_pref_groups": len(disjoint_pref_groups)},
        "champion_vs_challenger_receipt": ev,
        "final_orchestrator_state": tick["final_state"],
        "lifecycle_decision": lc,
        "active_model_after_l2": reg_after["active_entry_id"],
        "active_weights_sha256_after_l2": reg_after["active"]["weights_sha256"],
        "learning_effectiveness_verdict": learning_verdict,
        "continual_candidate_promoted_on_real_eval": promoted,
        "test_scoped_lifecycle_mechanics": {
            "scope_disclaimer": "Synthetic preregistered test gate used solely to verify shadow/canary/promotion/pinning/cache-identity engineering mechanics; NOT real L2 learning gain.",
            "canary_before_24h_ready": sh1["ready_for_promotion"],
            "canary_after_24h_ready": sh2["ready_for_promotion"],
            "unauthorized_caller_blocked": unauth_blocked,
            "atomic_promotion_generation": promo1["generation"],
            "idempotent_replay_verified": promo_idem["idempotent_replay"],
            "stale_generation_blocked": stale_blocked,
            "in_flight_session_pinned_gen": pinned_gen,
            "in_flight_pin_isolated_across_promotion": pinned_after_promo_still_baseline,
            "cache_identity_distinct_across_weights": id_base_4096 != id_cand_4096,
            "cache_identity_distinct_across_work_units": id_base_4096 != id_base_2048,
            "cache_identity_distinct_across_projection": id_base_4096 != id_proj_v2,
            "cache_identity_distinct_across_model1": id_base_4096 != id_m1_alt,
            "integration_wrapper_matches": id_base_4096 == id_via_integration,
        },
    }
    return l1_report, l2_report, cand_artifact_path


def _run_cycle_l3(
    *,
    work_dir: Path,
    rel98_path: Path,
    fresh56_items: list[dict[str, Any]],
    holdout_reg_slice: list[dict[str, Any]],
    disjoint_pref_groups: list[dict[str, Any]],
) -> dict[str, Any]:
    l3_dir = work_dir / "l3"
    shutil.rmtree(l3_dir, ignore_errors=True)
    l3_dir.mkdir(parents=True, exist_ok=True)

    reg = IsolatedModelRegistry(l3_dir / "registry")
    reg.initialize_with_baseline(rel98_path)
    deg_path = _make_degraded_candidate_artifact(rel98_path, l3_dir / "degraded_cand.json")
    deg_entry = reg.register_candidate(entry_id="cand_l3_degraded", artifact_path=deg_path, parent_entry_id="entry_research_baseline_rel98")

    rel98_pol = P.load_policy_artifact(rel98_path, expected_sha256=V.REL98_SHA256)
    deg_pol = P.load_policy_artifact(deg_path)
    ev = evaluate_champion_vs_challenger(
        champion_policy=rel98_pol,
        champion_entry_id="entry_research_baseline_rel98",
        candidate_policy=deg_pol,
        candidate_entry_id=deg_entry["model_entry_id"],
        independent_items=fresh56_items,
        regression_items=holdout_reg_slice,
        independent_preference_groups=disjoint_pref_groups,
        eval_policy=PreregisteredEvaluationPolicy(work_units=4096, stage_b_progress_window=128),
        host_contended=True,
    )
    assert ev["promote_eligible"] is False, "Deliberately degraded candidate MUST fail promotion gate!"
    rej = reg.reject_candidate(candidate_entry_id=deg_entry["model_entry_id"], reason=str(ev["rejection_reason"]), eval_receipt=ev)
    rej_dir = l3_dir / "rejections"
    rej_file = persist_rejection_receipt(ev, rej_dir, max_retained=3)
    # Test bounded retention (write 5 receipts total -> max 3 remain)
    for idx in range(4):
        ev_copy = {**ev, "receipt_id": f"eval_ret_{idx:08x}", "candidate_entry_id": f"cand_ret_{idx}"}
        persist_rejection_receipt(ev_copy, rej_dir, max_retained=3)
    retained_count = len(list(rej_dir.glob("rejection_*.json")))
    snap = reg.status_snapshot()
    return {
        "cycle": "L3",
        "degraded_candidate_rejected": rej["lifecycle_state"] == "rejected" and ev["promote_eligible"] is False,
        "rejection_reason": ev["rejection_reason"],
        "learning_gates": ev["learning_gates"],
        "hard_gates": ev["hard_gates"],
        "active_model_preserved": snap["active_entry_id"] == "entry_research_baseline_rel98" and snap["active"]["weights_sha256"] == V.REL98_WEIGHTS_SHA256,
        "rejection_receipt_persisted": rej_file.name,
        "bounded_rejection_retention_count": retained_count,
        "bounded_retention_ok": retained_count <= 3,
    }


def _run_cycle_l4(
    *,
    work_dir: Path,
    rel98_path: Path,
    l1_cand_artifact: Path,
    dev_by_id: dict[str, dict[str, Any]],
    protected_cids: set[str],
    protected_hashes: set[str],
    fresh_probe_items: list[dict[str, Any]],
    holdout_probe_items: list[dict[str, Any]],
) -> dict[str, Any]:
    l4_dir = work_dir / "l4_crash"
    shutil.rmtree(l4_dir, ignore_errors=True)
    l4_dir.mkdir(parents=True, exist_ok=True)

    clk = [2_000_000.0]
    curator = VACLCuratorStore(l4_dir / "curator.sqlite3", protected_case_ids=protected_cids, protected_text_hashes=protected_hashes)
    planner = DynamicConstructionPlanner(mode="v2")
    bd = SearchBudget(max_plans=3, **V.BUDGET_COMMON, **P.SEARCH_ENGINES[V.CPSEQ_ENGINE])
    for cid, step_id, instr, actor_id, cmp_kind in (L1_FEEDBACK_SPECS[0], L1_FEEDBACK_SPECS[1], L1_FEEDBACK_SPECS[3], L1_FEEDBACK_SPECS[5]):
        it = dev_by_id[cid]
        res = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=bd, policy_guide=V.guide_factory(V.REL98_PROFILE)())
        ctx = build_edit_context_from_plan_result(problem_id=cid, problem_text=str(it["problem_text"]), structural_family=str(it.get("cohort") or "dev185"), frame=it["frame"], goal_specs=it["goal_specs"], plan_result=res)
        out = apply_verified_b7b_step_edit(ctx, step_id=step_id, edited_instruction=instr, actor_role="teacher", actor_id=actor_id, revision_id="rev-1", training_permission=True, method_cost_comparison=cmp_kind)
        ext = extract_98d_preference_samples(ctx, out)
        curator.ingest_feedback_and_samples(raw_event=out.raw_event, verified_record=out.verified_record, eligibility_receipt=out.eligibility_receipt, preference_samples=ext["preference_samples"], problem_text=str(it["problem_text"]))

    reg_crash = IsolatedModelRegistry(l4_dir / "registry")
    reg_crash.initialize_with_baseline(rel98_path)
    crash_pol = TEST_SCHEDULER_POLICY
    # Use tiny replay subset & 2 epochs for fast deterministic L4 fault-injection workflow test
    from dataclasses import replace
    fast_pol = replace(crash_pol, epochs=2, max_replay_groups=10)
    orch_a = AutonomousTrainingOrchestrator(
        work_dir=l4_dir / "orchestrator",
        curator=curator,
        registry=reg_crash,
        parent_artifact_path=rel98_path,
        amocl_replay_path=V.AMOCL_DATASET_PATH,
        policy=fast_pol,
        eval_policy=PreregisteredEvaluationPolicy(work_units=2048, stage_b_progress_window=128),
        clock_fn=lambda: clk[0],
        worker_id="worker_alpha",
    )
    orch_b = AutonomousTrainingOrchestrator(
        work_dir=l4_dir / "orchestrator",
        curator=curator,
        registry=reg_crash,
        parent_artifact_path=rel98_path,
        amocl_replay_path=V.AMOCL_DATASET_PATH,
        policy=fast_pol,
        eval_policy=PreregisteredEvaluationPolicy(work_units=2048, stage_b_progress_window=128),
        clock_fn=lambda: clk[0],
        worker_id="worker_beta",
    )

    # Low disk refusal & Pause/Resume checks
    low_disk = orch_a.check_trigger_readiness(disk_override_gib=5.0)
    orch_a.pause()
    paused_chk = orch_a.check_trigger_readiness()
    orch_a.resume()
    resumed_chk = orch_a.check_trigger_readiness()

    # Single-job lock contention check (unexpired lease held by worker_alpha blocks worker_beta)
    enq_lock = orch_a.enqueue_if_ready()
    assert enq_lock.get("enqueued") is True, f"enqueue failed: {enq_lock}"
    jid_lock = enq_lock["job_id"]
    assert orch_a.acquire_lease(jid_lock, claimant_id="worker_alpha") is True
    worker_b_blocked = orch_b.acquire_lease(jid_lock, claimant_id="worker_beta") is False

    # Crash 1: before_training -> expired lease -> REQUEUED_PRE_ARTIFACT
    clk[0] += 60.0
    rec_pre = orch_a.recover_interrupted_jobs()
    c1 = orch_a.run_tick(independent_items=fresh_probe_items, regression_items=holdout_probe_items, simulated_crash_stage="before_training")
    clk[0] += 60.0
    rec1 = orch_a.recover_interrupted_jobs()

    # Crash 2: after_artifact_write -> recovered at ARTIFACT_WRITTEN (no retraining!)
    c2 = orch_a.run_tick(independent_items=fresh_probe_items, regression_items=holdout_probe_items, simulated_crash_stage="after_artifact_write")
    clk[0] += 60.0
    rec2 = orch_a.recover_interrupted_jobs()

    # Crash 3: during_evaluation -> recovered at ARTIFACT_WRITTEN -> completes cleanly
    c3 = orch_b.run_tick(independent_items=fresh_probe_items, regression_items=holdout_probe_items, simulated_crash_stage="during_evaluation")
    clk[0] += 60.0
    rec3 = orch_b.recover_interrupted_jobs()
    resumed_done = orch_b.run_tick(independent_items=fresh_probe_items, regression_items=holdout_probe_items)

    # All 9 Rollback Trigger Codes
    rb_dir = work_dir / "l4_rollback"
    shutil.rmtree(rb_dir, ignore_errors=True)
    rb_dir.mkdir(parents=True, exist_ok=True)
    rb_results: dict[str, Any] = {}
    sample_p75 = dev_by_id["P75_01_dpp_rect_pyr"]

    for idx, trig in enumerate(ROLLBACK_TRIGGER_CODES, start=1):
        tdir = rb_dir / f"t_{idx}_{trig.lower()}"
        reg_t = IsolatedModelRegistry(tdir / "registry")
        reg_t.initialize_with_baseline(rel98_path)
        copy_cand = tdir / f"cand_copy_{idx}.json"
        copy_cand.write_bytes(l1_cand_artifact.read_bytes())
        centry = reg_t.register_candidate(entry_id=f"cand_rb_{idx}", artifact_path=copy_cand, parent_entry_id="entry_research_baseline_rel98")
        reg_t.promote_candidate(
            candidate_entry_id=centry["model_entry_id"],
            expected_parent_generation=1,
            eval_receipt={"promote_eligible": True, "test_scoped_synthetic_gate_only": True},
            promotion_token=f"tok_rb_{idx}",
            caller_role="vacl_orchestrator",
        )
        if trig == "CORRUPTED_ACTIVE_POINTER":
            reg_t.pointer_path.write_text("{corrupt_json", encoding="utf-8")
            rb = reg_t.check_active_integrity_or_rollback()
        elif trig == "ARTIFACT_MISSING":
            copy_cand.unlink()
            rb = reg_t.check_active_integrity_or_rollback()
        elif trig == "CHECKSUM_MISMATCH":
            txt = copy_cand.read_text(encoding="utf-8")
            copy_cand.write_text(txt + "\n ", encoding="utf-8")
            rb = reg_t.check_active_integrity_or_rollback()
        elif trig == "LOAD_FAILURE":
            # Keep SHA matching corrupt JSON so LOAD_FAILURE fires explicitly
            bad = b"{invalid-policy-json"
            copy_cand.write_bytes(bad)
            bad_sha = hashlib.sha256(bad).hexdigest()
            with reg_t._connect() as conn:
                conn.execute("UPDATE model_versions SET artifact_sha256 = ? WHERE model_entry_id = ?", (bad_sha, centry["model_entry_id"]))
                conn.commit()
            ptr = json.loads(reg_t.pointer_path.read_text(encoding="utf-8"))
            ptr["artifact_sha256"] = bad_sha
            reg_t.pointer_path.write_text(json.dumps(ptr), encoding="utf-8")
            rb = reg_t.check_active_integrity_or_rollback()
        elif trig == "VERIFICATION_REGRESSION":
            rb = reg_t.check_active_integrity_or_rollback(verification_passed=False)
        elif trig == "UNEXPECTED_FALLBACK_REGRESSION":
            rb = reg_t.check_active_integrity_or_rollback(fallback_rate=0.25, max_fallback_rate=0.05)
        elif trig == "ERROR_RATE_BREACH":
            rb = reg_t.check_active_integrity_or_rollback(error_rate=0.12, max_error_rate=0.05)
        elif trig == "LATENCY_BREACH":
            no_false = reg_t.check_active_integrity_or_rollback(p95_latency_ms=3000.0, max_latency_ms=500.0, contended_host=True)
            assert no_false["rolled_back"] is False
            rb = reg_t.check_active_integrity_or_rollback(p95_latency_ms=3000.0, max_latency_ms=500.0, contended_host=False)
        elif trig == "INTERRUPTED_PROMOTION_RECOVERY":
            rb = reg_t.check_active_integrity_or_rollback(interrupted_promotion=True)
        else:
            raise AssertionError(f"Unhandled trigger {trig}")

        snap_after = reg_t.status_snapshot()
        rb_results[trig] = {
            "trigger_matched": rb.get("trigger_code") == trig and rb.get("rolled_back") is True,
            "restored_entry_id": rb.get("restored_entry_id"),
            "restored_to_previous_qualified": rb.get("restored_entry_id") == "entry_research_baseline_rel98",
            "restored_weights_sha256_matches_rel98": rb.get("restored_weights_sha256") == V.REL98_WEIGHTS_SHA256,
            "student_projection_remains_enforced": bool(rb.get("student_projection_remains_enforced")),
            "generation_after_rollback": snap_after["generation"],
        }

    # Verify post-rollback student projection safety on sample_p75
    final_reg_check = IsolatedModelRegistry(rb_dir / f"t_1_{ROLLBACK_TRIGGER_CODES[0].lower()}" / "registry")
    post_rb_solve = _verify_active_student_safe(final_reg_check, sample_p75)

    return {
        "cycle": "L4",
        "low_disk_refused": low_disk["should_trigger"] is False and "RESOURCE_GUARD_LOW_DISK" in str(low_disk["reason"]),
        "pause_blocked": paused_chk["reason"] == "SCHEDULER_PAUSED",
        "resume_restored": resumed_chk["should_trigger"] is True,
        "single_job_lease_contention_blocked_worker_b": worker_b_blocked,
        "crash_recovery": {
            "lease_expiry_pre_artifact_recovered": rec_pre,
            "before_training_crash": {"sim": c1, "recovered": rec1},
            "after_artifact_write_crash": {"sim": c2, "recovered": rec2},
            "during_evaluation_crash": {"sim": c3, "recovered": rec3, "resumed_final_state": resumed_done.get("final_state"), "resumed_without_retrain": c3.get("candidate_entry_id") == resumed_done.get("candidate_entry_id")},
        },
        "rollback_triggers_total": len(ROLLBACK_TRIGGER_CODES),
        "rollback_triggers_verified": sum(1 for v in rb_results.values() if v["trigger_matched"] and v["restored_to_previous_qualified"] and v["restored_weights_sha256_matches_rel98"]),
        "rollback_details": rb_results,
        "post_rollback_student_safety_check": post_rb_solve,
    }


def main() -> int:
    dirs = V.make_run_dirs()
    work_dir = V.VACL_WORK_ROOT / "cycle4_closed_loop"
    work_dir.mkdir(parents=True, exist_ok=True)
    rel98_path = V.BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH

    pools = V.load_regression_pools()
    dev185 = list(pools["development_185"])
    dev_by_id = {str(x["case_id"]): x for x in dev185}
    holdout150_items = list(pools["Holdout150"])

    fresh_doc = json.loads((V.CPSEQ_DIR / "inputs" / "fresh_cpseq_structural_corpus.json").read_text(encoding="utf-8"))
    fresh_specs = [sp for arr in fresh_doc["cohorts"].values() for sp in arr]
    fresh56_items = [hydrate_csisv_spec(sp) for sp in fresh_specs]

    h69 = V.holdout69_fingerprints()
    protected_cids = {str(x["case_id"]) for x in holdout150_items} | {str(x["case_id"]) for x in fresh56_items} | set(h69["case_ids"])
    protected_hashes = set(h69["text_sha256"]) | {hashlib.sha256(_norm_txt(str(x.get("problem_text") or "")).encode("utf-8")).hexdigest() for x in (holdout150_items + fresh56_items)}

    amocl_ds = json.loads(V.AMOCL_DATASET_PATH.read_text(encoding="utf-8"))
    l1_pids = {row[0] for row in L1_FEEDBACK_SPECS}
    disjoint_pref_groups = [
        g for g in (list(amocl_ds.get("dev_stage_a") or ()) + list(amocl_ds.get("dev_stage_b") or ()))
        if str(g.get("problem_id") or "") not in l1_pids
    ]

    l1_rep, l2_rep, cand_path = _run_cycle_l1_l2(
        work_dir=work_dir,
        rel98_path=rel98_path,
        dev_by_id=dev_by_id,
        fresh56_items=fresh56_items,
        holdout150_items=holdout150_items,
        disjoint_pref_groups=disjoint_pref_groups,
        protected_cids=protected_cids,
        protected_hashes=protected_hashes,
    )
    l3_rep = _run_cycle_l3(
        work_dir=work_dir,
        rel98_path=rel98_path,
        fresh56_items=fresh56_items,
        holdout_reg_slice=holdout150_items[:30],
        disjoint_pref_groups=disjoint_pref_groups,
    )
    l4_rep = _run_cycle_l4(
        work_dir=work_dir,
        rel98_path=rel98_path,
        l1_cand_artifact=cand_path,
        dev_by_id=dev_by_id,
        protected_cids=protected_cids,
        protected_hashes=protected_hashes,
        fresh_probe_items=fresh56_items[:6],
        holdout_probe_items=holdout150_items[:6],
    )

    all_ok = bool(
        l1_rep["weights_actually_changed_from_rel98"]
        and l1_rep["rel98_artifact_sha256_still_intact"]
        and l2_rep["champion_vs_challenger_receipt"]["hard_gates_passed"] is not None
        and l2_rep["test_scoped_lifecycle_mechanics"]["idempotent_replay_verified"]
        and l2_rep["test_scoped_lifecycle_mechanics"]["in_flight_pin_isolated_across_promotion"]
        and l3_rep["degraded_candidate_rejected"]
        and l3_rep["active_model_preserved"]
        and l4_rep["low_disk_refused"]
        and l4_rep["pause_blocked"]
        and l4_rep["resume_restored"]
        and l4_rep["single_job_lease_contention_blocked_worker_b"]
        and l4_rep["crash_recovery"]["during_evaluation_crash"]["resumed_without_retrain"]
        and l4_rep["rollback_triggers_verified"] == 9
        and l4_rep["post_rollback_student_safety_check"]["student_zero_leak"]
        and V.sha256_file(rel98_path) == V.REL98_SHA256
    )

    receipt = {
        "schema_version": "vacl-cycle4-closed-loop/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "host_contended": True,
        "all_cycles_verified": all_ok,
        "cycle_l1": l1_rep,
        "cycle_l2": l2_rep,
        "cycle_l3": l3_rep,
        "cycle_l4": l4_rep,
        "rel98_sha256_after_all_cycles": V.sha256_file(rel98_path),
    }
    V.write_json_clean(dirs["raw"] / "cycle4_closed_loop_receipt.json", receipt)
    print(
        f"VACL_CYCLE4_OK={all_ok} l1_changed={l1_rep['weights_actually_changed_from_rel98']} "
        f"l2_verdict={l2_rep['learning_effectiveness_verdict']} l3_rej={l3_rep['degraded_candidate_rejected']} "
        f"l4_rb={l4_rep['rollback_triggers_verified']}/9 rel98_intact={receipt['rel98_sha256_after_all_cycles'] == V.REL98_SHA256}"
    )
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
