# -*- coding: utf-8 -*-
"""Comprehensive verification suite for AXO Editable Construction Steps & Feedback Pipeline.

Covers:
- Zero-LLM Vietnamese step parser & equivalence detection
- Dependency DAG cycle & missing-reference detection
- Topological partial rebuild on Sample 11 (chop-mat-cau-ngoai-tiep) and Sample 1 (chop-thiet-dien-ba-diem)
- Exact Kernel (Fraction / Radical / Gram Metric) verification & continuity checks
- Fail-closed HTTP 422 rollback preserving last committed Scene3D and revision logs
- Owner isolation, zero AI quota consumption, reload state restoration
- Verified feedback lifecycle, contradiction quarantine, leakage-free splits, and MODEL_NOT_TRAINED reporting
"""
from __future__ import annotations

import copy
import json
import re
import sys
import uuid
from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from tests.frozen_circumsphere_sample import with_frozen_circumsphere  # C178: bài 11 ba mặt phẳng, đóng băng
from sqlalchemy import func, select

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR / "scripts") not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR / "scripts"))

import build_advanced_geometry_samples as adv_samples
from app.main import app
from app.persistence.classroom_models import AnalysisUsageLedger, AuthSession
from app.persistence.db import SessionLocal
from app.persistence.step_edit_models import (
    StepEditRevisionRecord,
    StepEditSessionRecord,
    VerifiedStepFeedbackRecord,
    ensure_step_edit_tables,
)
from app.simulation.geometry.exact import Point3, hf
from app.simulation.geometry_functions.feedback_dataset import (
    DATASET_SCHEMA_VERSION,
    FIXED_STEP_PARSER_BENCHMARK,
    MODEL_STATUS,
    UntrainedLocalStepIntentAdapter,
    approve_step_feedback,
    canonical_problem_group_key,
    export_step_feedback_dataset,
)
from app.ai.step_edit_route import execute_step_edit
from tests.step_edit_auth_helper import step_editor_auth_headers
from tests.teacher_corrections import LIVE_PROBLEM, RIGHT_FOOT_PROBLEM, served_plan_context
from app.simulation.geometry_functions.step_editor import (
    StepEditRefusal,
    build_construction_dependency_graph,
    parse_vietnamese_construction_step,
)


@pytest.fixture(scope="module")
def advanced_samples_by_id() -> dict[str, dict]:
    ensure_step_edit_tables()
    rows = with_frozen_circumsphere(adv_samples.build_all_advanced_samples(), internal=True)
    return {item["id"]: item for item in rows}


def _earlier_sample(sample_id: str) -> dict:
    """The scene of one of the samples kept for older links."""
    path = Path(__file__).resolve().parents[3] / "frontend" / "src" / "data" / "geometry-samples.json"
    rows = json.loads(path.read_text(encoding="utf-8"))["samples"]
    return next(row["envelope"]["scene3d"] for row in rows if row["id"] == sample_id)


def _find_obj(scene: dict, oid: str) -> dict | None:
    return next((o for o in scene.get("objects") or [] if o.get("id") == oid), None)


def _exact_xyz_equal(a: list, b: list) -> bool:
    from app.simulation.geometry.radical import parse_exact

    return len(a) == len(b) == 3 and all(parse_exact(a[i]) == parse_exact(b[i]) for i in range(3))


# ── Test 3: Parser & Semantic Equivalence ─────────────────────────────────────


def test_parser_supports_compound_midpoint_and_perpendicular_plane():
    text = "Xác định trung điểm H của AB, dựng mặt phẳng (α) đi qua H và vuông góc với AB."
    parsed = parse_vietnamese_construction_step(text)
    assert [c.op for c in parsed.clauses] == ["midpoint", "plane_perpendicular_to_line"]
    assert parsed.clauses[0].output_symbol == "H"
    assert parsed.clauses[0].point_inputs == ("A", "B")
    assert parsed.clauses[1].output_symbol == "(α)"
    assert parsed.clauses[1].point_inputs == ("H", "A", "B")
    assert parsed.clauses[1].line_inputs == ()
    assert parsed.registry_operations == ("midpoint", "plane_perpendicular_to_line")


def test_parser_precondition_rejects_missing_inline_point_h(advanced_samples_by_id):
    scene = copy.deepcopy(advanced_samples_by_id["chop-mat-cau-ngoai-tiep"]["envelope"]["scene3d"])
    with pytest.raises(StepEditRefusal) as exc_info:
        execute_step_edit(
            scene3d=scene,
            step_id="mp_tt_AB",
            step_index=7,
            previous_instruction="Dựng mặt phẳng trung trực (α) của cạnh AB",
            edited_instruction="Dựng mặt phẳng (α) đi qua H và vuông góc với AB.",
            target_ids=["mp_tt_AB"],
            absorbed_ids=["M_AB"],
        )
    assert exc_info.value.error_code == "MISSING_DEPENDENCY"
    assert exc_info.value.failed_stage == "planner"


# ── Test 4: Refusals (Unsupported, Cycle, Degenerate, Curved) ────────────────


def test_step_editor_rejects_cycle_and_collinear_and_curved(advanced_samples_by_id):
    scene = copy.deepcopy(advanced_samples_by_id["chop-mat-cau-ngoai-tiep"]["envelope"]["scene3d"])

    # Unsupported freeform phrasing
    with pytest.raises(StepEditRefusal) as e1:
        execute_step_edit(
            scene3d=scene,
            step_id="mp_tt_AB",
            step_index=7,
            previous_instruction="Dựng mặt phẳng trung trực (α) của cạnh AB",
            edited_instruction="Làm đẹp hình chóp tự động.",
            target_ids=["mp_tt_AB"],
        )
    assert e1.value.error_code == "UNSUPPORTED_STEP_SYNTAX"

    # Curved out-of-scope refusal
    with pytest.raises(StepEditRefusal) as e2:
        execute_step_edit(
            scene3d=scene,
            step_id="mp_tt_AB",
            step_index=7,
            previous_instruction="Dựng mặt phẳng trung trực (α) của cạnh AB",
            edited_instruction="Vẽ mặt nón ngoại tiếp đáy hình vuông.",
            target_ids=["mp_tt_AB"],
        )
    assert e2.value.error_code == "UNSUPPORTED_CURVED_OR_FREEFORM_STEP"

    # Cycle detection: editing early point M using downstream circumscribed center I
    with pytest.raises(StepEditRefusal) as e3:
        execute_step_edit(
            scene3d=scene,
            step_id="M",
            step_index=5,
            previous_instruction="Xác định trung điểm M của SA",
            edited_instruction="Xác định trung điểm M của I và A.",
            target_ids=["M"],
        )
    assert e3.value.error_code == "CYCLE_DEPENDENCY"

    # Zero-length segment operand ("OO") on valid existing point O
    with pytest.raises(StepEditRefusal) as e4:
        execute_step_edit(
            scene3d=scene,
            step_id="mp_tt_AB",
            step_index=7,
            previous_instruction="Dựng mặt phẳng trung trực (α) của cạnh AB",
            edited_instruction="Dựng mặt phẳng (β) qua O và vuông góc với OO.",
            target_ids=["mp_tt_AB"],
        )
    assert e4.value.error_code == "INVALID_OPERAND"


# ── Test 5: Sample 11 Partial Topological Rebuild & Equivalence ──────────────


