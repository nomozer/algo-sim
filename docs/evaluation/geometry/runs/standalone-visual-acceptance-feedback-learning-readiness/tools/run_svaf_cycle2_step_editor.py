# -*- coding: utf-8 -*-
"""SVAF Cycle 2 (Part 1): Live Step Editor Acceptance (Scenarios A-J), Auth Isolation & Offline Model 2 Lifecycle Smoke."""
from __future__ import annotations

import asyncio
import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import tempfile
import time
import uuid
from typing import Any

import httpx
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import svaf_common as S  # noqa: E402
from app.ai.step_edit_route import DEFAULT_SCENE3D_HOOKS  # noqa: E402
from app.main import app  # noqa: E402
from app.persistence import db as db_mod  # noqa: E402
from app.persistence.step_edit_models import (  # noqa: E402
    StepEditRevisionRecord,
    StepEditSessionRecord,
    VerifiedStepFeedbackRecord,
    ensure_step_edit_tables,
)
from app.simulation import step_edit_router  # noqa: E402
from app.simulation.geometry_functions import (  # noqa: E402
    feedback_dataset as FD,
    step_editor as SE,
)

sys.path.insert(0, str(S.REPO_ROOT / "backend" / "tests"))
from step_edit_auth_helper import step_editor_auth_headers  # noqa: E402

sys.path.insert(0, str(S.REPO_ROOT / "backend" / "scripts"))
import verified_corrective_lifecycle as VCL  # noqa: E402


def _load_catalog_full() -> dict[str, dict[str, Any]]:
    raw = json.loads((S.REPO_ROOT / "frontend/src/data/advanced-geometry-samples.json").read_text(encoding="utf-8"))
    items = raw if isinstance(raw, list) else raw.get("samples", raw)
    return {x["id"]: copy.deepcopy(x) for x in items if isinstance(x, dict) and "id" in x}


def _find_editable_step(scene3d: dict[str, Any], preferred_kind: str = "point3") -> dict[str, Any] | None:
    steps = ((scene3d.get("formation") or {}).get("steps") or ())
    objs = {o["id"]: o for o in (scene3d.get("objects") or ()) if isinstance(o, dict) and o.get("id")}
    for st in steps:
        tids = [
            str(x)
            for x in (st.get("target_ids") or st.get("created_ids") or st.get("focus_ids") or ())
            if x
        ]
        for tid in tids:
            o = objs.get(tid)
            if o and o.get("type") == preferred_kind and not str(tid).endswith("__label"):
                return {"step": st, "obj": o, "target_id": tid}
    return None


