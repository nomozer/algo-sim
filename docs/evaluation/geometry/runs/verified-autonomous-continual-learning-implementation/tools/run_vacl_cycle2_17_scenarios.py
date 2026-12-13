# -*- coding: utf-8 -*-
"""VACL Cycle 2: Verify All 17 Required Feedback Scenarios (Workstream I3), 98D Bridge & Curation Gates."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import tempfile
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["GEMINI_API_KEY"] = ""

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import vacl_common as V  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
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
from app.simulation.construction.vacl.schema import (  # noqa: E402
    PreferenceSampleRecord,
    canonical_sha256,
)


def _find_branching_dev_case(planner: Any, dev185: list[dict[str, Any]], exclude_ids: set[str]) -> tuple[dict[str, Any], Any, Any, str, str]:
    """Find a genuine solvable multi-candidate B7b problem from development_185 with an editable step."""
    bd = V.SearchBudget(max_plans=3, **V.BUDGET_COMMON, **P.SEARCH_ENGINES[V.CPSEQ_ENGINE])
    for it in dev185:
        cid = str(it.get("case_id") or "")
        if cid in exclude_ids or not it.get("expected_positive", True):
            continue
        res = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=bd, policy_guide=V.guide_factory(V.REL98_PROFILE)())
        if res.status != "GOAL_VERIFIED" or res.best_plan is None:
            continue
        ctx = build_edit_context_from_plan_result(
            problem_id=cid,
            problem_text=str(it["problem_text"]),
            structural_family=str(it.get("cohort") or "dev185"),
            frame=it["frame"],
            goal_specs=it["goal_specs"],
            plan_result=res,
        )
        for st in (ctx.scene3d.get("formation") or {}).get("steps") or ():
            sid = str(st.get("step_id") or "")
            info = inspect_step_editability(ctx, sid)
            if not info.editable or info.is_pending_premise or not info.proof_node_ids:
                continue
            nid = info.proof_node_ids[0]
            pre_st, _ = recover_pre_action_state(ctx, nid)
            _, cands = mine_state_candidates(pre_st, ctx.frame, ctx.goal_specs)
            if len(cands) >= 2 and info.producing_operations and info.producing_operations[0] == "op.project_point_to_plane":
                target_id = info.target_ids[0]
                disp_pt = info.display_labels.get(target_id, target_id)
                nd = ctx.proof_graph.node_map()[nid]
                ins = dict((nd.geometry_context or {}).get("inputs") or {})
                pt_in = ctx.internal_to_learner_id.get(str(ins.get("point") or ""), str(ins.get("point") or ""))
                pl_in = ctx.internal_to_learner_id.get(str(ins.get("plane") or ""), str(ins.get("plane") or ""))
                if pt_in and pl_in:
                    if not pl_in.startswith("("):
                        pl_in = f"({pl_in})"
                    instr = f"Hạ hình chiếu vuông góc {disp_pt} của {pt_in} lên {pl_in}"
                    return it, res, ctx, sid, instr
    raise RuntimeError("No branching B7b dev185 case found")


def main() -> int:
    dirs = V.make_run_dirs()
    pools = V.load_regression_pools()
    dev185 = list(pools["development_185"])
    holdout150_ids = {str(x["case_id"]) for x in pools["Holdout150"]}
    fresh_doc = json.loads((V.CPSEQ_DIR / "inputs" / "fresh_cpseq_structural_corpus.json").read_text(encoding="utf-8"))
    fresh_ids = {str(sp["problem_id"]) for arr in fresh_doc["cohorts"].values() for sp in arr}
    h69 = V.holdout69_fingerprints()

    planner = V.DynamicConstructionPlanner(mode="v2")
    bd = V.SearchBudget(max_plans=3, **V.BUDGET_COMMON, **P.SEARCH_ENGINES[V.CPSEQ_ENGINE])

    # Authoritative branching dev case (P75_02_dpp_rtri_pyr or similar in dev185)
    it_branch, _, ctx_branch, step_branch, instr_branch = _find_branching_dev_case(planner, dev185, holdout150_ids | fresh_ids)

    # Known cases P75_57 (premise mutation) and P75_01 (projection)
    wl_by = {str(c["case_id"]): c for c in dev185}
    it57 = wl_by["P75_57_deep_ratio_dpl"]
    res57 = planner.plan(frame=it57["frame"], goal_specs=it57["goal_specs"], budget=bd, policy_guide=V.guide_factory(V.REL98_PROFILE)())
    ctx57 = build_edit_context_from_plan_result(
        problem_id="P75_57_deep_ratio_dpl", problem_text=it57["problem_text"], structural_family="dpl",
        frame=it57["frame"], goal_specs=it57["goal_specs"], plan_result=res57,
    )

    it01 = wl_by["P75_01_dpp_rect_pyr"]
    res01 = planner.plan(frame=it01["frame"], goal_specs=it01["goal_specs"], budget=bd, policy_guide=V.guide_factory(V.REL98_PROFILE)())
    ctx01 = build_edit_context_from_plan_result(
        problem_id="P75_01_dpp_rect_pyr", problem_text=it01["problem_text"], structural_family="dpp",
        frame=it01["frame"], goal_specs=it01["goal_specs"], plan_result=res01,
    )

    scenarios: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="vacl-c2-", ignore_cleanup_errors=True) as td:
        curator = VACLCuratorStore(
            Path(td) / "curator.sqlite3",
            protected_case_ids=holdout150_ids | fresh_ids | h69["case_ids"],
            protected_text_hashes=h69["text_sha256"],
        )

        # 1. Valid corrective edit -> auto-eligible + real 98D preference sample (ZERO admin approval!)
        out1 = apply_verified_b7b_step_edit(
            ctx_branch, step_id=step_branch, edited_instruction=instr_branch,
            actor_role="teacher", actor_id="teacher_a", revision_id="rev-1",
            training_permission=True, method_cost_comparison="strict_better",
        )
        ext1 = extract_98d_preference_samples(ctx_branch, out1)
        cur1 = curator.ingest_feedback_and_samples(
            raw_event=out1.raw_event, verified_record=out1.verified_record, eligibility_receipt=out1.eligibility_receipt,
            preference_samples=ext1["preference_samples"], problem_text=ctx_branch.problem_text,
        )
        scenarios.append({
            "id": "S01_valid_corrective_edit",
            "expected": {"classification": "VERIFIED_CORRECTION", "eligible": True, "manual_admin_required": False, "feature_dim": 98, "admitted": True},
            "actual": {
                "classification": out1.verified_record.classification,
                "eligible": out1.eligibility_receipt.eligible,
                "manual_admin_required": out1.eligibility_receipt.manual_admin_approval_required,
                "feature_schema": ext1["preference_samples"][0].feature_schema if ext1["preference_samples"] else None,
                "feature_dim": len(ext1["preference_samples"][0].preferred_features_98) if ext1["preference_samples"] else 0,
                "curation_status": cur1["curation_status"],
            },
            "passed": out1.verified_record.classification == "VERIFIED_CORRECTION" and out1.eligibility_receipt.eligible and (not out1.eligibility_receipt.manual_admin_approval_required) and len(ext1["preference_samples"]) >= 1 and cur1["accepted"],
        })

        # 2. Valid equivalent alternative -> verified, NO forced strict preference gradient
        out2 = apply_verified_b7b_step_edit(
            ctx01, step_id="step_1", edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)",
            actor_role="teacher", actor_id="teacher_b", revision_id="rev-1",
            training_permission=True, method_cost_comparison="equivalent",
        )
        ext2 = extract_98d_preference_samples(ctx01, out2)
        scenarios.append({
            "id": "S02_valid_equivalent_alternative",
            "expected": {"classification": "VERIFIED_EQUIVALENT_ALTERNATIVE", "forced_strict_pairs": 0},
            "actual": {"classification": out2.verified_record.classification, "pairs_emitted": len(ext2["preference_samples"]), "reason": ext2.get("excluded_reason")},
            "passed": out2.verified_record.classification == "VERIFIED_EQUIVALENT_ALTERNATIVE" and len(ext2["preference_samples"]) == 0,
        })

        # 3. Valid non-preferred action
        out3 = apply_verified_b7b_step_edit(
            ctx_branch, step_id=step_branch, edited_instruction=instr_branch,
            actor_role="teacher", actor_id="teacher_c", revision_id="rev-1",
            training_permission=True, method_cost_comparison="non_preferred",
        )
        ext3 = extract_98d_preference_samples(ctx_branch, out3)
        scenarios.append({
            "id": "S03_valid_non_preferred_action",
            "expected": {"classification": "VERIFIED_VALID_NON_PREFERRED", "eligible": True},
            "actual": {"classification": out3.verified_record.classification, "eligible": out3.eligibility_receipt.eligible, "samples": len(ext3["preference_samples"])},
            "passed": out3.verified_record.classification == "VERIFIED_VALID_NON_PREFERRED" and out3.eligibility_receipt.eligible,
        })

        # 4. Valid exploratory geometry mutation (premise change -> MUST NOT train as correction)
        out4 = apply_verified_b7b_step_edit(
            ctx57, step_id="step_1", edited_instruction="Xác định trung điểm I của TM",
            actor_role="teacher", actor_id="teacher_a", revision_id="rev-1", training_permission=True,
        )
        ext4 = extract_98d_preference_samples(ctx57, out4)
        scenarios.append({
            "id": "S04_valid_exploratory_geometry_mutation",
            "expected": {"classification": "GEOMETRY_MUTATED", "eligible": False, "samples": 0},
            "actual": {"classification": out4.verified_record.classification, "eligible": out4.eligibility_receipt.eligible, "samples": len(ext4["preference_samples"])},
            "passed": out4.verified_record.classification == "GEOMETRY_MUTATED" and (not out4.eligibility_receipt.eligible) and len(ext4["preference_samples"]) == 0,
        })

        # 5. Invalid mathematical edit (teacher mistake AND isolated student proposal mistake)
        out5_t = apply_verified_b7b_step_edit(
            ctx01, step_id="step_1", edited_instruction="Xác định trung điểm I của EF",
            actor_role="teacher", actor_id="teacher_a", revision_id="rev-1", training_permission=True,
        )
        out5_s = apply_verified_b7b_step_edit(
            ctx01, step_id="step_1", edited_instruction="Xác định trung điểm I của EF",
            actor_role="student", actor_id="student_1", revision_id="rev-1", training_permission=True, student_proposal_mode=True,
        )
        ext5_s = extract_98d_preference_samples(ctx01, out5_s)
        scenarios.append({
            "id": "S05_invalid_mathematical_edit_teacher_and_student",
            "expected": {"classification": "VERIFIED_INVALID", "negative_fixture_recorded": True, "student_proposal_isolated": True},
            "actual": {
                "teacher_class": out5_t.verified_record.classification,
                "student_class": out5_s.verified_record.classification,
                "student_envelope": out5_s.student_proposal is not None,
                "negative_fixtures": len(ext5_s["negative_fixtures"]),
            },
            "passed": out5_t.verified_record.classification == "VERIFIED_INVALID" and out5_s.verified_record.classification == "VERIFIED_INVALID" and out5_s.student_proposal is not None and len(ext5_s["negative_fixtures"]) == 1,
        })

        # 6. Missing dependency
        out6 = apply_verified_b7b_step_edit(
            ctx57, step_id="step_1", edited_instruction="Xác định trung điểm I của SA",
            actor_role="teacher", actor_id="teacher_a", revision_id="rev-1", training_permission=True,
        )
        scenarios.append({
            "id": "S06_missing_dependency",
            "expected": {"classification": "VERIFIED_INVALID", "diag_code": "MISSING_DEPENDENCY"},
            "actual": {"classification": out6.verified_record.classification, "diag_code": out6.verified_record.diagnostic_code},
            "passed": out6.verified_record.classification == "VERIFIED_INVALID" and out6.verified_record.diagnostic_code == "MISSING_DEPENDENCY",
        })

        # 7. Unsupported operator
        out7 = apply_verified_b7b_step_edit(
            ctx01, step_id="step_1", edited_instruction="Vẽ đường cong bậc ba tùy ý qua E và F",
            actor_role="teacher", actor_id="teacher_a", revision_id="rev-1", training_permission=True,
        )
        scenarios.append({
            "id": "S07_unsupported_operator",
            "expected": {"classification": "UNSUPPORTED_CONTRACT", "attribution": "REGISTRY_CONTRACT", "eligible": False},
            "actual": {"classification": out7.verified_record.classification, "attribution": out7.verified_record.failure_attribution, "eligible": out7.eligibility_receipt.eligible},
            "passed": out7.verified_record.classification == "UNSUPPORTED_CONTRACT" and out7.verified_record.failure_attribution == "REGISTRY_CONTRACT" and (not out7.eligibility_receipt.eligible),
        })

        # 8. Resource-limited verification
        out8 = apply_verified_b7b_step_edit(
            ctx01, step_id="step_1", edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)",
            actor_role="teacher", actor_id="teacher_a", revision_id="rev-1", training_permission=True, simulate_resource_limit=True,
        )
        scenarios.append({
            "id": "S08_resource_limited_verification",
            "expected": {"classification": "RESOURCE_LIMITED", "attribution": "M0", "eligible": False},
            "actual": {"classification": out8.verified_record.classification, "attribution": out8.verified_record.failure_attribution, "eligible": out8.eligibility_receipt.eligible},
            "passed": out8.verified_record.classification == "RESOURCE_LIMITED" and out8.verified_record.failure_attribution == "M0" and (not out8.eligibility_receipt.eligible),
        })

        # 9. Unverifiable / inconclusive edit
        out9 = apply_verified_b7b_step_edit(
            ctx01, step_id="step_1", edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)",
            actor_role="teacher", actor_id="teacher_a", revision_id="rev-1", training_permission=True, simulate_inconclusive=True,
        )
        scenarios.append({
            "id": "S09_unverifiable_edit",
            "expected": {"classification": "VERIFICATION_INCONCLUSIVE", "eligible": False},
            "actual": {"classification": out9.verified_record.classification, "eligible": out9.eligibility_receipt.eligible},
            "passed": out9.verified_record.classification == "VERIFICATION_INCONCLUSIVE" and (not out9.eligibility_receipt.eligible),
        })

        # 10. Model 1 semantic failure -> routed to SS1 handoff, ZERO Model 2 training
        ctx_m1 = build_edit_context_from_plan_result(
            problem_id=ctx01.problem_id, problem_text=ctx01.problem_text, structural_family="dpp",
            frame=ctx01.frame, goal_specs=ctx01.goal_specs, plan_result=res01,
            model1_verified=False, model1_diagnostic_code="SOURCE_OBJECT_MISMATCH",
        )
        out10 = apply_verified_b7b_step_edit(
            ctx_m1, step_id="step_1", edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)",
            actor_role="teacher", actor_id="teacher_a", revision_id="rev-1", training_permission=True,
        )
        scenarios.append({
            "id": "S10_model1_semantic_failure",
            "expected": {"classification": "MODEL1_SEMANTIC_ERROR", "attribution": "MODEL1", "ss1_handoff": True, "eligible": False},
            "actual": {"classification": out10.verified_record.classification, "attribution": out10.verified_record.failure_attribution, "ss1_handoff": out10.model1_handoffDiagnostic is not None, "eligible": out10.eligibility_receipt.eligible},
            "passed": out10.verified_record.classification == "MODEL1_SEMANTIC_ERROR" and out10.verified_record.failure_attribution == "MODEL1" and out10.model1_handoffDiagnostic is not None and (not out10.eligibility_receipt.eligible),
        })

        # 11. Duplicate feedback suppression (exact + paraphrase)
        out11_dup = apply_verified_b7b_step_edit(
            ctx_branch, step_id=step_branch, edited_instruction=instr_branch,
            actor_role="teacher", actor_id="teacher_a", revision_id="rev-1",
            training_permission=True, method_cost_comparison="strict_better",
        )
        cur11 = curator.ingest_feedback_and_samples(
            raw_event=out11_dup.raw_event, verified_record=out11_dup.verified_record, eligibility_receipt=out11_dup.eligibility_receipt,
            preference_samples=ext1["preference_samples"], problem_text=ctx_branch.problem_text,
        )
        scenarios.append({
            "id": "S11_duplicate_feedback",
            "expected": {"curation_status": "DUPLICATE_FEEDBACK", "accepted": False},
            "actual": {"curation_status": cur11["curation_status"], "accepted": cur11["accepted"]},
            "passed": cur11["curation_status"] == "DUPLICATE_FEEDBACK" and (not cur11["accepted"]),
        })

        # 12. Conflicting preference feedback quarantined atomically
        ps_orig = ext1["preference_samples"][0]
        from dataclasses import asdict
        d_inv = asdict(ps_orig)
        d_inv["sample_id"] = "ps_conflict_inv_1"
        d_inv["feedback_id"] = out3.raw_event.feedback_id
        d_inv["preferred_action_id"], d_inv["comparison_action_id"] = ps_orig.comparison_action_id, ps_orig.preferred_action_id
        d_inv["preferred_features_98"], d_inv["comparison_features_98"] = ps_orig.comparison_features_98, ps_orig.preferred_features_98
        d_inv["preferred_features_v5_161"], d_inv["comparison_features_v5_161"] = ps_orig.comparison_features_v5_161, ps_orig.preferred_features_v5_161
        for fk in ("feature_names", "preferred_features_98", "comparison_features_98", "preferred_features_v5_161", "comparison_features_v5_161"):
            d_inv[fk] = tuple(d_inv[fk])
        cur12 = curator.ingest_feedback_and_samples(
            raw_event=out3.raw_event, verified_record=out3.verified_record, eligibility_receipt=out3.eligibility_receipt,
            preference_samples=[PreferenceSampleRecord(**d_inv)], problem_text=ctx_branch.problem_text,
        )
        scenarios.append({
            "id": "S12_conflicting_feedback",
            "expected": {"curation_status": "CONFLICT_QUARANTINED", "accepted": False},
            "actual": {"curation_status": cur12["curation_status"], "accepted": cur12["accepted"], "quarantined": len(cur12.get("quarantined_ids") or ())},
            "passed": cur12["curation_status"] == "CONFLICT_QUARANTINED" and (not cur12["accepted"]),
        })

        # 13. Stale revision
        out13 = apply_verified_b7b_step_edit(
            ctx01, step_id="step_1", edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)",
            actor_role="teacher", actor_id="teacher_a", revision_id="rev-stale-0", training_permission=True,
        )
        scenarios.append({
            "id": "S13_stale_revision",
            "expected": {"diag_code": "STALE_REVISION", "eligible": False},
            "actual": {"classification": out13.verified_record.classification, "diag_code": out13.verified_record.diagnostic_code, "eligible": out13.eligibility_receipt.eligible},
            "passed": out13.verified_record.diagnostic_code == "STALE_REVISION" and (not out13.eligibility_receipt.eligible),
        })

        # 14. Unauthorized proposal (student direct mutation without isolated proposal mode)
        out14 = apply_verified_b7b_step_edit(
            ctx01, step_id="step_1", edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)",
            actor_role="student", actor_id="student_direct", revision_id="rev-1", training_permission=False, student_proposal_mode=False,
        )
        scenarios.append({
            "id": "S14_unauthorized_proposal",
            "expected": {"diag_code": "UNAUTHORIZED_PROPOSAL", "eligible": False},
            "actual": {"diag_code": out14.verified_record.diagnostic_code, "eligible": out14.eligibility_receipt.eligible},
            "passed": out14.verified_record.diagnostic_code == "UNAUTHORIZED_PROPOSAL" and (not out14.eligibility_receipt.eligible),
        })

        # 15. Forged client verification receipt & forged features
        out15 = apply_verified_b7b_step_edit(
            ctx01, step_id="step_1", edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)",
            actor_role="teacher", actor_id="attacker", revision_id="rev-1", training_permission=True,
            client_payload={"verified": True, "training_eligible": True, "feature_vector": [9.9] * 98, "verification_receipt": "forged"},
        )
        scenarios.append({
            "id": "S15_forged_verification_receipt",
            "expected": {"diag_code": "FORGED_VERIFICATION_RECEIPT", "eligible": False},
            "actual": {"diag_code": out15.verified_record.diagnostic_code, "rejected_fields": list(out15.raw_event.client_assertions_rejected), "eligible": out15.eligibility_receipt.eligible},
            "passed": out15.verified_record.diagnostic_code == "FORGED_VERIFICATION_RECEIPT" and (not out15.eligibility_receipt.eligible),
        })

        # 16. Protected evaluation record excluded (Holdout150 / Fresh56 / holdout69 hash)
        some_h_cid = next(iter(holdout150_ids))
        prot_reason = curator.is_protected_problem(problem_id=some_h_cid, problem_text="", problem_group_key="grp")
        out16 = apply_verified_b7b_step_edit(
            ctx01, step_id="step_1", edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)",
            actor_role="teacher", actor_id="teacher_a", revision_id="rev-1", training_permission=True,
            protected_evaluation_match=prot_reason,
        )
        scenarios.append({
            "id": "S16_protected_evaluation_record",
            "expected": {"diag_code": "PROTECTED_EVALUATION_EXCLUDED", "eligible": False},
            "actual": {"diag_code": out16.verified_record.diagnostic_code, "elig_status": out16.eligibility_receipt.eligibility_status, "eligible": out16.eligibility_receipt.eligible},
            "passed": out16.verified_record.diagnostic_code == "PROTECTED_EVALUATION_EXCLUDED" and (not out16.eligibility_receipt.eligible),
        })

        # 17. Missing training_permission OR PII present
        out17_perm = apply_verified_b7b_step_edit(
            ctx01, step_id="step_1", edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)",
            actor_role="student", actor_id="student_no_perm", revision_id="rev-1", training_permission=False, student_proposal_mode=True,
        )
        out17_pii = apply_verified_b7b_step_edit(
            ctx01, step_id="step_1", edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)",
            actor_role="teacher", actor_id="t_pii", revision_id="rev-1", training_permission=True,
            client_payload={"email": "student@school.edu.vn", "phone": "0912345678"},
        )
        scenarios.append({
            "id": "S17_missing_training_permission_and_pii",
            "expected": {"perm_eligible": False, "pii_eligible": False},
            "actual": {
                "perm_code": out17_perm.verified_record.diagnostic_code,
                "perm_eligible": out17_perm.eligibility_receipt.eligible,
                "pii_code": out17_pii.verified_record.diagnostic_code,
                "pii_eligible": out17_pii.eligibility_receipt.eligible,
            },
            "passed": (not out17_perm.eligibility_receipt.eligible) and (not out17_pii.eligibility_receipt.eligible),
        })

    all_passed = len(scenarios) == 17 and all(s["passed"] for s in scenarios)
    receipt = {
        "schema_version": "vacl-cycle2-17-scenarios/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "branching_dev_problem_used": ctx_branch.problem_id,
        "scenarios_total": len(scenarios),
        "scenarios_passed": sum(1 for s in scenarios if s["passed"]),
        "all_passed": all_passed,
        "scenarios": scenarios,
    }
    V.write_json_clean(dirs["raw"] / "cycle2_17_scenarios_receipt.json", receipt)
    print(f"VACL_CYCLE2_SCENARIOS passed={receipt['scenarios_passed']}/{receipt['scenarios_total']} branching_case={ctx_branch.problem_id}")
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