def test_sample11_compound_midpoint_and_perpendicular_plane_partial_rebuild(advanced_samples_by_id):
    base_scene = copy.deepcopy(advanced_samples_by_id["chop-mat-cau-ngoai-tiep"]["envelope"]["scene3d"])

    result = execute_step_edit(
        scene3d=base_scene,
        step_id="mp_tt_AB",
        step_index=7,
        previous_instruction="Dựng mặt phẳng trung trực (α) của cạnh AB",
        edited_instruction="Xác định trung điểm H của AB, dựng mặt phẳng (α) đi qua H và vuông góc với AB.",
        target_ids=["mp_tt_AB"],
        absorbed_ids=["M_AB"],
    )

    assert result["status"] == "committed"
    assert result["mode"] == "PARTIAL_TOPOLOGICAL_REBUILD"
    assert "H" in result["dependency_summary"]["created_ids"]
    assert "M_AB" in result["dependency_summary"]["retired_ids"]

    recomputed = set(result["dependency_summary"]["recomputed_ids"])
    skipped = set(result["dependency_summary"]["skipped_unaffected_ids"])
    # Transitive closure downstream of mp_tt_AB must include truc_day, I, R, V_cau, cau_ngoai_tiep
    assert {"truc_day", "I", "cau_ngoai_tiep", "R", "V_cau"}.issubset(recomputed)
    # Earlier / parallel independent objects MUST be skipped cleanly
    assert {"O", "M", "mp_tt_AD", "mp_tt_SA", "S", "A", "B", "C", "D"}.issubset(skipped)

    rebuilt = result["scene3d"]
    h_obj = _find_obj(rebuilt, "H")
    assert h_obj is not None
    assert h_obj["type"] == "point3"
    assert h_obj["notation"] == "H"
    assert "Trung điểm" in h_obj["label"]
    assert h_obj["source"]["inline_step_parent"] == "mp_tt_AB"
    assert _find_obj(rebuilt, "M_AB") is None

    a_xyz = _find_obj(rebuilt, "A")["xyz"]
    b_xyz = _find_obj(rebuilt, "B")["xyz"]
    from app.simulation.geometry.radical import parse_exact

    expected_mid = [(parse_exact(a_xyz[i]) + parse_exact(b_xyz[i])) / 2 for i in range(3)]
    assert all(parse_exact(h_obj["xyz"][i]) == expected_mid[i] for i in range(3))

    # Validation checks pass including continuity and bisector verification
    assert result["validation_result"]["passed"] is True
    assert result["validation_result"]["continuity"]["passed"] is True

    # Follow-up wording-only equivalence edit (now H already exists on canvas!)
    equiv_result = execute_step_edit(
        scene3d=rebuilt,
        step_id="mp_tt_AB",
        step_index=7,
        previous_instruction="Xác định trung điểm H của AB, dựng mặt phẳng (α) đi qua H và vuông góc với AB.",
        edited_instruction="Dựng mặt phẳng (α) qua H vuông góc với AB.",
        target_ids=["mp_tt_AB"],
        step_overrides=result["step_overrides"],
    )
    assert equiv_result["status"] == "committed"
    assert equiv_result["mode"] == "NO_OP_EQUIVALENT"
    assert equiv_result["before_after_diff"]["changed"] is False


def test_sample1_geometry_changing_edit_updates_downstream_section_diff(advanced_samples_by_id):
    base_scene = copy.deepcopy(advanced_samples_by_id["chop-thiet-dien-ba-diem"]["envelope"]["scene3d"])
    objs = base_scene["objects"]
    # Find divide/midpoint step in sample 1 (point K/M/N/P depends on edge)
    editable_pt = next(
        o
        for o in objs
        if o.get("type") == "point3"
        and o.get("origin") == "derived"
        and len(o.get("depends") or []) == 2
        and all(_find_obj(base_scene, d).get("type") == "point3" for d in o["depends"])
    )
    oid = editable_pt["id"]
    p1, p2 = editable_pt["depends"]

    result = execute_step_edit(
        scene3d=base_scene,
        step_id=oid,
        step_index=2,
        previous_instruction=editable_pt.get("label") or oid,
        edited_instruction=f"Lấy điểm {oid} trên {p1}{p2} sao cho {p1}{oid} = 2{oid}{p2}.",
        target_ids=[oid],
    )
    assert result["status"] == "committed"
    assert result["before_after_diff"]["changed"] is True
    assert oid in result["before_after_diff"]["changed_objects"]
    before_xyz = result["before_after_diff"]["changed_objects"][oid]["before"]["xyz"]
    after_xyz = result["before_after_diff"]["changed_objects"][oid]["after"]["xyz"]
    assert not _exact_xyz_equal(before_xyz, after_xyz)

    # Confirm skipped objects outside oid's downstream closure remained byte-identical
    for skipped_id in result["dependency_summary"]["skipped_unaffected_ids"][:10]:
        b_obj = _find_obj(base_scene, skipped_id)
        a_obj = _find_obj(result["scene3d"], skipped_id)
        if b_obj and a_obj and "xyz" in b_obj:
            assert b_obj["xyz"] == a_obj["xyz"]


# ── Test 6 & Test 7: HTTP Endpoints, Isolation, Persistence, Feedback & Model Status ──


def test_http_endpoints_commit_rollback_isolation_quota_and_dataset(advanced_samples_by_id):
    client = TestClient(app)
    base_scene = copy.deepcopy(advanced_samples_by_id["chop-mat-cau-ngoai-tiep"]["envelope"]["scene3d"])
    session_id = f"test-sid-{uuid.uuid4().hex[:10]}"
    client_hdr_a = step_editor_auth_headers(role="teacher", tag="owner-a")
    client_hdr_b = step_editor_auth_headers(role="teacher", tag="owner-b")
    admin_hdr = step_editor_auth_headers(role="admin", tag="curator-admin")

    with SessionLocal() as db:
        ledger_before = db.execute(select(func.count()).select_from(AnalysisUsageLedger)).scalar_one()

    # 1. Valid compound edit via API
    res_ok = client.post(
        "/api/simulation/steps/edit",
        headers=client_hdr_a,
        json={
            "session_id": session_id,
            "problem_key": "chop-mat-cau-ngoai-tiep",
            "step_id": "mp_tt_AB",
            "step_index": 7,
            "previous_instruction": "Dựng mặt phẳng trung trực (α) của cạnh AB",
            "edited_instruction": "Xác định trung điểm H của AB, dựng mặt phẳng (α) đi qua H và vuông góc với AB.",
            "target_ids": ["mp_tt_AB"],
            "absorbed_ids": ["M_AB"],
            "scene3d": base_scene,
        },
    )
    assert res_ok.status_code == 200, res_ok.text
    body_ok = res_ok.json()
    assert body_ok["status"] == "committed"
    assert body_ok["llm_calls"] == 0
    assert body_ok["quota_charged"] is False
    assert body_ok["feedback_status"] == "GEOMETRY_VERIFIED"
    assert body_ok["dataset_eligibility"] == "INELIGIBLE"
    committed_digest = body_ok["after_scene_digest"]
    good_feedback_id = body_ok["feedback_id"]

    # 2. Invalid edit -> HTTP 422 rollback, committed Scene3D untouched!
    res_bad = client.post(
        "/api/simulation/steps/edit",
        headers=client_hdr_a,
        json={
            "session_id": session_id,
            "problem_key": "chop-mat-cau-ngoai-tiep",
            "step_id": "mp_tt_AB",
            "step_index": 7,
            "previous_instruction": "Xác định trung điểm H của AB, dựng mặt phẳng (α) đi qua H và vuông góc với AB.",
            "edited_instruction": "Dựng mặt phẳng (α) đi qua Q và vuông góc với AB.",
            "target_ids": ["mp_tt_AB"],
            "scene3d": body_ok["scene3d"],
        },
    )
    assert res_bad.status_code == 422
    body_bad = res_bad.json()
    assert body_bad["status"] == "rolled_back"
    assert body_bad["error_code"] == "MISSING_DEPENDENCY"
    assert body_bad["draft_preserved"] is True
    assert body_bad["preserved_scene_digest"] == committed_digest
    bad_feedback_id = body_bad["feedback_id"]

    # 3. Reload state persistence restores committed scene with H, not rolled back!
    res_state = client.get(f"/api/simulation/sessions/{session_id}/state", headers=client_hdr_a)
    assert res_state.status_code == 200
    state_body = res_state.json()
    assert state_body["found"] is True
    assert state_body["revision_count"] == 2
    assert state_body["revisions"][0]["execution_status"] == "COMMITTED"
    assert state_body["revisions"][1]["execution_status"] == "ROLLED_BACK"
    assert _find_obj(state_body["committed_scene"], "H") is not None

    # 4. Owner isolation: owner B cannot read owner A's session or approve owner A's feedback
    res_iso = client.get(f"/api/simulation/sessions/{session_id}/state", headers=client_hdr_b)
    assert res_iso.status_code == 200
    assert res_iso.json()["found"] is False

    res_cross_approve = client.post(
        f"/api/simulation/feedback/{good_feedback_id}/approve",
        headers=client_hdr_b,
        json={"approved": True},
    )
    assert res_cross_approve.status_code == 404

    # 5. Rejected edit cannot be approved into training dataset
    res_fail_approve = client.post(
        f"/api/simulation/feedback/{bad_feedback_id}/approve",
        headers=client_hdr_a,
        json={"approved": True},
    )
    assert res_fail_approve.status_code == 422

    # 6. Teacher cannot promote to training directly (403); Admin CAN promote verified edit to TRAINING_ELIGIBLE
    res_teacher_promote = client.post(
        f"/api/simulation/feedback/{good_feedback_id}/approve",
        headers=client_hdr_a,
        json={"approved": True, "promote_to_training": True, "reviewer_note": "Teacher attempt"},
    )
    assert res_teacher_promote.status_code == 403

    res_approve = client.post(
        f"/api/simulation/feedback/{good_feedback_id}/approve",
        headers=admin_hdr,
        json={"approved": True, "promote_to_training": True, "reviewer_note": "Exact verified"},
    )
    assert res_approve.status_code == 200
    assert res_approve.json()["user_acceptance_status"] == "TRAINING_ELIGIBLE"
    assert res_approve.json()["dataset_eligibility"] == "ELIGIBLE"

    # 7. Honest local model status endpoint
    res_status = client.get("/api/simulation/feedback/status", headers=client_hdr_a)
    assert res_status.status_code == 200
    status_body = res_status.json()
    assert status_body["model_status"] == "MODEL_NOT_TRAINED"
    assert status_body["model_trained"] is False
    assert status_body["training_eligible_count"] >= 1

    # 8. Zero quota charged
    with SessionLocal() as db:
        ledger_after = db.execute(select(func.count()).select_from(AnalysisUsageLedger)).scalar_one()
        assert ledger_after == ledger_before


