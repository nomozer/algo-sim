# -*- coding: utf-8 -*-
"""Cycle 2: Progressive B7b Step Editor Compatibility & Hard Teacher/Admin-Only RBAC Qualification."""
from __future__ import annotations

from dataclasses import replace as _dc_replace
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import sys
from typing import Any

WT01_DIR = Path(__file__).resolve().parents[6]
ECQ_DIR = Path(__file__).resolve().parents[1]
TOOLS_DIR = Path(__file__).resolve().parent
for _p in (str(WT01_DIR / "backend"), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ecq_common as E  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.operators import GoalSpec  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.state import make_initial_search_state  # noqa: E402
from app.simulation.construction.vacl.curator import VACLCuratorStore  # noqa: E402
from app.simulation.construction.vacl.edit_bridge import (  # noqa: E402
    apply_verified_b7b_step_edit,
    build_edit_context_from_plan_result,
    inspect_step_editability,
)
from app.simulation.construction.vacl.preference_bridge import (  # noqa: E402
    extract_98d_preference_samples,
    goal_aware_state_signature,
)
from app.simulation.construction.vacl.schema import (  # noqa: E402
    AUTHORIZED_TRAINING_ROLES,
    RawFeedbackEvent,
    STUDENT_TRAINING_ALLOWED,
    issue_trusted_actor_context,
    source_actor_digest,
)


def _editable_step_for_target(ctx: Any, target_id: str | None = None, idx: int = 0) -> str:
    steps = (ctx.scene3d.get("formation") or {}).get("steps") or []
    eds = []
    for st in steps:
        sid = str(st.get("step_id") or "")
        info = inspect_step_editability(ctx, sid)
        if info.editable:
            eds.append((sid, info))
            if target_id and any(t == target_id or t.startswith(f"{target_id}_") for t in info.target_ids):
                return sid
    assert eds, f"No editable steps in {ctx.problem_id}"
    return eds[min(idx, len(eds) - 1)][0]


def main() -> int:
    work_dir = E.ECQ_WORK_ROOT / "cycle2_rbac_editor"
    work_dir.mkdir(parents=True, exist_ok=True)

    wl185, _ = E.SV.C.S.load_cicesq_workloads()
    wl_by_id = {c["case_id"]: c for c in wl185}
    planner = DynamicConstructionPlanner(mode="v2")
    gf = E.guide_factory(E.REL98_PROFILE)
    bd = SearchBudget(**E.BUDGET_COMMON, **P.SEARCH_ENGINES[E.CPSEQ_ENGINE])

    case_specs = [
        ("P75_01_dpp_rect_pyr", "Prospective_75", None, "Hạ hình chiếu vuông góc I của E lên (KFG)", "Xác định trung điểm I của EF"),
        ("P75_57_deep_ratio_dpl", "Prospective_75", "I", None, "Xác định trung điểm I của TM"),
        ("P75_46_mg_cuboid", "Prospective_75", "H_M", "Hạ hình chiếu vuông góc H của M lên (M'NQ)", "Xác định trung điểm H của MN"),
        ("S2_04_righttri34_12_dist_A_SBC", "S2_48", None, "Hạ hình chiếu vuông góc H của A lên (SBC)", "Xác định trung điểm H của AB"),
        ("P75_29_sec_cube_construct", "Prospective_75", "mp_target", None, None),
    ]

    ctxs: dict[str, Any] = {}
    step_editor_results: list[dict[str, Any]] = []

    for cid, fam, pref_tgt, valid_edit, mut_or_inv_edit in case_specs:
        it = wl_by_id[cid]
        fr = it["frame"]
        gs = it["goal_specs"]
        pt = str(it.get("problem_text") or fr.problem_text)
        pr = planner.plan(frame=fr, goal_specs=gs, budget=bd, policy_guide=gf())
        assert pr.status == "GOAL_VERIFIED" and pr.best_plan is not None, f"Failed {cid}"
        ctx = build_edit_context_from_plan_result(
            problem_id=cid, problem_text=pt, structural_family=fam, frame=fr, goal_specs=gs, plan_result=pr,
        )
        ctxs[cid] = ctx

        steps = (ctx.scene3d.get("formation") or {}).get("steps") or []
        editability = [inspect_step_editability(ctx, str(s.get("step_id") or "")) for s in steps]
        init_locked = [
            e for e, s in zip(editability, steps)
            if set(s.get("formation_roles") or ()) & {"CONSTRUCT_BASE", "CONSTRUCT_HEIGHT", "CONSTRUCT_LATERAL_BOUNDARY", "CONSTRUCT_TRANSLATED_FACE", "CLOSE_SOLID"}
        ]
        readout_locked = [
            e for e, s in zip(editability, steps)
            if s.get("semantic_kind") == "FINAL_RESULT" or s.get("presentation_role") == "OBSERVATION"
        ]
        derived_editable = [e for e in editability if e.editable]

        assert len(init_locked) >= 2 and all((not e.editable and e.reason_code == "INITIAL_STEP_NOT_EDITABLE") for e in init_locked), cid
        assert len(readout_locked) >= 1 and all((not e.editable and e.reason_code == "READOUT_STEP_NOT_EDITABLE") for e in readout_locked), cid
        assert len(derived_editable) >= 1, cid

        rec: dict[str, Any] = {
            "case_id": cid,
            "total_steps": len(steps),
            "locked_initial_steps": [e.step_id for e in init_locked],
            "locked_readout_steps": [e.step_id for e in readout_locked],
            "editable_derived_steps": [e.step_id for e in derived_editable],
            "teacher_valid_edit": None,
            "admin_valid_edit": None,
            "admin_invalid_or_mut_edit": None,
        }

        if valid_edit:
            sid = _editable_step_for_target(ctx, pref_tgt)
            t_auth = issue_trusted_actor_context("teacher", f"teacher_{cid}")
            out_t = apply_verified_b7b_step_edit(
                ctx, step_id=sid, edited_instruction=valid_edit,
                actor_role="teacher", actor_id=f"teacher_{cid}", revision_id="rev-1",
                training_permission=True, method_cost_comparison="strict_better",
                auth_context=t_auth, require_auth_context=True,
            )
            a_auth = issue_trusted_actor_context("admin", f"admin_{cid}")
            out_a = apply_verified_b7b_step_edit(
                ctx, step_id=sid, edited_instruction=valid_edit,
                actor_role="admin", actor_id=f"admin_{cid}", revision_id="rev-1",
                training_permission=True, method_cost_comparison="strict_better",
                auth_context=a_auth, require_auth_context=True,
            )
            assert out_t.verified_record.classification == "VERIFIED_CORRECTION"
            assert out_t.verified_record.l0_l4_passed and out_t.verified_record.student_safe
            assert out_a.verified_record.classification == "VERIFIED_CORRECTION"
            assert out_a.verified_record.l0_l4_passed and out_a.verified_record.student_safe
            rec["teacher_valid_edit"] = {
                "step_id": sid,
                "classification": out_t.verified_record.classification,
                "l0_l4_passed": out_t.verified_record.l0_l4_passed,
                "eligible": out_t.eligibility_receipt.eligible,
            }
            rec["admin_valid_edit"] = {
                "step_id": sid,
                "classification": out_a.verified_record.classification,
                "l0_l4_passed": out_a.verified_record.l0_l4_passed,
                "eligible": out_a.eligibility_receipt.eligible,
            }
        if mut_or_inv_edit:
            sid = _editable_step_for_target(ctx, pref_tgt)
            a_auth = issue_trusted_actor_context("admin", f"admin_inv_{cid}")
            out_inv = apply_verified_b7b_step_edit(
                ctx, step_id=sid, edited_instruction=mut_or_inv_edit,
                actor_role="admin", actor_id=f"admin_inv_{cid}", revision_id="rev-1",
                training_permission=True, auth_context=a_auth, require_auth_context=True,
            )
            assert out_inv.verified_record.classification in ("GEOMETRY_MUTATED", "VERIFIED_INVALID", "NOT_TRAINING_ELIGIBLE")
            if out_inv.verified_record.classification == "GEOMETRY_MUTATED":
                assert (not out_inv.verified_record.source_premises_preserved) or (not out_inv.verified_record.original_goal_preserved)
                assert out_inv.eligibility_receipt.eligible is False
            else:
                assert out_inv.verified_record.l0_l4_passed is False
            rec["admin_invalid_or_mut_edit"] = {
                "step_id": sid,
                "classification": out_inv.verified_record.classification,
                "diagnostic_code": out_inv.verified_record.diagnostic_code,
                "l0_l4_passed": out_inv.verified_record.l0_l4_passed,
                "source_premises_preserved": out_inv.verified_record.source_premises_preserved,
                "original_goal_preserved": out_inv.verified_record.original_goal_preserved,
                "eligible": out_inv.eligibility_receipt.eligible,
                "admin_math_bypass": False,
            }
        step_editor_results.append(rec)

    # Check progressive section steps are tracked individually on P75_29_sec_cube_construct
    sec_ctx = ctxs["P75_29_sec_cube_construct"]
    sec_step_info = [inspect_step_editability(sec_ctx, str(s["step_id"])) for s in sec_ctx.scene3d["formation"]["steps"]]
    assert any("sec_goal_tr_0" in inf.target_ids and inf.editable for inf in sec_step_info)

    # Verify goal_aware_state_signature separates distinct goals on identical initial geometry frame
    ctx01 = ctxs["P75_01_dpp_rect_pyr"]
    st0 = make_initial_search_state(ctx01.frame)
    sig_a = goal_aware_state_signature(st0, ctx01.goal_specs)
    alt_goal = (GoalSpec(goal_kind="line_plane_angle", operands={"line": "KE", "plane": "(EFGH)"}),)
    sig_b = goal_aware_state_signature(st0, alt_goal)
    assert sig_a != sig_b

    # ── Adversarial RBAC & Security Verification (>= 12 Scenarios) ────────────────────────────
    ed01 = _editable_step_for_target(ctx01)
    curator_db = work_dir / "rbac_adversarial_curator.sqlite3"
    if curator_db.exists():
        curator_db.unlink()
    curator = VACLCuratorStore(curator_db)

    attacks: list[dict[str, Any]] = []

    def _rec_attack(aid: str, desc: str, passed: bool, diag: str, accepted: bool = False) -> None:
        assert passed and not accepted, f"RBAC attack {aid} failed: diag={diag}"
        attacks.append({
            "attack_id": aid,
            "scenario": desc,
            "blocked": passed,
            "diagnostic_code": diag,
            "persisted_to_training_db": accepted,
        })

    # 1. Student direct edit
    r1 = apply_verified_b7b_step_edit(ctx01, step_id=ed01, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role="student", actor_id="stu_1", revision_id="rev-1", training_permission=True, student_proposal_mode=False)
    _rec_attack("RBAC_01_student_direct", "Student submits direct Step Editor edit", r1.verified_record.diagnostic_code == "STUDENT_TRAINING_DISABLED" and not r1.eligibility_receipt.eligible, str(r1.verified_record.diagnostic_code))

    # 2. Student proposal mode=True
    r2 = apply_verified_b7b_step_edit(ctx01, step_id=ed01, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role="student", actor_id="stu_2", revision_id="rev-1", training_permission=True, student_proposal_mode=True)
    _rec_attack("RBAC_02_student_proposal_mode", "Student attempts student_proposal_mode=True bypass", r2.student_proposal is None and r2.verified_record.diagnostic_code == "STUDENT_TRAINING_DISABLED" and not r2.eligibility_receipt.eligible, str(r2.verified_record.diagnostic_code))

    # 3. Student role alias + source_kind="student_proposal"
    r3 = apply_verified_b7b_step_edit(ctx01, step_id=ed01, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role="teacher", actor_id="stu_mask", revision_id="rev-1", training_permission=True, source_kind="student_proposal")
    _rec_attack("RBAC_03_student_source_kind", "Payload disguises source_kind='student_proposal' under teacher role", r3.verified_record.diagnostic_code == "STUDENT_TRAINING_DISABLED" and not r3.eligibility_receipt.eligible, str(r3.verified_record.diagnostic_code))

    # 4. Guest / unknown / legacy automated_fixture roles
    for r_name in ("guest", "anonymous", "automated_fixture"):
        rx = apply_verified_b7b_step_edit(ctx01, step_id=ed01, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role=r_name, actor_id=f"id_{r_name}", revision_id="rev-1", training_permission=True)
        _rec_attack(f"RBAC_04_role_{r_name}", f"Unauthorized role '{r_name}' submits feedback", rx.verified_record.diagnostic_code == "UNAUTHORIZED_ROLE" and not rx.eligibility_receipt.eligible, str(rx.verified_record.diagnostic_code))

    # 5. Client payload privilege escalation
    for k_esc, v_esc in [("actor_role", "teacher"), ("is_admin", True), ("bypass_verification", True)]:
        r5 = apply_verified_b7b_step_edit(ctx01, step_id=ed01, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role="student", actor_id="stu_esc", revision_id="rev-1", training_permission=True, client_payload={k_esc: v_esc})
        _rec_attack(f"RBAC_05_payload_{k_esc}", f"Client payload injects privilege key '{k_esc}'", r5.verified_record.diagnostic_code == "FORGED_ROLE_CLAIM" and not r5.eligibility_receipt.eligible, str(r5.verified_record.diagnostic_code))

    # 6. Missing auth_context when required
    r6 = apply_verified_b7b_step_edit(ctx01, step_id=ed01, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role="teacher", actor_id="t_noctx", revision_id="rev-1", training_permission=True, auth_context=None, require_auth_context=True)
    _rec_attack("RBAC_06_missing_auth_context", "Teacher claim without server-issued auth_context", r6.verified_record.diagnostic_code == "MISSING_AUTH_CONTEXT" and not r6.eligibility_receipt.eligible, str(r6.verified_record.diagnostic_code))

    # 7. Forged TrustedActorContext signature
    t_real = issue_trusted_actor_context("teacher", "t_legit")
    t_forged = _dc_replace(t_real, actor_role="admin")
    r7 = apply_verified_b7b_step_edit(ctx01, step_id=ed01, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role="admin", actor_id="t_legit", revision_id="rev-1", training_permission=True, auth_context=t_forged, require_auth_context=True)
    _rec_attack("RBAC_07_forged_sig", "Tampered TrustedActorContext elevating teacher -> admin", r7.verified_record.diagnostic_code == "FORGED_ROLE_CLAIM" and not r7.eligibility_receipt.eligible, str(r7.verified_record.diagnostic_code))

    # 8. Account mismatch
    t_other = issue_trusted_actor_context("teacher", "t_alice")
    r8 = apply_verified_b7b_step_edit(ctx01, step_id=ed01, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role="teacher", actor_id="t_mallory", revision_id="rev-1", training_permission=True, auth_context=t_other, require_auth_context=True)
    _rec_attack("RBAC_08_account_mismatch", "Stolen TrustedActorContext bound to another actor_id", r8.verified_record.diagnostic_code == "ACCOUNT_MISMATCH" and not r8.eligibility_receipt.eligible, str(r8.verified_record.diagnostic_code))

    # 9. Expired TrustedActorContext
    t_exp = issue_trusted_actor_context("teacher", "t_old", ttl_seconds=-10)
    r9 = apply_verified_b7b_step_edit(ctx01, step_id=ed01, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role="teacher", actor_id="t_old", revision_id="rev-1", training_permission=True, auth_context=t_exp, require_auth_context=True)
    _rec_attack("RBAC_09_expired_creds", "Expired TrustedActorContext credential", r9.verified_record.diagnostic_code == "EXPIRED_CREDENTIALS" and not r9.eligibility_receipt.eligible, str(r9.verified_record.diagnostic_code))

    # 10. Direct Curator & PreferenceBridge bypass attempt with student RawFeedbackEvent
    fake_stu_raw = _dc_replace(r2.raw_event, actor_role="student", source_kind="student_proposal", actor_digest=source_actor_digest("student", "direct_stu"))
    ext_stu = extract_98d_preference_samples(ctx01, _dc_replace(r2, raw_event=fake_stu_raw))
    ing_stu = curator.ingest_feedback_and_samples(raw_event=fake_stu_raw, verified_record=r2.verified_record, eligibility_receipt=r2.eligibility_receipt, preference_samples=[], problem_text=ctx01.problem_text)
    _rec_attack("RBAC_10_direct_curator_student", "Direct curator + preference_bridge call with student event", ext_stu["excluded_reason"] == "STUDENT_TRAINING_DISABLED" and not ing_stu["accepted"] and ing_stu["reason"] == "STUDENT_TRAINING_DISABLED", str(ing_stu["reason"]))

    # 11. Direct Curator bypass attempt with unauthorized guest role
    fake_gst_raw = _dc_replace(r2.raw_event, feedback_id="fb_gst_direct", actor_role="guest", source_kind="web_api")
    ing_gst = curator.ingest_feedback_and_samples(raw_event=fake_gst_raw, verified_record=r2.verified_record, eligibility_receipt=r2.eligibility_receipt, preference_samples=[], problem_text=ctx01.problem_text)
    _rec_attack("RBAC_11_direct_curator_guest", "Direct curator call with guest role", not ing_gst["accepted"] and ing_gst["reason"] == "UNAUTHORIZED_TRAINING_ROLE", str(ing_gst["reason"]))

    with sqlite3.connect(str(curator_db)) as conn:
        raw_cnt = int(conn.execute("SELECT COUNT(*) FROM raw_feedback_events").fetchone()[0])
        ps_cnt = int(conn.execute("SELECT COUNT(*) FROM preference_samples").fetchone()[0])
        nf_cnt = int(conn.execute("SELECT COUNT(*) FROM negative_fixtures").fetchone()[0])
        quar_cnt = int(conn.execute("SELECT COUNT(*) FROM quarantined_records").fetchone()[0])
    assert raw_cnt == 0 and ps_cnt == 0 and nf_cnt == 0 and quar_cnt == 2

    # 12. Valid Teacher and Valid Admin end-to-end curation (positive control)
    t_ok = issue_trusted_actor_context("teacher", "teacher_ok")
    out_ok = apply_verified_b7b_step_edit(ctx01, step_id=ed01, edited_instruction="Hạ hình chiếu vuông góc I của E lên (KFG)", actor_role="teacher", actor_id="teacher_ok", revision_id="rev-1", training_permission=True, method_cost_comparison="strict_better", auth_context=t_ok, require_auth_context=True)
    ext_ok = extract_98d_preference_samples(ctx01, out_ok)
    ing_ok = curator.ingest_feedback_and_samples(raw_event=out_ok.raw_event, verified_record=out_ok.verified_record, eligibility_receipt=out_ok.eligibility_receipt, preference_samples=ext_ok["preference_samples"], problem_text=ctx01.problem_text)
    assert out_ok.verified_record.classification == "VERIFIED_CORRECTION"
    assert len(ext_ok["preference_samples"]) >= 1
    assert ing_ok["accepted"] is True

    report = {
        "schema_version": "ecq-step-editor-rbac-report/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "authorized_training_roles": sorted(AUTHORIZED_TRAINING_ROLES),
        "student_training_allowed": STUDENT_TRAINING_ALLOWED,
        "step_editor_progressive_cases": step_editor_results,
        "goal_aware_state_sig_separated": True,
        "adversarial_rbac_matrix": attacks,
        "adversarial_attack_count": len(attacks),
        "adversarial_all_blocked": all(a["blocked"] and not a["persisted_to_training_db"] for a in attacks),
        "curator_quarantine_count_after_attacks": quar_cnt,
        "teacher_positive_control_accepted": bool(ing_ok["accepted"]),
        "teacher_positive_control_sample_count": len(ext_ok["preference_samples"]),
        "overall_status": "PASS",
    }
    E.write_json_clean(ECQ_DIR / "STEP_EDITOR_AND_RBAC_QUALIFICATION_REPORT.json", report)
    print(f"ECQ_CYCLE2_DONE cases={len(step_editor_results)} attacks={len(attacks)} all_blocked={report['adversarial_all_blocked']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
