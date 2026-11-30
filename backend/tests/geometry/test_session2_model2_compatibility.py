# -*- coding: utf-8 -*-
"""Model 2 (`policy.py` & `axo-construction-policy-v3_s1.json`) compatibility & fail-closed verification."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("ALLOW_LIVE_AI", "0")

BACKEND_DIR = Path(__file__).resolve().parents[2]
REPO_WORKTREE = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai.local_geometry_parser import LOCAL_PARSE_COMPLETE, parse_geometry_problem_locally
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget
from app.simulation.construction.policy import (
    FEATURE_DIM,
    FEATURE_NAMES,
    POLICY_ARTIFACT_SCHEMA,
    POLICY_FEATURE_SCHEMA,
    WITNESS_RELATIONS,
    ExperienceLog,
    GOAL_KINDS,
    OP_CATEGORIES,
    OPERATOR_IDS,
    PolicyGuide,
    PolicyLoadError,
    load_policy_artifact,
    operator_contract_hash,
    plan_for_advisor_mode,
    weights_payload_sha256,
)
from app.simulation.construction.verifier import verify_full_proof_and_scene

V3_S1_PATH = BACKEND_DIR / "app" / "simulation" / "construction" / "policy_artifacts" / "axo-construction-policy-v3_s1.json"


def test_session2_v3_s1_artifact_untouched_and_fails_closed_safely(monkeypatch):
    assert V3_S1_PATH.is_file()
    current_bytes = V3_S1_PATH.read_bytes()
    current_sha = hashlib.sha256(current_bytes).hexdigest()

    baseline_raw = subprocess.check_output(
        ["git", "show", "492fb758ca2e041961bb477b2ca345353c657588:backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v3_s1.json"],
        cwd=str(REPO_WORKTREE),
    )
    assert current_sha == hashlib.sha256(baseline_raw).hexdigest(), "Session 1 v3_s1 artifact must remain byte-for-byte untouched"

    try:
        load_policy_artifact(V3_S1_PATH, expected_sha256=current_sha)
    except PolicyLoadError as exc:
        assert exc.code in ("INCOMPATIBLE_FEATURE_SCHEMA", "INCOMPATIBLE_OPERATOR_CONTRACT"), exc
    else:
        raise AssertionError("Old v3_s1 artifact should fail closed on expanded feature/operator contract")

    # Plan in `trained_policy` mode pointing at v3_s1 -> falls back cleanly to M0 and solves L0-L4
    monkeypatch.setenv("AXO_MODEL2_POLICY_PATH", str(V3_S1_PATH))
    monkeypatch.setenv("AXO_MODEL2_POLICY_SHA256", current_sha)
    prob = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."
    parsed = parse_geometry_problem_locally(prob)
    assert parsed.status == LOCAL_PARSE_COMPLETE and parsed.payload is not None
    br = bridge_verified_facts_to_construction_input(case_id="m2_fallback", problem_text=prob, raw_facts_payload=parsed.payload)
    assert br.accepted and br.frame and br.goal_specs
    res = plan_for_advisor_mode(
        DynamicConstructionPlanner(mode="v2"),
        "trained_policy",
        frame=br.frame,
        goal_specs=br.goal_specs,
        budget=SearchBudget(max_plans=2),
    )
    assert res.status == "GOAL_VERIFIED" and res.best_plan is not None
    assert res.best_plan.answer == "a√3"
    m2_tel = res.telemetry["model2_policy"]
    assert m2_tel["loaded"] is False
    assert m2_tel["load_failure"] in ("INCOMPATIBLE_FEATURE_SCHEMA", "INCOMPATIBLE_OPERATOR_CONTRACT")


def test_session2_synthetic_expanded_policy_and_experience_traces(tmp_path: Path):
    # Verify expanded schema integrity
    assert FEATURE_DIM == len(FEATURE_NAMES)
    assert len(OPERATOR_IDS) == 29
    assert len(GOAL_KINDS) == 20
    assert "sphere" in OP_CATEGORIES
    assert "circumscribed_sphere_witness" in WITNESS_RELATIONS
    assert "line_plane_projection_witness" in WITNESS_RELATIONS

    art = {
        "schema_version": POLICY_ARTIFACT_SCHEMA,
        "feature_schema": POLICY_FEATURE_SCHEMA,
        "feature_names": list(FEATURE_NAMES),
        "operator_contract": operator_contract_hash(),
        "model_id": "axo-construction-policy-session2-synthetic",
        "model_version": "s2-synth-1",
        "architecture": {"hidden": 0},
        "normalization": {"mean": [0.0] * FEATURE_DIM, "std": [1.0] * FEATURE_DIM},
        "weights": {"w": [0.01 * ((i % 5) - 2) for i in range(FEATURE_DIM)], "b": 0.0},
    }
    art["weights_sha256"] = weights_payload_sha256(art)
    art_path = tmp_path / "synth_policy.json"
    art_bytes = json.dumps(art).encode("utf-8")
    art_path.write_bytes(art_bytes)
    loaded = load_policy_artifact(art_path, expected_sha256=hashlib.sha256(art_bytes).hexdigest())
    guide = PolicyGuide(policy=loaded, beta=0.5)

    exp = ExperienceLog()
    problems = [
        ("Cho tứ diện vuông OABC có OA = a, OB = 2a, OC = 2a. Tính khoảng cách từ O đến mặt phẳng (ABC).", "a√6/3"),
        ("Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD.", "a√3"),
        ("Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với đáy và SA = a. Tính góc nhị diện [S, BC, A].", "45°"),
        ("Cho hình lập phương ABCD.A'B'C'D' cạnh a. Tính khoảng cách giữa hai mặt phẳng (BDA') và (B'D'C).", "a√3/3"),
    ]
    planner = DynamicConstructionPlanner(mode="v2")
    for idx, (text, want) in enumerate(problems):
        parsed = parse_geometry_problem_locally(text)
        assert parsed.status == LOCAL_PARSE_COMPLETE and parsed.payload is not None
        br = bridge_verified_facts_to_construction_input(case_id=f"m2_{idx}", problem_text=text, raw_facts_payload=parsed.payload)
        assert br.accepted and br.frame and br.goal_specs
        res = planner.plan(frame=br.frame, goal_specs=br.goal_specs, budget=SearchBudget(max_plans=2), policy_guide=guide if idx == 1 else None, experience=exp)
        assert res.status == "GOAL_VERIFIED" and res.best_plan is not None
        assert res.best_plan.answer == want
        rep = verify_full_proof_and_scene(res.best_plan.proof_graph, br.frame.chart_metric, strict_node_replay=True)
        assert rep.passed, rep.failure_detail

    assert guide.calls >= 1
    assert guide.failures == 0
    assert guide.disabled_reason is None
    assert len(exp.expansions) >= 4
    verified_sols = [s for s in exp.solutions if s["kernel_verified"]]
    assert len(verified_sols) >= 4
    assert all(len(c["features"]) == FEATURE_DIM for e in exp.expansions for c in e["candidates"])