def test_feedback_dataset_dedup_quarantine_and_leakage_free_split():
    with SessionLocal() as db:
        ensure_step_edit_tables(db.get_bind())
        tag = uuid.uuid4().hex[:8]
        grp = f"grp-quarantine-{tag}"

        def _add_fb(fid: str, orig: str, corr: str, sig: str):
            row = VerifiedStepFeedbackRecord(
                feedback_id=fid,
                revision_id=f"rev-{fid}",
                owner_scope="test:dataset",
                session_id=f"sid-{tag}",
                problem_group_key=grp,
                original_step=orig,
                corrected_step=corr,
                original_intent_json='{"clauses": []}',
                corrected_intent_json=f'{{"intent_signature": "{sig}", "clauses": []}}',
                geometry_context_json="{}",
                dependency_context_json="{}",
                registry_operations_json='["midpoint"]',
                validation_result_json='{"passed": true}',
                execution_result_json='{"status": "committed"}',
                user_acceptance_status="TRAINING_ELIGIBLE",
                dataset_eligibility="ELIGIBLE",
            )
            db.add(row)
            return row

        # Duplicate pair -> should deduplicate into 1
        _add_fb(f"fb-d1-{tag}", "Dựng (α)", "Gọi H là trung điểm AB.", "sig-unique")
        _add_fb(f"fb-d2-{tag}", "Dựng (α)", "Gọi H là trung điểm AB.", "sig-unique")

        # Contradiction pair -> identical corrected text, differing intent_signature -> quarantined
        _add_fb(f"fb-c1-{tag}", "Dựng (β)", "Dựng (β) qua M.", "sig-A")
        _add_fb(f"fb-c2-{tag}", "Dựng (β)", "Dựng (β) qua M.", "sig-B")
        db.flush()

        manifest = export_step_feedback_dataset(db)
        assert manifest["schema_version"] == DATASET_SCHEMA_VERSION
        assert manifest["model_status"] == MODEL_STATUS == "MODEL_NOT_TRAINED"
        assert manifest["quarantined_count"] >= 2

        # Group-split invariant: no problem_group_key may appear in more than 1 split
        groups_by_split = {
            split_name: {item["problem_group_key"] for item in items}
            for split_name, items in manifest["splits"].items()
        }
        assert groups_by_split["train"].isdisjoint(groups_by_split["val"])
        assert groups_by_split["train"].isdisjoint(groups_by_split["test"])
        assert groups_by_split["val"].isdisjoint(groups_by_split["test"])

        # Clean up test synthetic rows so dev DB stays tidy
        db.rollback()


def test_local_model_adapter_benchmark_reports_not_trained():
    adapter = UntrainedLocalStepIntentAdapter()
    assert adapter.model_status == "MODEL_NOT_TRAINED"
    bench = adapter.evaluate_benchmark()
    assert len(FIXED_STEP_PARSER_BENCHMARK) == 24
    assert bench["model_status"] == "MODEL_NOT_TRAINED"
    assert bench["model_trained"] is False
    assert bench["case_count"] == 24
    assert bench["passed_count"] == 24, [c for c in bench["cases"] if not c["ok"]]
    assert bench["parser_baseline_accuracy"] == 1.0


# ── AXO V2.1 Semantic Stabilization, Role Verification & Counterexamples (§2.2, §8.B) ──


@pytest.mark.parametrize(
    "phrasing",
    [
        "Dựng mặt phẳng (α) đi qua O và vuông góc với AB.",
        "Dựng mặt phẳng (α) đi qua tâm O và vuông góc với AB.",
        "Dựng mặt phẳng (α) qua tâm O của hình vuông ABCD và vuông góc với AB.",
        "Dựng mặt phẳng (α) đi qua trung điểm O của AC và vuông góc với AB.",
        "Dựng (α) đi qua O và vuông góc với AB.",
        "Mặt phẳng (α) đi qua O và vuông góc với AB.",
        "Dựng mặt phẳng (alpha) đi qua O và vuông góc với ab.",
    ],
)
def test_v21_sample11_center_O_variants_rebuild_and_preserve_circumscribed_sphere(advanced_samples_by_id, phrasing):
    base_scene = copy.deepcopy(advanced_samples_by_id["chop-mat-cau-ngoai-tiep"]["envelope"]["scene3d"])
    res = execute_step_edit(
        scene3d=base_scene,
        step_id="mp_tt_AB",
        step_index=7,
        previous_instruction="Dựng mặt phẳng trung trực (α) của cạnh AB",
        edited_instruction=phrasing,
        target_ids=["mp_tt_AB"],
        absorbed_ids=["M_AB"],
    )
    assert res["status"] == "committed"
    assert res["mode"] == "PARTIAL_TOPOLOGICAL_REBUILD"
    assert "M_AB" in res["dependency_summary"]["retired_ids"]
    assert "O" in res["dependency_summary"]["reused_ids"]
    rebuilt = res["scene3d"]
    alpha = _find_obj(rebuilt, "mp_tt_AB")
    assert alpha is not None
    assert alpha["depends"] == ["O", "ab"]
    # Exact mathematical check: (α) passes through O and is identical to perpendicular bisector of AB (point (2,2,0) & normal parallel AB -> contains M_AB (2,0,0))
    from app.simulation.geometry import Plane3, Vec3, predicates as P

    pl = Plane3(Vec3.of(*alpha["point"]), Vec3.of(*alpha["normal"]))
    assert P.point_on_plane(Vec3.of(2, 0, 0), pl)
    assert _find_obj(rebuilt, "I")["xyz"] == ["2", "2", "2"]
    assert _find_obj(rebuilt, "R")["value"] == "2√3"