def main() -> int:
    dirs = S.make_run_dirs()
    cat = _load_catalog_full()
    s1 = copy.deepcopy(cat["chop-thiet-dien-ba-diem"]["envelope"]["scene3d"])
    s11 = copy.deepcopy(cat["chop-mat-cau-ngoai-tiep"]["envelope"]["scene3d"])
    s_cone = copy.deepcopy(cat["hinh-non-cat-song-song-day"]["envelope"]["scene3d"])

    b7b_bundle_path = dirs["raw"] / "svaf_visual_bundles_student_safe.json"
    b7b_envs = json.loads(b7b_bundle_path.read_text(encoding="utf-8")).get("preview_envelopes", []) if b7b_bundle_path.is_file() else []

    scenario_results: list[dict[str, Any]] = []
    b7b_interop_results: list[dict[str, Any]] = []
    db_counts: dict[str, Any] = {}
    feedback_lifecycle: dict[str, Any] = {}

    orig_db_engine = db_mod.engine
    orig_db_sessionlocal = db_mod.SessionLocal
    orig_router_sessionlocal = step_edit_router.SessionLocal

    with tempfile.TemporaryDirectory(prefix="svaf-step-edit-", ignore_cleanup_errors=True) as td:
        td_path = Path(td)
        db_file = td_path / "svaf_step_edit.sqlite"
        test_engine = create_engine(
            f"sqlite:///{db_file.as_posix()}",
            connect_args={"check_same_thread": False},
        )
        TestSession = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)
        db_mod.engine = test_engine
        db_mod.SessionLocal = TestSession
        step_edit_router.SessionLocal = TestSession
        ensure_step_edit_tables(test_engine)

        with step_edit_router._SESSION_LOCKS_GUARD:
            step_edit_router._SESSION_LOCKS.clear()
            step_edit_router._CANCELLED_REQUESTS.clear()
            step_edit_router._LATEST_CLIENT_SEQ.clear()
            step_edit_router._LAST_COMMIT_SNAPSHOT.clear()

        async def _run_http() -> None:
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as ac:
                hdrs_teacher_a = step_editor_auth_headers(TestSession, role="teacher", tag="svaf-teacher-a")
                hdrs_teacher_b = step_editor_auth_headers(TestSession, role="teacher", tag="svaf-teacher-b")
                hdrs_student = step_editor_auth_headers(TestSession, role="student", tag="svaf-student")
                hdrs_admin = step_editor_auth_headers(TestSession, role="admin", tag="svaf-admin")

                # ── Scenario A: Valid teacher fault-injection -> repair edit on >=6-step scene ──
                sid_a = f"svaf-sc-a-{uuid.uuid4().hex[:8]}"
                t0 = time.perf_counter()
                r_a1 = await ac.post(
                    "/api/simulation/steps/edit",
                    headers=hdrs_teacher_a,
                    json={
                        "session_id": sid_a,
                        "problem_key": "sample:chop-thiet-dien-ba-diem",
                        "step_id": "M",
                        "step_index": 5,
                        "previous_instruction": "Xác định trung điểm M của SA",
                        "edited_instruction": "Lấy điểm M thuộc SA sao cho SM/SA = 1/4",
                        "target_ids": ["M"],
                        "absorbed_ids": [],
                        "scene3d": copy.deepcopy(s1),
                        "client_request_id": "sc-a-1",
                        "client_seq": 1,
                        "expected_committed_version": 0,
                    },
                )
                ms_a1 = round((time.perf_counter() - t0) * 1000.0, 2)
                b_a1 = r_a1.json()
                assert r_a1.status_code == 200 and b_a1.get("status") == "committed", f"Scenario A1 failed: {r_a1.status_code} {b_a1}"

                # Step 2 of Scenario A: repair back to midpoint 1/2
                r_a2 = await ac.post(
                    "/api/simulation/steps/edit",
                    headers=hdrs_teacher_a,
                    json={
                        "session_id": sid_a,
                        "problem_key": "sample:chop-thiet-dien-ba-diem",
                        "step_id": "M",
                        "step_index": 5,
                        "previous_instruction": "Lấy điểm M thuộc SA sao cho SM/SA = 1/4",
                        "edited_instruction": "Xác định trung điểm M của SA",
                        "target_ids": ["M"],
                        "absorbed_ids": [],
                        "scene3d": copy.deepcopy(b_a1["scene3d"]),
                        "client_request_id": "sc-a-2",
                        "client_seq": 2,
                        "expected_committed_version": b_a1["committed_version"],
                    },
                )
                b_a2 = r_a2.json()
                assert r_a2.status_code == 200 and b_a2["committed_version"] == 2
                scenario_results.append({
                    "scenario_id": "A_valid_teacher_edit_and_recompute",
                    "passed": True,
                    "http_status": r_a1.status_code,
                    "wall_ms": ms_a1,
                    "committed_version_after": b_a2["committed_version"],
                    "feedback_id": b_a2["feedback_id"],
                    "feedback_status": b_a2["feedback_status"],
                    "dataset_eligibility": b_a2["dataset_eligibility"],
                    "mode": b_a2["mode"],
                    "rebuilt_objects_count": len(b_a2["scene3d"].get("objects", [])),
                    "downstream_recomputed": bool((b_a1.get("dependency_summary") or {}).get("recomputed_count", 0) > 0),
                })

                # ── Scenario B: Mathematically invalid edit rejected, committed scene intact ──
                r_b = await ac.post(
                    "/api/simulation/steps/edit",
                    headers=hdrs_teacher_a,
                    json={
                        "session_id": sid_a,
                        "problem_key": "sample:chop-thiet-dien-ba-diem",
                        "step_id": "M",
                        "step_index": 5,
                        "previous_instruction": "Xác định trung điểm M của SA",
                        "edited_instruction": "Lấy điểm M thuộc SA sao cho SM/SA = 2",
                        "target_ids": ["M"],
                        "absorbed_ids": [],
                        "scene3d": copy.deepcopy(s11),
                        "client_request_id": "sc-b-1",
                        "client_seq": 3,
                        "expected_committed_version": 2,
                    },
                )
                # Also collinear points on s11
                sid_b = f"svaf-sc-b-{uuid.uuid4().hex[:8]}"
                r_b_col = await ac.post(
                    "/api/simulation/steps/edit",
                    headers=hdrs_teacher_a,
                    json={
                        "session_id": sid_b,
                        "problem_key": "sample:chop-mat-cau-ngoai-tiep",
                        "step_id": "mp_tt_AB",
                        "step_index": 7,
                        "previous_instruction": "Dựng mặt phẳng trung trực (α) của AB",
                        "edited_instruction": "Dựng mặt phẳng (P) đi qua điểm A, O, C",
                        "target_ids": ["mp_tt_AB"],
                        "absorbed_ids": ["M_AB"],
                        "scene3d": copy.deepcopy(s11),
                        "client_request_id": "sc-b-col",
                        "client_seq": 1,
                    },
                )
                state_a_after_b = (await ac.get(f"/api/simulation/sessions/{sid_a}/state", headers=hdrs_teacher_a)).json()
                b_col_json = r_b_col.json()
                assert r_b_col.status_code == 422 and b_col_json["error_code"] == "COLLINEAR_POINTS"
                assert state_a_after_b["committed_version"] == 2
                scenario_results.append({
                    "scenario_id": "B_invalid_math_rejected_state_preserved",
                    "passed": r_b_col.status_code == 422 and state_a_after_b["committed_version"] == 2,
                    "http_status": r_b_col.status_code,
                    "error_code": b_col_json["error_code"],
                    "draft_preserved": b_col_json["draft_preserved"],
                    "session_a_committed_version_preserved": state_a_after_b["committed_version"],
                })

                # ── Scenario C: Equivalent alternative construction method edit ──
                sid_c = f"svaf-sc-c-{uuid.uuid4().hex[:8]}"
                r_c = await ac.post(
                    "/api/simulation/steps/edit",
                    headers=hdrs_teacher_a,
                    json={
                        "session_id": sid_c,
                        "problem_key": "sample:chop-mat-cau-ngoai-tiep",
                        "step_id": "mp_tt_AB",
                        "step_index": 7,
                        "previous_instruction": "Dựng mặt phẳng trung trực (α) của cạnh AB",
                        "edited_instruction": "Dựng mặt phẳng trung trực (α) của cạnh SB",
                        "target_ids": ["mp_tt_AB"],
                        "absorbed_ids": ["M_AB"],
                        "scene3d": copy.deepcopy(s11),
                        "client_request_id": "sc-c-1",
                        "client_seq": 1,
                    },
                )
                b_c = r_c.json()
                assert r_c.status_code == 200 and b_c.get("status") == "committed"
                scenario_results.append({
                    "scenario_id": "C_equivalent_alternative_method",
                    "passed": True,
                    "http_status": r_c.status_code,
                    "equivalence_info": b_c.get("equivalence_info"),
                    "mode": b_c["mode"],
                    "feedback_id": b_c["feedback_id"],
                })

                # ── Scenario D: Valid non-preferred edit (section changes meaningfully, still valid geometry) ──
                sid_d = f"svaf-sc-d-{uuid.uuid4().hex[:8]}"
                r_d = await ac.post(
                    "/api/simulation/steps/edit",
                    headers=hdrs_teacher_a,
                    json={
                        "session_id": sid_d,
                        "problem_key": "sample:chop-thiet-dien-ba-diem",
                        "step_id": "M",
                        "step_index": 5,
                        "previous_instruction": "Xác định trung điểm M của SA",
                        "edited_instruction": "Lấy điểm M thuộc SA sao cho SM/SA = 3/4",
                        "target_ids": ["M"],
                        "absorbed_ids": [],
                        "scene3d": copy.deepcopy(s1),
                        "client_request_id": "sc-d-1",
                        "client_seq": 1,
                    },
                )
                b_d = r_d.json()
                assert r_d.status_code == 200 and b_d.get("status") == "committed"
                scenario_results.append({
                    "scenario_id": "D_valid_non_preferred_edit",
                    "passed": True,
                    "http_status": r_d.status_code,
                    "feedback_status": b_d["feedback_status"],
                    "dataset_eligibility": b_d["dataset_eligibility"],
                    "equivalence_info": b_d.get("equivalence_info"),
                    "honest_note": "Geometrically verified edit persists with GEOMETRY_VERIFIED + ELIGIBLE, pending manual approval under current policy (NOT auto-promoted).",
                })

                # ── Scenario E: Broken dependency rejected ──
                sid_e = f"svaf-sc-e-{uuid.uuid4().hex[:8]}"
                r_e = await ac.post(
                    "/api/simulation/steps/edit",
                    headers=hdrs_teacher_a,
                    json={
                        "session_id": sid_e,
                        "problem_key": "sample:chop-mat-cau-ngoai-tiep",
                        "step_id": "mp_tt_AB",
                        "step_index": 7,
                        "previous_instruction": "Dựng mặt phẳng trung trực (α) của AB",
                        "edited_instruction": "Dựng mặt phẳng trung trực (P) của cạnh SZ.",
                        "target_ids": ["mp_tt_AB"],
                        "absorbed_ids": ["M_AB"],
                        "scene3d": copy.deepcopy(s11),
                        "client_request_id": "sc-e-1",
                        "client_seq": 1,
                    },
                )
                b_e = r_e.json()
                assert r_e.status_code == 422 and b_e["error_code"] == "MISSING_DEPENDENCY"
                scenario_results.append({
                    "scenario_id": "E_broken_dependency_rejected",
                    "passed": True,
                    "http_status": r_e.status_code,
                    "error_code": b_e["error_code"],
                    "draft_preserved": b_e["draft_preserved"],
                })

                # ── Scenario F: Student role hard-blocked 403 on edit & feedback approval ──
                r_f_edit = await ac.post(
                    "/api/simulation/steps/edit",
                    headers=hdrs_student,
                    json={
                        "session_id": f"svaf-sc-f-{uuid.uuid4().hex[:8]}",
                        "problem_key": "sample:chop-thiet-dien-ba-diem",
                        "step_id": "M",
                        "step_index": 5,
                        "previous_instruction": "Xác định trung điểm M của SA",
                        "edited_instruction": "Lấy điểm M thuộc SA sao cho SM/SA = 1/4",
                        "target_ids": ["M"],
                        "absorbed_ids": [],
                        "scene3d": copy.deepcopy(s1),
                        "client_request_id": "sc-f-1",
                        "client_seq": 1,
                    },
                )
                r_f_app = await ac.post(
                    f"/api/simulation/feedback/{b_a2['feedback_id']}/approve",
                    headers=hdrs_student,
                    json={"approved": True, "promote_to_training": False, "reviewer_note": "student-attempt"},
                )
                assert r_f_edit.status_code == 403 and r_f_app.status_code == 403
                scenario_results.append({
                    "scenario_id": "F_student_role_blocked",
                    "passed": True,
                    "edit_status": r_f_edit.status_code,
                    "approve_status": r_f_app.status_code,
                })

                # ── Scenario G: Unsupported curved / readout quantity / freeform syntax rejected ──
                r_g_syntax = await ac.post(
                    "/api/simulation/steps/edit",
                    headers=hdrs_teacher_a,
                    json={
                        "session_id": f"svaf-sc-g-{uuid.uuid4().hex[:8]}",
                        "problem_key": "sample:chop-mat-cau-ngoai-tiep",
                        "step_id": "mp_tt_AB",
                        "step_index": 7,
                        "previous_instruction": "Dựng mặt phẳng trung trực (α) của AB",
                        "edited_instruction": "Dựng mặt xoắn ốc đi qua A, B, C, S",
                        "target_ids": ["mp_tt_AB"],
                        "absorbed_ids": ["M_AB"],
                        "scene3d": copy.deepcopy(s11),
                        "client_request_id": "sc-g-syn",
                        "client_seq": 1,
                    },
                )
                # Curved axial / quantity step direct StepEditRefusal checks on hinh-non-cat-song-song-day
                qty_refusal_code = None
                curved_refusal_code = None
                try:
                    SE.execute_step_edit(
                        scene3d=copy.deepcopy(s_cone),
                        step_id="S_td",
                        step_index=18,
                        previous_instruction="Tính diện tích thiết diện",
                        edited_instruction="Lấy trung điểm K của SO",
                        target_ids=["S_td"],
                        absorbed_ids=[],
                        scene_hooks=DEFAULT_SCENE3D_HOOKS,
                    )
                except SE.StepEditRefusal as exc:
                    qty_refusal_code = exc.error_code
                try:
                    SE.execute_step_edit(
                        scene3d=copy.deepcopy(s_cone),
                        step_id="non",
                        step_index=1,
                        previous_instruction="Dựng hình nón tròn xoay",
                        edited_instruction="Dựng hình nón tròn xoay bán kính 9",
                        target_ids=["non"],
                        absorbed_ids=[],
                        scene_hooks=DEFAULT_SCENE3D_HOOKS,
                    )
                except SE.StepEditRefusal as exc:
                    curved_refusal_code = exc.error_code
                assert r_g_syntax.status_code == 422
                scenario_results.append({
                    "scenario_id": "G_unsupported_syntax_curved_and_readout",
                    "passed": r_g_syntax.status_code == 422 and qty_refusal_code == "READOUT_STEP_NOT_EDITABLE" and curved_refusal_code == "UNSUPPORTED_CURVED_OR_FREEFORM_STEP",
                    "syntax_http_status": r_g_syntax.status_code,
                    "syntax_error_code": r_g_syntax.json().get("error_code"),
                    "quantity_refusal_code": qty_refusal_code,
                    "curved_solid_refusal_code": curved_refusal_code,
                })

                # ── Scenario H: Idempotent duplicate requestId vs new requestId + /steps/cancel ──
                r_h_replay = await ac.post(
                    "/api/simulation/steps/edit",
                    headers=hdrs_teacher_a,
                    json={
                        "session_id": sid_a,
                        "problem_key": "sample:chop-thiet-dien-ba-diem",
                        "step_id": "M",
                        "step_index": 5,
                        "previous_instruction": "Lấy điểm M thuộc SA sao cho SM/SA = 1/4",
                        "edited_instruction": "Xác định trung điểm M của SA",
                        "target_ids": ["M"],
                        "absorbed_ids": [],
                        "scene3d": copy.deepcopy(s1),
                        "client_request_id": "sc-a-2",
                        "client_seq": 2,
                    },
                )
                r_h_cancel = await ac.post(
                    "/api/simulation/steps/cancel",
                    headers=hdrs_teacher_a,
                    json={"session_id": sid_a, "client_request_id": "sc-h-pending-cancel", "only_if_uncommitted": True},
                )
                r_h_after_cancel = await ac.post(
                    "/api/simulation/steps/edit",
                    headers=hdrs_teacher_a,
                    json={
                        "session_id": sid_a,
                        "problem_key": "sample:chop-thiet-dien-ba-diem",
                        "step_id": "M",
                        "step_index": 5,
                        "previous_instruction": "M",
                        "edited_instruction": "Lấy điểm M thuộc SA sao cho SM/SA = 1/4",
                        "target_ids": ["M"],
                        "absorbed_ids": [],
                        "scene3d": copy.deepcopy(s1),
                        "client_request_id": "sc-h-pending-cancel",
                        "client_seq": 4,
                    },
                )
                b_h_rep = r_h_replay.json()
                assert r_h_replay.status_code == 200 and b_h_rep["idempotent_replay"] is True
                assert b_h_rep["revision_id"] == b_a2["revision_id"]
                assert r_h_cancel.status_code == 200 and r_h_cancel.json()["cancelled"] is True
                assert r_h_after_cancel.status_code == 409 and r_h_after_cancel.json()["error_code"] == "EDIT_CANCELLED"
                scenario_results.append({
                    "scenario_id": "H_idempotent_replay_and_cancel",
                    "passed": True,
                    "replay_status": r_h_replay.status_code,
                    "idempotent_replay": b_h_rep["idempotent_replay"],
                    "same_revision_id": b_h_rep["revision_id"] == b_a2["revision_id"],
                    "cancel_status": r_h_cancel.status_code,
                    "post_cancel_error_code": r_h_after_cancel.json()["error_code"],
                })

                # ── Scenario I: Stale expected_committed_version & stale client_seq ──
                r_i_stale_ver = await ac.post(
                    "/api/simulation/steps/edit",
                    headers=hdrs_teacher_a,
                    json={
                        "session_id": sid_a,
                        "problem_key": "sample:chop-thiet-dien-ba-diem",
                        "step_id": "M",
                        "step_index": 5,
                        "previous_instruction": "M",
                        "edited_instruction": "Lấy điểm M thuộc SA sao cho SM/SA = 1/3",
                        "target_ids": ["M"],
                        "absorbed_ids": [],
                        "scene3d": copy.deepcopy(s1),
                        "client_request_id": "sc-i-stale-ver",
                        "client_seq": 5,
                        "expected_committed_version": 0,
                    },
                )
                r_i_stale_seq = await ac.post(
                    "/api/simulation/steps/edit",
                    headers=hdrs_teacher_a,
                    json={
                        "session_id": sid_a,
                        "problem_key": "sample:chop-thiet-dien-ba-diem",
                        "step_id": "M",
                        "step_index": 5,
                        "previous_instruction": "M",
                        "edited_instruction": "Lấy điểm M thuộc SA sao cho SM/SA = 1/3",
                        "target_ids": ["M"],
                        "absorbed_ids": [],
                        "scene3d": copy.deepcopy(s1),
                        "client_request_id": "sc-i-stale-seq",
                        "client_seq": 1,
                    },
                )
                assert r_i_stale_ver.status_code == 409 and r_i_stale_ver.json()["error_code"] == "STALE_REVISION_CONFLICT"
                assert r_i_stale_seq.status_code == 409 and r_i_stale_seq.json()["error_code"] == "EDIT_SUPERSEDED"
                scenario_results.append({
                    "scenario_id": "I_stale_version_and_seq_conflicts",
                    "passed": True,
                    "stale_version_code": r_i_stale_ver.json()["error_code"],
                    "stale_seq_code": r_i_stale_seq.json()["error_code"],
                })

                # ── Scenario J: Cross-owner isolation + promote_to_training governance + state integrity ──
                r_j_iso = await ac.get(f"/api/simulation/sessions/{sid_a}/state", headers=hdrs_teacher_b)
                r_j_teacher_promote = await ac.post(
                    f"/api/simulation/feedback/{b_a2['feedback_id']}/approve",
                    headers=hdrs_teacher_a,
                    json={"approved": True, "promote_to_training": True, "reviewer_note": "teacher-promote-attempt"},
                )
                r_j_admin_promote = await ac.post(
                    f"/api/simulation/feedback/{b_a2['feedback_id']}/approve",
                    headers=hdrs_admin,
                    json={"approved": True, "promote_to_training": True, "reviewer_note": "svaf-admin-promote"},
                )
                r_j_fb_status_admin = await ac.get("/api/simulation/feedback/status", headers=hdrs_admin)
                state_a_final = (await ac.get(f"/api/simulation/sessions/{sid_a}/state", headers=hdrs_teacher_a)).json()
                assert r_j_iso.status_code == 200 and r_j_iso.json()["found"] is False
                assert r_j_teacher_promote.status_code == 403
                assert r_j_admin_promote.status_code == 200
                j_adm = r_j_admin_promote.json()
                assert j_adm["user_acceptance_status"] == "TRAINING_ELIGIBLE"
                assert j_adm["dataset_eligibility"] == "ELIGIBLE"
                assert state_a_final["committed_version"] == 2
                scenario_results.append({
                    "scenario_id": "J_cross_owner_isolation_and_promotion_governance",
                    "passed": True,
                    "cross_owner_found": r_j_iso.json()["found"],
                    "teacher_promote_status": r_j_teacher_promote.status_code,
                    "admin_promote_status": r_j_admin_promote.status_code,
                    "admin_promote_acceptance_status": j_adm["user_acceptance_status"],
                    "admin_promote_eligibility": j_adm["dataset_eligibility"],
                    "state_a_final_committed_version": state_a_final["committed_version"],
                })
                feedback_lifecycle["admin_feedback_status"] = r_j_fb_status_admin.json()

                # ── Empirical Interoperability Test on B7b_CPSEQ_Rel98 Scene3D payloads ──
                for target_cid, edited_txt in (
                    ("P75_01_dpp_rect_pyr", None),
                    ("P75_57_deep_ratio_dpl", None),
                ):
                    env = next((e for e in b7b_envs if e.get("svaf_meta", {}).get("case_id") == target_cid), None)
                    if not env:
                        continue
                    sc_b7b = copy.deepcopy(env["scene3d"])
                    editable = _find_editable_step(sc_b7b, "point3")
                    if not editable:
                        b7b_interop_results.append({
                            "case_id": target_cid,
                            "point_step_found": False,
                            "supported": False,
                            "reason": "no_point3_formation_step",
                        })
                        continue
                    st = editable["step"]
                    oid = str(editable["target_id"])
                    instr = edited_txt or f"Lấy trung điểm {oid} của SA"
                    r_int = await ac.post(
                        "/api/simulation/steps/edit",
                        headers=hdrs_teacher_a,
                        json={
                            "session_id": f"svaf-b7b-{target_cid}",
                            "problem_key": f"b7b:{target_cid}",
                            "step_id": str(st.get("step_id") or oid),
                            "step_index": int(st.get("step_index", 0)),
                            "previous_instruction": str(st.get("title") or st.get("learner_text") or oid),
                            "edited_instruction": instr,
                            "target_ids": [oid],
                            "absorbed_ids": [],
                            "scene3d": sc_b7b,
                            "client_request_id": f"b7b-{target_cid}-1",
                            "client_seq": 1,
                        },
                    )
                    bj = r_int.json()
                    b7b_interop_results.append({
                        "case_id": target_cid,
                        "step_id": str(st.get("step_id") or oid),
                        "step_index": int(st.get("step_index", 0)),
                        "obj_origin_fields": sorted(list(editable["obj"].keys())),
                        "http_status": r_int.status_code,
                        "verified": r_int.status_code == 200 and bj.get("status") == "committed",
                        "error_code": bj.get("error_code"),
                        "failed_stage": bj.get("failed_stage"),
                        "learner_error": bj.get("learner_error"),
                    })

        try:
            asyncio.run(_run_http())

            with TestSession() as db:
                db_counts = {
                    "sessions": int(db.execute(select(func.count()).select_from(StepEditSessionRecord)).scalar() or 0),
                    "revisions_total": int(db.execute(select(func.count()).select_from(StepEditRevisionRecord)).scalar() or 0),
                    "revisions_passed": int(
                        db.execute(
                            select(func.count()).select_from(StepEditRevisionRecord).where(
                                StepEditRevisionRecord.validation_status == "PASSED"
                            )
                        ).scalar()
                        or 0
                    ),
                    "feedback_total": int(db.execute(select(func.count()).select_from(VerifiedStepFeedbackRecord)).scalar() or 0),
                    "feedback_promoted": int(
                        db.execute(
                            select(func.count()).select_from(VerifiedStepFeedbackRecord).where(
                                VerifiedStepFeedbackRecord.user_acceptance_status == "TRAINING_ELIGIBLE",
                                VerifiedStepFeedbackRecord.dataset_eligibility == "ELIGIBLE",
                            )
                        ).scalar()
                        or 0
                    ),
                }
                ds_export = FD.export_step_feedback_dataset(db)
                feedback_lifecycle["promoted_export_count"] = ds_export["eligible_deduplicated_count"]
                feedback_lifecycle["split_counts"] = ds_export["split_counts"]
                feedback_lifecycle["quarantined_count"] = ds_export["quarantined_count"]
                feedback_lifecycle["export_schema_version"] = ds_export.get("schema_version")
                feedback_lifecycle["model_status"] = FD.MODEL_STATUS
                bm = FD.UntrainedLocalStepIntentAdapter().evaluate_benchmark()
                feedback_lifecycle["untrained_adapter_benchmark"] = {
                    k: bm[k]
                    for k in (
                        "model_status",
                        "model_trained",
                        "adapter_mode",
                        "case_count",
                        "passed_count",
                        "parser_baseline_accuracy",
                    )
                }
        finally:
            test_engine.dispose()

        # Run isolated DRY_RUN Model 2 corrective lifecycle smoke (zero production weight mutation)
        rel98_before = S.sha256_file(S.BACKEND_DIR / S.P.MODEL2_POLICY_PROFILES[S.REL98_PROFILE]["default_path"])
        vcl_smoke = VCL.run_isolated_model2_retraining_smoke(work_dir=td_path / "vcl_smoke")
        rel98_after = S.sha256_file(S.BACKEND_DIR / S.P.MODEL2_POLICY_PROFILES[S.REL98_PROFILE]["default_path"])
        assert rel98_before == S.REL98_SHA256 and rel98_after == S.REL98_SHA256

    db_mod.engine = orig_db_engine
    db_mod.SessionLocal = orig_db_sessionlocal
    step_edit_router.SessionLocal = orig_router_sessionlocal

    all_scenarios_ok = len(scenario_results) == 10 and all(s["passed"] for s in scenario_results)
    payload = {
        "schema_version": "svaf-cycle2-step-editor-backend/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "scenarios_count": len(scenario_results),
        "scenarios_passed": sum(1 for s in scenario_results if s["passed"]),
        "all_scenarios_passed": all_scenarios_ok,
        "scenarios": scenario_results,
        "b7b_scene3d_interoperability": b7b_interop_results,
        "db_persistence_counts": db_counts,
        "feedback_lifecycle": feedback_lifecycle,
        "isolated_model2_corrective_smoke": {
            **vcl_smoke,
            "rel98_immutable_verified": rel98_after == S.REL98_SHA256,
        },
    }
    S.write_json_clean(dirs["raw"] / "svaf_cycle2_step_editor_backend.json", payload)
    print(f"SVAF_CYCLE2_PY_DONE scenarios={len(scenario_results)} passed={payload['scenarios_passed']} b7b_interop={len(b7b_interop_results)}", flush=True)
    return 0 if all_scenarios_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
