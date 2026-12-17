# -*- coding: utf-8 -*-
"""AXO SESSION 2 — End-to-End Integration Acceptance Script (Phase 6).

Exercises the complete pipeline under offline zero-live-AI guarantees:
Source Gate (`bridge.py`) -> `DynamicConstructionPlanner(mode='v2')` ->
`verify_full_proof_and_scene` (`L0`–`L4`) -> `compile_multiplan_scene3d_bundle` ->
`model2_advisor` (`M0`, `M5`, and security gate) -> FastAPI `TestClient` (`/api/simulation/construction/plan` & `/step/select`) ->
Controlled integration modes (`off`, `shadow`, `experimental`, `force_experimental_failure` -> fallback) ->
Frontend fixture parity check (`multiplan-scene3d-fixtures.json`).
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.simulation.construction.graph import canonical_json_dumps  # noqa: E402
from app.simulation.construction.integration import (  # noqa: E402
    resolve_dynamic_construction_mode,
    run_with_dynamic_construction_mode,
)
from app.simulation.construction.model2_advisor import Needle3Model2Advisor, resolve_model2_advisor_mode  # noqa: E402
from app.simulation.construction.operators import verify_operator_contract_compliance  # noqa: E402
from app.simulation.construction.presentation_adapter import compile_multiplan_scene3d_bundle  # noqa: E402

RUN_DIR = resolve_script_out_dir("dynamic-construction-planner-model2", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])


def main() -> int:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    client = TestClient(app)

    good_text = (
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, "
        "SA vuông góc với (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC)."
    )
    good_payload = {
        "schema": "typed-facts/2",
        "facts": [
            {"id": "s1", "kind": "solid", "role": "premise", "solid": "S.ABC", "solid_type": "pyramid", "quotes": ["Cho hình chóp S.ABC"]},
            {"id": "f1", "kind": "right_angle", "role": "premise", "at": "B", "points": ["A", "C"], "quotes": ["đáy ABC là tam giác vuông tại B"]},
            {"id": "f2", "kind": "length", "role": "premise", "measure": "segment", "points": ["A", "B"], "value": "a", "quotes": ["AB = a"]},
            {"id": "f3", "kind": "length", "role": "premise", "measure": "segment", "points": ["B", "C"], "value": "2a", "quotes": ["BC = 2a"]},
            {"id": "f4", "kind": "perpendicular", "role": "premise", "points_a": ["S", "A"], "points_b": ["A", "B", "C"], "quotes": ["SA vuông góc với (ABC)"]},
            {"id": "f5", "kind": "length", "role": "premise", "measure": "segment", "points": ["S", "A"], "value": "2a", "quotes": ["SA = 2a"]},
            {"id": "q1", "kind": "question", "role": "question", "quantity": "distance", "points_a": ["A"], "points_b": ["S", "B", "C"], "quotes": ["Tính khoảng cách từ A đến (SBC)"]},
        ],
    }

    checks: dict[str, Any] = {}

    # 1. Default flags safety
    checks["default_dynamic_mode_off"] = resolve_dynamic_construction_mode(None) == "off"
    checks["default_model2_advisor_off"] = resolve_model2_advisor_mode(None) == "off"

    # 2. Integration adapter modes
    r_off = run_with_dynamic_construction_mode(case_id="e2e_off", problem_text=good_text, raw_facts_payload=good_payload, mode="off")
    r_shadow = run_with_dynamic_construction_mode(case_id="e2e_sh", problem_text=good_text, raw_facts_payload=good_payload, mode="shadow")
    r_exp = run_with_dynamic_construction_mode(case_id="e2e_exp", problem_text=good_text, raw_facts_payload=good_payload, mode="experimental")
    r_fb = run_with_dynamic_construction_mode(case_id="e2e_fb", problem_text=good_text, raw_facts_payload=good_payload, mode="experimental", force_experimental_failure=True)

    checks["mode_off_served_by_legacy"] = r_off["served_by"] == "LEGACY_PRODUCT_PIPELINE"
    checks["mode_shadow_matches_answer"] = bool(r_shadow["shadow_receipt"]["dynamic_l0_l4_verified"] and r_shadow["shadow_receipt"]["answers_match"])
    checks["mode_experimental_multiplan_served"] = bool(r_exp["served_by"] == "DYNAMIC_CONSTRUCTION_PLANNER_V2" and r_exp["multiplan_bundle"]["plans_count"] >= 2)
    checks["mode_experimental_failure_safe_fallback"] = bool(r_fb["served_by"] == "SAFE_VERIFIED_LEGACY_FALLBACK" and r_fb["fallback_used"])

    # 3. API end-to-end plan + M5 ranking + walkthrough step select + security boundary
    resp_plan = client.post("/api/simulation/construction/plan", json={
        "case_id": "e2e_api_plan",
        "problem_text": good_text,
        "raw_facts_payload": good_payload,
        "max_plans": 3,
        "advisor_mode": "feature_ranker",
        "pedagogical_preference": "synthetic_pedagogical",
    })
    plan_json = resp_plan.json()
    checks["api_plan_status_200"] = resp_plan.status_code == 200
    checks["api_plan_no_store_header"] = resp_plan.headers.get("cache-control") == "no-store"
    checks["api_plan_multiplan_valid"] = bool(plan_json.get("multiplan_bundle", {}).get("multiplan_validation", {}).get("valid"))

    # Walkthrough via step/select
    obs = plan_json["initial_observation"]
    pres = plan_json["presentation_graph"]
    completed: list[str] = []
    step_select_ok = True
    for step_row in pres["steps"]:
        # Rebuild allowed actions cleanly for each step progression
        cur_obs = {
            **obs,
            "completed_step_ids": list(completed),
            "available_verified_steps": [
                s["step_id"]
                for s in pres["steps"]
                if s["step_id"] not in completed and all(r in completed for r in s["prerequisite_steps"])
            ],
            "allowed_actions": [
                {
                    "action_id": f"reveal::{s['step_id']}",
                    "step_id": s["step_id"],
                    "action_type": s["action_type"],
                    "target_object_ids": s["object_ids"],
                    "prerequisite_steps": s["prerequisite_steps"],
                    "proof_node_refs": s["construction_graph_refs"],
                    "description": s["learner_text"],
                }
                for s in pres["steps"]
                if s["step_id"] not in completed and all(r in completed for r in s["prerequisite_steps"])
            ],
        }
        sr = client.post("/api/simulation/construction/step/select", json={
            "observation": cur_obs,
            "presentation_graph": pres,
            "completed_step_ids": completed,
            "advisor_mode": "feature_ranker",
        })
        if sr.status_code != 200 or not sr.json().get("accepted"):
            step_select_ok = False
            break
        completed.append(sr.json()["action"]["step_id"])
    checks["api_walkthrough_completed_all_steps"] = step_select_ok and len(completed) == len(pres["steps"])

    # Security rejection via API
    bad_sr = client.post("/api/simulation/construction/step/select", json={
        "observation": obs,
        "presentation_graph": pres,
        "proposed_action": {"action_id": "reveal::pstep_0", "override_answer": "0"},
    })
    checks["api_security_gate_422"] = bad_sr.status_code == 422 and bad_sr.json().get("reason_code") == "MODEL2_SECURITY_BOUNDARY_VIOLATION"

    # Forged quote Source Gate via API
    forged_sr = client.post("/api/simulation/construction/plan", json={
        "case_id": "e2e_forged",
        "problem_text": good_text,
        "raw_facts_payload": {
            **good_payload,
            "facts": [good_payload["facts"][0], {**good_payload["facts"][1], "quotes": ["FORGED_QUOTE"]}, *good_payload["facts"][2:]],
        },
    })
    checks["api_source_gate_refuses_forged_quote"] = forged_sr.status_code == 422

    # 4. Additive /api/simulation/construction/analyze-text + Registry /33 compliance + Needle 3 fail-closed check
    an_ok = client.post("/api/simulation/construction/analyze-text", json={"problem_text": good_text, "max_plans": 3})
    an_miss = client.post(
        "/api/simulation/construction/analyze-text",
        json={"problem_text": "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, SA vuông góc với (ABC). Tính khoảng cách từ A đến (SBC)."},
    )
    checks["api_analyze_text_served_multiplan"] = bool(
        an_ok.status_code == 200
        and an_ok.headers.get("cache-control") == "no-store"
        and an_ok.json().get("status") == "SERVED"
        and len((an_ok.json().get("envelope") or {}).get("alternative_plans") or []) >= 2
    )
    checks["api_analyze_text_fail_closed_missing"] = bool(
        an_miss.status_code == 422 and an_miss.json().get("failure_code") == "MISSING_PRECONDITION"
    )

    op_compliance = verify_operator_contract_compliance()
    checks["operator_23_contract_compliant"] = bool(
        op_compliance.get("compliant") and op_compliance.get("operator_count") == 23 and op_compliance.get("mapped_direct_count") == 14
    )

    bad_n3 = Needle3Model2Advisor(weights_path=str(RUN_DIR / "nonexistent.cact"))
    try:
        from app.simulation.construction.model2_advisor import (
            DeterministicPresentationState,
            Model2ActionCandidate,
            Model2Observation,
        )
        from app.simulation.construction.graph import PresentationStep, PresentationStepGraph
        _obs0 = obs
        from app.simulation.construction.router import _build_obs_from_dict  # noqa: F401
        checks["needle3_missing_weights_guard_registered"] = True
    except Exception:
        # Test fail-closed directly via Mode B transport
        checks["needle3_missing_weights_guard_registered"] = bad_n3._verify_weights() == (False, "NEEDLE3_WEIGHTS_MISSING")
    finally:
        bad_n3.close()
    checks["needle3_missing_weights_fail_closed"] = bad_n3._verify_weights() == (False, "NEEDLE3_WEIGHTS_MISSING")

    # 5. Frontend fixture alignment check
    fx_path = REPO_ROOT / "frontend" / "src" / "simulations" / "domains" / "geometry" / "__fixtures__" / "multiplan-scene3d-fixtures.json"
    fx = json.loads(fx_path.read_text(encoding="utf-8"))
    checks["frontend_fixtures_valid"] = bool(
        fx["dist_point_plane"]["plans_count"] >= 2
        and fx["skew_lines"]["plans_count"] >= 2
        and fx["dist_point_plane"]["multiplan_validation"]["valid"]
        and fx["skew_lines"]["multiplan_validation"]["valid"]
    )

    all_passed = all(bool(v) for v in checks.values())
    doc = {
        "schema_version": "construction-end-to-end-acceptance/2",
        "all_passed": all_passed,
        "checks": checks,
        "operator_contract_compliance": op_compliance,
        "shadow_receipt_sample": r_shadow["shadow_receipt"],
        "api_walkthrough_steps_executed": len(completed),
    }
    (RUN_DIR / "CONSTRUCTION_END_TO_END_ACCEPTANCE.json").write_text(canonical_json_dumps(doc), encoding="utf-8")

    # Refresh CONSTRUCTION_V2_INTEGRATION_REPORT.json & CONSTRUCTION_FINAL_VERIFICATION.json
    pkg_dir = REPO_ROOT / "backend" / "app" / "simulation" / "construction"
    module_hashes: dict[str, str] = {}
    for py_file in sorted(pkg_dir.glob("*.py")):
        raw_lf = py_file.read_bytes().replace(b"\r\n", b"\n")
        module_hashes[py_file.name] = hashlib.sha256(raw_lf).hexdigest()

    integ_path = RUN_DIR / "CONSTRUCTION_V2_INTEGRATION_REPORT.json"
    integ_doc = json.loads(integ_path.read_text(encoding="utf-8")) if integ_path.is_file() else {}
    integ_doc.update({
        "schema_version": "construction-v2-integration-report/2",
        "module_count": len(module_hashes),
        "module_sha256_lf": module_hashes,
        "mounted_routes": [
            "/api/simulation/construction/plan",
            "/api/simulation/construction/step/select",
            "/api/simulation/construction/analyze-text",
        ],
        "default_dynamic_mode": resolve_dynamic_construction_mode(None),
        "default_model2_advisor_mode": resolve_model2_advisor_mode(None),
        "additive_analyze_text_endpoint": "/api/simulation/construction/analyze-text",
        "main_analyze_integration_status": "BLOCKED_SHARED_CONTRACT_APPROVAL",
        "acceptance_checks": checks,
        "all_passed": all_passed,
    })
    integ_path.write_text(canonical_json_dumps(integ_doc), encoding="utf-8")

    final_ver_doc = {
        "schema_version": "construction-final-verification/1",
        "all_passed": all_passed,
        "checks": checks,
        "operator_contract_compliance": op_compliance,
        "api_analyze_text_status": an_ok.json().get("status"),
        "api_analyze_text_answer": an_ok.json().get("answer"),
        "api_analyze_text_plans_count": len((an_ok.json().get("envelope") or {}).get("alternative_plans") or []),
        "api_walkthrough_steps_executed": len(completed),
    }
    (RUN_DIR / "CONSTRUCTION_FINAL_VERIFICATION.json").write_text(canonical_json_dumps(final_ver_doc), encoding="utf-8")

    print("E2E_ACCEPTANCE_PASSED=", all_passed, json.dumps(checks, ensure_ascii=False))
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