def test_v21_counterexamples_reject_non_bisector_M_false_center_A_and_missing_O(advanced_samples_by_id):
    base_scene = copy.deepcopy(advanced_samples_by_id["chop-mat-cau-ngoai-tiep"]["envelope"]["scene3d"])

    # 1. Counterexample: M is midpoint of SA, NOT equidistant from A and B -> breaks downstream circumscribed sphere!
    with pytest.raises(StepEditRefusal) as e_m:
        execute_step_edit(
            scene3d=copy.deepcopy(base_scene),
            step_id="mp_tt_AB",
            step_index=7,
            previous_instruction="Dựng mặt phẳng trung trực (α) của cạnh AB",
            edited_instruction="Dựng mặt phẳng (α) đi qua M và vuông góc với AB.",
            target_ids=["mp_tt_AB"],
            absorbed_ids=["M_AB"],
        )
    assert e_m.value.error_code == "DOWNSTREAM_CIRCUMSCRIBED_SPHERE_BROKEN"

    # 2. Counterexample: vertex A falsely claimed to be "tâm A của hình vuông ABCD" -> refused!
    with pytest.raises(StepEditRefusal) as e_a:
        execute_step_edit(
            scene3d=copy.deepcopy(base_scene),
            step_id="mp_tt_AB",
            step_index=7,
            previous_instruction="Dựng mặt phẳng trung trực (α) của cạnh AB",
            edited_instruction="Dựng mặt phẳng (α) qua tâm A của hình vuông ABCD và vuông góc với AB.",
            target_ids=["mp_tt_AB"],
            absorbed_ids=["M_AB"],
        )
    assert e_a.value.error_code == "ROLE_ASSERTION_FAILED"

    # 3. Counterexample: O falsely claimed to be midpoint of AB -> refused!
    with pytest.raises(StepEditRefusal) as e_mid:
        execute_step_edit(
            scene3d=copy.deepcopy(base_scene),
            step_id="mp_tt_AB",
            step_index=7,
            previous_instruction="Dựng mặt phẳng trung trực (α) của cạnh AB",
            edited_instruction="Dựng mặt phẳng (α) đi qua trung điểm O của AB và vuông góc với AB.",
            target_ids=["mp_tt_AB"],
            absorbed_ids=["M_AB"],
        )
    assert e_mid.value.error_code in {"ROLE_ASSERTION_FAILED", "SYMBOL_CONFLICT"}

    # 4. Counterexample: scene where O does NOT exist before step -> missing dependency!
    scene_without_O = copy.deepcopy(base_scene)
    scene_without_O["objects"] = [
        o for o in scene_without_O["objects"] if o["id"] not in ("O", "doan_OI")
    ]
    scene_without_O["events"] = [
        ev for ev in scene_without_O["events"] if ev.get("object") not in ("O", "doan_OI")
    ]
    scene_without_O["formation"] = None
    with pytest.raises(StepEditRefusal) as e_no_o:
        execute_step_edit(
            scene3d=scene_without_O,
            step_id="mp_tt_AB",
            step_index=7,
            previous_instruction="Dựng mặt phẳng trung trực (α) của cạnh AB",
            edited_instruction="Dựng mặt phẳng (α) đi qua O và vuông góc với AB.",
            target_ids=["mp_tt_AB"],
            absorbed_ids=["M_AB"],
        )
    assert e_no_o.value.error_code == "MISSING_DEPENDENCY"


def test_v21_prior_step_ids_and_early_middle_final_chain_plus_http_rollback(advanced_samples_by_id):
    base_scene = copy.deepcopy(advanced_samples_by_id["chop-mat-cau-ngoai-tiep"]["envelope"]["scene3d"])

    # Simulate pedagogical reorder where raw event of O appears after mp_tt_AB, yet UI prior_step_ids has O
    reordered_scene = copy.deepcopy(base_scene)
    evs = reordered_scene["events"]
    ev_o = next(e for e in evs if e.get("object") == "O")
    ev_doan_oi = next(e for e in evs if e.get("object") == "doan_OI")
    evs.remove(ev_o)
    idx_oi = evs.index(ev_doan_oi)
    evs.insert(idx_oi, ev_o)
    for k, e in enumerate(evs):
        e["step_index"] = k
    reordered_scene["formation"] = None

    # Without prior_step_ids, raw order puts O after mp_tt_AB -> CYCLE_DEPENDENCY
    with pytest.raises(StepEditRefusal) as e_raw:
        execute_step_edit(
            scene3d=copy.deepcopy(reordered_scene),
            step_id="mp_tt_AB",
            step_index=7,
            previous_instruction="Dựng mặt phẳng trung trực (α) của cạnh AB",
            edited_instruction="Dựng mặt phẳng (α) đi qua O và vuông góc với AB.",
            target_ids=["mp_tt_AB"],
            absorbed_ids=["M_AB"],
        )
    assert e_raw.value.error_code == "CYCLE_DEPENDENCY"

    # With prior_step_ids from UI plan -> hoists O cleanly with zero continuity errors!
    res_hoisted = execute_step_edit(
        scene3d=copy.deepcopy(reordered_scene),
        step_id="mp_tt_AB",
        step_index=7,
        previous_instruction="Dựng mặt phẳng trung trực (α) của cạnh AB",
        edited_instruction="Dựng mặt phẳng (α) đi qua O và vuông góc với AB.",
        target_ids=["mp_tt_AB"],
        absorbed_ids=["M_AB"],
        prior_step_ids=["A", "B", "C", "D", "day_ABCD", "S", "O", "M"],
    )
    assert res_hoisted["status"] == "committed"
    assert res_hoisted["validation_result"]["passed"] is True

    # Early, middle, final step edits + multi-edit rollback chain over HTTP
    client = TestClient(app)
    sid = f"v21-chain-{uuid.uuid4().hex[:10]}"
    hdr = step_editor_auth_headers(role="teacher", tag="v21-owner")

    # Step 1 (early polygon): edit day_ABCD
    r_early = client.post(
        "/api/simulation/steps/edit",
        headers=hdr,
        json={
            "session_id": sid,
            "problem_key": "chop-mat-cau-ngoai-tiep",
            "step_id": "day_ABCD",
            "step_index": 0,
            "previous_instruction": "Dựng mặt đáy ABCD",
            "edited_instruction": "Dựng đáy ABCD.",
            "target_ids": ["day_ABCD"],
            "absorbed_ids": [],
            "scene3d": base_scene,
        },
    )
    assert r_early.status_code == 200, r_early.text

    # Step 8 (middle): H + perp plane
    r_mid1 = client.post(
        "/api/simulation/steps/edit",
        headers=hdr,
        json={
            "session_id": sid,
            "problem_key": "chop-mat-cau-ngoai-tiep",
            "step_id": "mp_tt_AB",
            "step_index": 7,
            "previous_instruction": "Dựng mặt phẳng trung trực (α) của cạnh AB",
            "edited_instruction": "Xác định trung điểm H của AB, dựng mặt phẳng (α) đi qua H và vuông góc với AB.",
            "target_ids": ["mp_tt_AB"],
            "absorbed_ids": ["M_AB"],
            "prior_step_ids": ["A", "B", "C", "D", "S", "O", "M"],
            "scene3d": r_early.json()["scene3d"],
        },
    )
    assert r_mid1.status_code == 200, r_mid1.text

    # Step 8 again: switch from H to O
    r_mid2 = client.post(
        "/api/simulation/steps/edit",
        headers=hdr,
        json={
            "session_id": sid,
            "problem_key": "chop-mat-cau-ngoai-tiep",
            "step_id": "mp_tt_AB",
            "step_index": 7,
            "previous_instruction": "Xác định trung điểm H của AB, dựng mặt phẳng (α) đi qua H và vuông góc với AB.",
            "edited_instruction": "Dựng mặt phẳng (α) đi qua O và vuông góc với AB.",
            "target_ids": ["mp_tt_AB"],
            "absorbed_ids": [],
            "prior_step_ids": ["A", "B", "C", "D", "S", "O", "M"],
            "scene3d": r_mid1.json()["scene3d"],
        },
    )
    assert r_mid2.status_code == 200, r_mid2.text
    digest_after_o = r_mid2.json()["after_scene_digest"]

    # Step 8 invalid counterexample ("đi qua M") -> HTTP 422 rollback preserves O!
    r_bad_m = client.post(
        "/api/simulation/steps/edit",
        headers=hdr,
        json={
            "session_id": sid,
            "problem_key": "chop-mat-cau-ngoai-tiep",
            "step_id": "mp_tt_AB",
            "step_index": 7,
            "previous_instruction": "Dựng mặt phẳng (α) đi qua O và vuông góc với AB.",
            "edited_instruction": "Dựng mặt phẳng (α) đi qua M và vuông góc với AB.",
            "target_ids": ["mp_tt_AB"],
            "absorbed_ids": [],
            "prior_step_ids": ["A", "B", "C", "D", "S", "O", "M"],
            "scene3d": r_mid2.json()["scene3d"],
        },
    )
    assert r_bad_m.status_code == 422
    assert r_bad_m.json()["error_code"] == "DOWNSTREAM_CIRCUMSCRIBED_SPHERE_BROKEN"
    assert r_bad_m.json()["preserved_scene_digest"] == digest_after_o

    # Final step edit (doan_IA -> Nối đoạn thẳng IB)
    r_late = client.post(
        "/api/simulation/steps/edit",
        headers=hdr,
        json={
            "session_id": sid,
            "problem_key": "chop-mat-cau-ngoai-tiep",
            "step_id": "doan_IA",
            "step_index": 16,
            "previous_instruction": "Nối bán kính IA của mặt cầu",
            "edited_instruction": "Nối đoạn thẳng IB.",
            "target_ids": ["doan_IA"],
            "absorbed_ids": [],
            "prior_step_ids": ["A", "B", "C", "D", "S", "O", "M", "mp_tt_AB", "I"],
            "scene3d": r_mid2.json()["scene3d"],
        },
    )
    assert r_late.status_code == 200, r_late.text
    st = client.get(f"/api/simulation/sessions/{sid}/state", headers=hdr).json()
    assert st["revision_count"] == 5
    assert _find_obj(st["committed_scene"], "mp_tt_AB")["depends"] == ["O", "ab"]
    assert st["revisions"][3]["execution_status"] == "ROLLED_BACK"
    assert st["revisions"][4]["execution_status"] == "COMMITTED"


def test_v22_plane_notation_rename_propagates_to_downstream_steps(advanced_samples_by_id: dict[str, dict]) -> None:
    """V2.2 C.9 / #6: Renaming (α) -> (P) at Step 8 must also update downstream step labels/events."""
    base_scene = copy.deepcopy(advanced_samples_by_id["chop-mat-cau-ngoai-tiep"]["envelope"]["scene3d"])
    res = execute_step_edit(
        scene3d=base_scene,
        step_id="mp_tt_AB",
        step_index=7,
        previous_instruction="Dựng mặt phẳng trung trực (α) của cạnh AB",
        edited_instruction="Dựng mặt phẳng (P) đi qua O và vuông góc với AB.",
        target_ids=["mp_tt_AB"],
        absorbed_ids=["M_AB"],
        prior_step_ids=["A", "B", "C", "D", "S", "O", "M"],
    )
    assert res["status"] == "committed"
    assert res["mode"] == "PARTIAL_TOPOLOGICAL_REBUILD"
    truc = _find_obj(res["scene3d"], "truc_day")
    assert "(P)" in (truc.get("label") or "")
    assert "(P)" in (truc.get("display_label") or "")
    assert "(α)" not in (truc.get("label") or "")
    ev_truc = next(
        ev for ev in res["scene3d"]["events"]
        if ev.get("object") == "truc_day" and ev.get("action") == "CREATE"
    )
    assert "(P)" in (ev_truc.get("learner_text") or "")
    assert "(α)" not in (ev_truc.get("learner_text") or "")




def test_live_circumsphere_sample_step_edit_roles_valid_change_and_rejected_edit_keep_state():
    """The sample learners actually see (axis Δ, one mediator plane (α) of SA) — not the frozen three-plane copy.

    Student → 403. A teacher's valid edit really changes the scene (mediator plane of SB instead of SA: (α) moves, the
    centre I = Δ ∩ (α) stays the exact circumcentre). A wrong edit is refused and the committed scene is kept."""
    ensure_step_edit_tables()
    item = next(i for i in adv_samples.build_all_advanced_samples() if i["id"] == "chop-mat-cau-ngoai-tiep")
    base = copy.deepcopy(item["envelope"]["scene3d"])
    client = TestClient(app)
    sid = f"live-circum-{uuid.uuid4().hex[:10]}"
    to_sb = "Xác định trung điểm N của SB, dựng mặt phẳng (α) đi qua N và vuông góc với SB."

    def edit(role: str, edited: str, scene: dict):
        return client.post("/api/simulation/steps/edit", headers=step_editor_auth_headers(role=role, tag=f"live-{role}"), json={
            "session_id": sid, "problem_key": "chop-mat-cau-ngoai-tiep", "step_id": "mp_tt_SA", "step_index": 8,
            "previous_instruction": "Dựng mặt phẳng trung trực (α) của cạnh SA", "edited_instruction": edited,
            "target_ids": ["mp_tt_SA"], "absorbed_ids": ["M"], "scene3d": scene,
        })

    assert edit("student", to_sb, base).status_code == 403

    ok = edit("teacher", to_sb, base)
    assert ok.status_code == 200, ok.text
    body = ok.json()
    assert body["status"] == "committed" and body["llm_calls"] == 0
    new_scene = body["scene3d"]
    old_alpha, new_alpha = _find_obj(base, "mp_tt_SA"), _find_obj(new_scene, "mp_tt_SA")
    assert new_alpha is not None and new_alpha.get("normal") != old_alpha.get("normal")  # not a NO_OP
    centre = _find_obj(new_scene, "I")
    assert _exact_xyz_equal(centre["xyz"], ["2", "2", "2"])
    assert sorted(centre["depends"]) == ["mp_tt_SA", "truc"]

    bad = edit("teacher", "Dựng mặt phẳng (α) đi qua Q và vuông góc với SA.", new_scene)
    assert bad.status_code == 422
    bad_body = bad.json()
    assert bad_body["status"] == "rolled_back" and bad_body["draft_preserved"] is True
    assert bad_body["preserved_scene_digest"] == body["after_scene_digest"]


# ── Marks carried through an edit ─────────────────────────────────────────────


def _false_marks(scene: dict) -> list[str]:
    """Every drawn tick or right-angle sign that the scene's own coordinates contradict (own arithmetic, no kernel)."""
    from fractions import Fraction

    def vec(raw):
        return [Fraction(str(x)) for x in raw]

    gram = [vec(row) for row in scene.get("chart_metric") or ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
    by_id = {o["id"]: o for o in scene["objects"]}
    at = {oid: vec(o["xyz"]) for oid, o in by_id.items() if o.get("type") == "point3"}
    first_step = {oid: st["step_index"] for st in reversed(scene["formation"]["steps"]) for oid in st.get("created_ids") or ()}

    def dot(u, v):
        return sum(u[i] * gram[i][j] * v[j] for i in range(3) for j in range(3))

    def minus(p, q):
        return [x - y for x, y in zip(p, q)]

    bad = []
    half_of: dict[int, list] = {}
    for mark in scene.get("equal_segment_marks") or ():
        mid, a, b = mark["midpoint_id"], mark["endpoint_a_id"], mark["endpoint_b_id"]
        half = minus(at[a], at[mid])
        if half_of.setdefault(mark["tick_count"], dot(half, half)) != dot(half, half):
            bad.append(f"ticks of {mid}: the same count as a different length")
        if [vec(mark["point_a"]), vec(mark["midpoint"]), vec(mark["point_b"])] != [at[a], at[mid], at[b]]:
            bad.append(f"ticks of {mid}: not where {a}{mid}{b} is")
        elif minus(at[a], at[mid]) != minus(at[mid], at[b]):
            bad.append(f"ticks of {mid}: {a}{mid} != {mid}{b}")
        if mark["step_index"] != first_step.get(mid, mark["step_index"]):
            bad.append(f"ticks of {mid}: step {mark['step_index']} but {mid} is drawn at {first_step[mid]}")
    for sq in scene.get("base_right_angles") or ():
        corner = [at[sq[k]] for k in ("vertex_id", "arm1_id", "arm2_id")]
        arms = [minus(p, corner[0]) for p in corner[1:]]
        if [vec(sq["at"]), vec(sq["u"]), vec(sq["v"])] != [corner[0], *arms] or dot(*arms) != 0:
            bad.append(f"square at {sq['vertex_id']}: not a right angle between {sq['arm1_id']} and {sq['arm2_id']}")
        if sq["step_index"] < max(first_step.get(sq[k], 0) for k in ("vertex_id", "arm1_id", "arm2_id")):
            bad.append(f"square at {sq['vertex_id']}: before its rays are drawn")
    signs = [(oid, w) for oid, obj in by_id.items() for w in (obj.get("perpendicular_witness"), (obj.get("annotation") or {}).get("witness")) if w]
    for oid, sign in signs:
        if by_id[oid]["type"] == "point3" and at[oid] != vec(sign["foot"]):
            bad.append(f"sign of {oid}: foot is not at {oid}")
        for part in (sign, sign.get("second")):
            if not part:
                continue
            foot, marker, on = vec(part["foot"]), part.get("marker"), by_id.get(part.get("on"))
            if marker and marker.get("u_to") and minus(at[marker["u_to"]], foot) != vec(marker["u"]):
                bad.append(f"sign of {oid}: arm does not reach {marker['u_to']}")
            if on is not None and on["type"] == "line3":
                (a, b, c), (x, y, z) = minus(foot, vec(on["point"])), vec(on["direction"])
                if (b * z - c * y, c * x - a * z, a * y - b * x) != (0, 0, 0):
                    bad.append(f"sign of {oid}: foot is not on {on['id']}")
            if part.get("foot_id") in at and at[part["foot_id"]] != foot:
                bad.append(f"sign of {oid}: foot is not at {part['foot_id']}")
            if marker and (dot(vec(marker["u"]), vec(marker["v"])) != 0 or not any(vec(marker["u"])) or not any(vec(marker["v"]))):
                bad.append(f"sign of {oid}: arms are not two perpendicular directions")
            if marker and part.get("from") in at and minus(at[part["from"]], foot) != vec(marker["v"]):
                bad.append(f"sign of {oid}: arm does not reach {part['from']}")
            if on is not None and on["type"] == "plane3":
                covector = vec(on["normal"])
                tangents = [marker["u"]] if marker else []
                offsets = [minus(foot, vec(on["point"])), *(vec(t) for t in [*tangents, *(part.get("plane_directions") or ())])]
                if any(sum(n * d for n, d in zip(covector, off)) != 0 for off in offsets):
                    bad.append(f"sign of {oid}: does not lie in {on['id']}")
    return bad


def _route_d_envelope(text: str, monkeypatch) -> dict:
    """What the live pipeline serves for `text`; Model 1 is not involved."""
    from app.ai import local_slm_extractor as LSE
    from app.ai.adaptive_input_router import route_text_input_local_slm

    monkeypatch.setattr(LSE, "run_local_slm_extraction", lambda *_a, **_k: pytest.fail("Model 1 must not be called"))
    out = route_text_input_local_slm(text, closure_mode=LSE.V9_CLOSURE_MODE, normalizer_version="v4", runtime=None, allow_download=False)
    return out.response["envelope"]


def _route_d_plans(text: str, monkeypatch) -> list[dict]:
    """Its scenes, one per construction plan."""
    envelope = _route_d_envelope(text, monkeypatch)
    return [p["scene3d"] for p in envelope.get("alternative_plans") or [envelope]]


def _edit(scene: dict, oid: str, text: str, absorbed: tuple[str, ...] = ()) -> dict:
    step = next(ev for ev in scene["events"] if ev.get("object") == oid or oid in (ev.get("objects") or ()))
    return execute_step_edit(scene3d=copy.deepcopy(scene), step_id=oid, step_index=step["step_index"],
                             previous_instruction=step.get("learner_text") or "", edited_instruction=text, target_ids=[oid],
                             absorbed_ids=list(absorbed))["scene3d"]


def _drawn_at(scene: dict) -> dict[str, int]:
    return {oid: st["step_index"] for st in reversed(scene["formation"]["steps"]) for oid in st["created_ids"]}


def _tick_ends(scene: dict, mid: str) -> list[set[str]]:
    return [{m["endpoint_a_id"], m["endpoint_b_id"]} for m in scene.get("equal_segment_marks") or () if m["midpoint_id"] == mid]


def test_equal_length_ticks_follow_a_moved_midpoint_and_leave_with_it(advanced_samples_by_id):
    """M goes from the midpoint of SA to that of AB: the ticks go with it. A point at one third has no equal halves."""
    section = advanced_samples_by_id["chop-thiet-dien-ba-diem"]["envelope"]["scene3d"]
    assert _tick_ends(section, "M") and _tick_ends(section, "M") != [{"A", "B"}] and not _false_marks(section)
    others = [m for m in section["equal_segment_marks"] if m["midpoint_id"] != "M"]

    moved = _edit(section, "M", "Lấy M là trung điểm của đoạn AB")
    assert _tick_ends(moved, "M") == [{"A", "B"}] and not _false_marks(moved)
    assert [_tick_ends(moved, m["midpoint_id"]) for m in others] == [_tick_ends(section, m["midpoint_id"]) for m in others]

    cone = advanced_samples_by_id["hinh-non-cat-song-song-day"]["envelope"]["scene3d"]
    assert _tick_ends(cone, "I")
    third = _edit(cone, "I", "Lấy I trên đoạn OS sao cho OI = 1/3 OS")
    assert _tick_ends(third, "I") == [] and not _false_marks(third)


def test_right_angle_signs_are_proved_again_after_an_edit(advanced_samples_by_id, monkeypatch):
    """A sign follows its foot while the relation still holds and goes when the edited plane is no longer at right angles."""
    sphere = advanced_samples_by_id["mat-cau-cat-mat-phang"]["envelope"]["scene3d"]
    assert not _false_marks(sphere)
    kept = _edit(sphere, "H", "Lấy H là trung điểm của đoạn MN")
    assert not _false_marks(kept)

    _, plan = _route_d_plans(
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, SA vuông góc với (ABCD) và SA = 6. Gọi (S) là mặt cầu "
        "ngoại tiếp hình chóp S.ABCD. Tính thể tích khối cầu (S).", monkeypatch)
    assert _find_obj(plan, "bis_S_A")["perpendicular_witness"]["from"] == "A" and not _false_marks(plan)
    for oid, text in (("M_S_A", "Lấy M là trung điểm của đoạn SB"),
                      ("bis_S_A", "Xác định trung điểm K của SB, dựng mặt phẳng (α) đi qua K và vuông góc với SB.")):
        after = _edit(plan, oid, text)
        assert not _false_marks(after), text
        assert _find_obj(after, "ax_circ")["perpendicular_witness"] == _find_obj(plan, "ax_circ")["perpendicular_witness"]


def test_what_a_teacher_adds_is_drawn_and_marked_like_the_rest_of_the_plan():
    """An edited step stays one step: it draws every segment, right-angle sign and tick that its sentences prove."""
    scene = served_plan_context(RIGHT_FOOT_PROBLEM).scene3d
    after = _edit(scene, "H_A", "Hạ AK vuông góc với BC tại K; hạ AH vuông góc với (SBC) tại H")
    height = next(o for o in after["objects"] if set(o.get("endpoint_ids") or ()) == {"A", "K"})
    step = _drawn_at(after)["H_A"]
    assert len(after["formation"]["steps"]) == len(scene["formation"]["steps"])
    assert {"K", height["id"]} <= set(after["formation"]["steps"][step]["created_ids"])
    sign = height["perpendicular_witness"]
    assert (sign["from"], sign["foot_id"], sign["status"], sign["min_step"]) == ("A", "K", "PROVEN", step)
    assert _find_obj(after, sign["on"])["type"] == "line3" and not _false_marks(after)

    halved = _edit(scene, "H_A", "Lấy K là trung điểm của BC; hạ AH vuông góc với (SBC) tại H")
    assert _tick_ends(halved, "K") == [{"B", "C"}] and not _false_marks(halved)

    sphere = served_plan_context(LIVE_PROBLEM, 1).scene3d
    more = _edit(sphere, "M_S_A", "Lấy K là trung điểm của BC; lấy M là trung điểm của đoạn SA")
    counts = {m["midpoint_id"]: m["tick_count"] for m in more["equal_segment_marks"]}
    assert counts == {"O_base": 1, "M_S_A": 2, "K": 3} and not _false_marks(more)  # AC, SA and BC have three lengths
    four = _edit(sphere, "M_S_A", "Lấy K là trung điểm của BC; lấy P là trung điểm của SB; lấy Q là trung điểm của SC; "
                                  "lấy M là trung điểm của đoạn SA")
    assert {"P", "Q"} <= {o["id"] for o in four["objects"]} and len(four["equal_segment_marks"]) == 3 and not _false_marks(four)


def test_a_right_angle_sign_kept_by_the_foot_itself_moves_with_it(monkeypatch):
    """H is the projection of M: its sign follows H to a new M, and goes when H is put somewhere that is not a projection."""
    scene = _route_d_envelope(
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, SA vuông góc với (ABCD) và SA = 6. Gọi M là trung điểm của "
        "SC, H là hình chiếu vuông góc của M lên (ABCD). Tính MH.", monkeypatch)["scene3d"]
    assert "foot_id" not in _find_obj(scene, "H")["perpendicular_witness"] and not _false_marks(scene)

    moved = _edit(scene, "M", "Lấy M trên đoạn CS sao cho CM = 1/3 CS")
    sign = _find_obj(moved, "H")["perpendicular_witness"]
    assert sign["foot"] == _find_obj(moved, "H")["xyz"] != _find_obj(scene, "H")["xyz"] and not _false_marks(moved)

    elsewhere = _edit(scene, "H", "Lấy H là trung điểm của đoạn CD")
    assert "perpendicular_witness" not in _find_obj(elsewhere, "H") and not _false_marks(elsewhere)


def test_the_square_of_an_asked_right_angle_follows_the_edit(monkeypatch):
    """AM ⊥ AD while M is on SB. The square moves with M along SB and goes when M is put on SC."""
    scene = _route_d_plans(
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, SA vuông góc với mặt phẳng đáy và SA = 6. "
        "Gọi M là trung điểm của SB. Tính góc giữa hai đường thẳng AM và BC.", monkeypatch)[0]

    def of_m(sc):
        return [sq for sq in sc["base_right_angles"] if "M" in (sq["arm1_id"], sq["arm2_id"])]
    assert len(of_m(scene)) == 1 and not _false_marks(scene)
    along = _edit(scene, "M", "Lấy M trên đoạn SB sao cho SM = 1/3 SB")
    assert len(of_m(along)) == 1 and of_m(along) != of_m(scene) and not _false_marks(along)
    off = _edit(scene, "M", "Lấy M là trung điểm của đoạn SC")
    assert of_m(off) == [] and not _false_marks(off)


def test_signs_of_measured_right_angles_follow_the_edit(advanced_samples_by_id):
    """The 90° shown for a measured angle is anchored at the crossing point, which the edit may move or remove."""
    sphere = advanced_samples_by_id["mat-cau-cat-mat-phang"]["envelope"]["scene3d"]
    assert _find_obj(sphere, "goc_IH_HM")["annotation"]["witness"]["foot"] == _find_obj(sphere, "H")["xyz"]
    after = _edit(sphere, "H", "Lấy H là trung điểm của đoạn MN")  # MN is a chord, so IH stays perpendicular to it
    assert _find_obj(after, "goc_IH_HM")["annotation"]["witness"]["foot"] == _find_obj(after, "H")["xyz"]
    assert not _false_marks(after)

    cone = advanced_samples_by_id["hinh-non-cat-song-song-day"]["envelope"]["scene3d"]
    third = _edit(cone, "I", "Lấy I trên đoạn OS sao cho OI = 1/3 OS")
    assert _find_obj(third, "goc_SO_IM")["annotation"]["witness"]["foot"] == _find_obj(third, "I")["xyz"] and not _false_marks(third)


def test_relation_of_a_measured_distance_follows_the_edit():
    """D is moved onto the new plane, so the distance is 0: the scene says so and no sign of length 0 is drawn."""
    scene = _earlier_sample("mp-vuong-goc-duong")
    assert _find_obj(scene, "kc")["measured_quantity"]["certified_relation"] is None
    after = _edit(scene, "mpb", "Xác định trung điểm K của BD, dựng mặt phẳng (α) đi qua K và vuông góc với BD.")
    assert _find_obj(after, "kc")["measured_quantity"]["certified_relation"] == "point_on_plane"
    assert "witness" not in _find_obj(after, "kc")["annotation"]


def _stale_facts(scene: dict) -> list[str]:
    """Where the names and numbers stated about a measured quantity differ from the quantity as it now is."""
    by_id, bad = {o["id"]: o for o in scene["objects"]}, []
    for obj in (o for o in scene["objects"] if o.get("measured_quantity")):
        facts, event = obj["measured_quantity"], next(e for e in scene["events"] if e.get("object") == obj["id"])
        subjects = [by_id[i] for i in facts["subject_ids"]]
        if facts["subject_labels"] != [o.get("reference") or o.get("label") for o in subjects]:
            bad.append(f"{obj['id']}: names {facts['subject_labels']}")
        if (facts["value"], facts["exact"]) != (obj["value"], obj["exact"]):
            bad.append(f"{obj['id']}: value {facts['value']}, not {obj['value']}")
        if event["measured_quantity"] != facts:
            bad.append(f"{obj['id']}: its step states other facts")
        raw = obj["exact"]["value"] if obj["exact"]["kind"] == "rational" else obj["exact"]
        if event["details"]["value"] != raw or not (obj["value"] in event["explanation"] or event["explanation"] == obj["label"]):
            bad.append(f"{obj['id']}: its step explains {event['explanation']}")
    return bad


@pytest.mark.parametrize(("sample", "oid", "edit", "quantity", "names", "value", "relation"), [
    ("mat-cau-cat-mat-phang", "IH", "Dựng đường thẳng NH", "goc_IH_HM", ["NH", "HM"], "0", "perpendicular_lines"),
    ("goc-nhi-dien-hai-mat-phang", "(ABC)", "Dựng mặt phẳng (ABS)", "cos_nhi_dien", ["(SBC)", "(ABS)"], "9/50", None),
    ("chop-thiet-dien-ba-diem", "M", "Lấy M là trung điểm của đoạn AB", "S_td", ["ABCD"], "16", None),
])
def test_what_is_stated_about_a_quantity_follows_the_edit(advanced_samples_by_id, sample, oid, edit, quantity, names, value, relation):
    """The caption certifies a relation between the subjects it names, so names, value and relation change together."""
    scene = advanced_samples_by_id[sample]["envelope"]["scene3d"]
    assert _stale_facts(scene) == []
    after = _edit(scene, next(o["id"] for o in scene["objects"] if oid in (o["id"], o.get("notation"))), edit)
    assert _stale_facts(after) == []
    facts = _find_obj(after, quantity)["measured_quantity"]
    assert (facts["subject_labels"], facts["value"], facts["certified_relation"]) == (names, value, relation)


def test_marks_keep_their_step_when_an_edit_adds_or_removes_steps(advanced_samples_by_id, monkeypatch):
    cone = advanced_samples_by_id["hinh-non-cat-song-song-day"]["envelope"]["scene3d"]
    helper = next(o["id"] for o in cone["objects"] if o["id"] in _find_obj(cone, "M")["depends"] and o["type"] == "line3")
    fewer = _edit(cone, "M", "Lấy M là trung điểm của đoạn SA", absorbed=(helper,))
    assert len(fewer["formation"]["steps"]) < len(cone["formation"]["steps"]) and _tick_ends(fewer, "I")
    assert not _false_marks(fewer)

    section = advanced_samples_by_id["chop-thiet-dien-ba-diem"]["envelope"]["scene3d"]
    longer = _edit(section, "O", "Lấy K là trung điểm của AB; lấy O là trung điểm của AC")
    assert len(longer["formation"]["steps"]) == len(section["formation"]["steps"]) + 1
    assert all(_tick_ends(longer, mid) for mid in "KMNP") and not _false_marks(longer)

    plan = _route_d_plans(
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, SA vuông góc với (ABCD) và SA = 6. Gọi (S) là mặt cầu "
        "ngoại tiếp hình chóp S.ABCD. Tính thể tích khối cầu (S).", monkeypatch)[1]
    more = _edit(plan, "bis_S_A", "Xác định trung điểm K của SB, dựng mặt phẳng (α) đi qua K và vuông góc với SB.")
    before, after = _drawn_at(plan), _drawn_at(more)
    for obj in more["objects"]:
        sign, old = obj.get("perpendicular_witness"), (_find_obj(plan, obj["id"]) or {}).get("perpendicular_witness")
        if sign and old:
            shown_with = [oid for oid, step in before.items() if step == old["min_step"] and oid in after]
            assert sign["min_step"] == max(after[oid] for oid in shown_with), obj["id"]
        if "first_valid_step_index" in (obj.get("point_provenance") or {}):
            assert obj["point_provenance"]["first_valid_step_index"] == after[obj["id"]], obj["id"]


def test_helpers_show_and_hide_with_the_same_steps_after_an_edit(monkeypatch):
    """A helper leaves the figure when the thing it was built for is there; the edit may move that to another step."""
    def windows(scene, oid):
        return _find_obj(scene, oid)["visibility_lifecycle"]["active_windows"]

    plan = _route_d_plans(
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, SA vuông góc với (ABCD) và SA = 6. Gọi (S) là mặt cầu "
        "ngoại tiếp hình chóp S.ABCD. Tính thể tích khối cầu (S).", monkeypatch)[1]
    more = _edit(plan, "bis_S_A", "Xác định trung điểm K của SB, dựng mặt phẳng (α) đi qua K và vuông góc với SB.")
    for scene in (plan, more):  # the bisecting plane is shown from its own step until the sphere is drawn
        at = _drawn_at(scene)
        assert windows(scene, "bis_S_A") == [[at["bis_S_A"], at["sph_out"] - 1]]
        assert windows(scene, "sph_out")[-1][1] == len(scene["formation"]["steps"]) - 1

    pyramid = _earlier_sample("thiet-dien-chop")
    fewer_edges = _edit(pyramid, "M", "Lấy M trên đoạn BS sao cho BM = 1/3 BS")
    assert len(fewer_edges["events"]) < len(pyramid["events"])
    for scene in (pyramid, fewer_edges):  # the cutting plane goes when the section is closed, which is the last step
        assert windows(scene, "mp")[-1][1] == len(scene["events"]) - 2


def test_refusals_are_worded_for_a_teacher(monkeypatch):
    """No operation name, object id or English kernel message reaches the person who edits the step."""
    section, distance = (_route_d_plans(text, monkeypatch)[0] for text in (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, SA vuông góc với (ABCD) và SA = 6. Gọi M, N, P lần lượt là "
        "trung điểm của SB, SC, CD. Dựng thiết diện của hình chóp cắt bởi mặt phẳng (MNP).",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 3, SA vuông góc với (ABCD) và SA = 4. Tính khoảng cách từ A "
        "đến mặt phẳng (SBC)."))
    for scene, oid, code in ((section, "M", "UNSUPPORTED_DOWNSTREAM_RECOMPUTE"), (distance, "H_A", "GEOMETRIC_STEP_CONTRADICTION")):
        name = _find_obj(scene, oid)["notation"]
        with pytest.raises(StepEditRefusal) as refused:
            _edit(scene, oid, f"Lấy {name} là trung điểm của đoạn AB")
        assert refused.value.error_code == code
        assert not re.search(r"[a-z]+[._][a-z]+|mismatch|_", refused.value.learner_error), refused.value.learner_error


def test_corners_of_a_cylinder_section_cannot_be_moved_off_it(monkeypatch):
    """The section of a round solid is not recomputed, so a step that would leave ABB'A' with a wrong corner is refused."""
    plan = _route_d_plans(
        "Cho hình trụ có hai đáy có tâm O và O', bán kính đáy bằng 5a và chiều cao bằng 8a. Mặt phẳng (P) song song với trục "
        "OO' và cách trục OO' một khoảng bằng 3a cắt hình trụ theo thiết diện. Tính diện tích thiết diện.", monkeypatch)[0]
    drawn = {o["notation"]: o["id"] for o in plan["objects"] if o["type"] == "point3" and o["origin"] == "derived"}
    assert set(drawn) == {"H", "A", "B", "A'", "B'"}
    for name, oid in drawn.items():
        with pytest.raises(StepEditRefusal):
            _edit(plan, oid, f"Lấy {name} là trung điểm của đoạn OO'")


def test_a_refusal_names_objects_as_the_figure_does():
    from app.simulation.step_edit_router import _name_objects

    scene = {"objects": [{"id": "foot_line_F", "notation": "F"}, {"id": "A"}]}
    assert _name_objects("Điểm 'foot_line_F' và 'A', ví dụ 'Lấy M'", scene) == "Điểm «F» và 'A', ví dụ 'Lấy M'"
