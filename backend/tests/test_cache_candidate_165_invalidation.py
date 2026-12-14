# -*- coding: utf-8 -*-
"""CACHE_VERSION 164 -> 165 (`local-native-finalization-learned-policy-adoption`, Candidate 165):
Verifies Step 21 Owner-approved Option 1 (`Arm_C_Runtime_Adaptive_V5`) selective default without manual env vars,
arbitrary-CWD shipped V5 path resolution + real `/api/analyze` scoring, M0/Arm B/Adaptive V5 cache isolation and stale
164 invalidation, actual `SWITCH_TO_M0_ON_STALL` execution + unchanged SearchBudget bounds, and deployment parity.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from fastapi.testclient import TestClient

from app import main as M
from app.ai.hybrid_offline import prepare_local_slm_v9_hybrid
from app.main import SUPPORTED_VERSIONS
from app.persistence.db import SessionLocal, SimulationCache, init_db
from app.simulation.construction.worker_pool import execution_mode
from app.simulation.construction.integration import (
    dynamic_cache_policy_suffix,
    resolve_dynamic_construction_mode,
)
from app.simulation.construction.model2_advisor import resolve_model2_advisor_mode
from app.simulation.construction.operators import GoalSpec
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget
from app.simulation.construction.policy import (
    DEFAULT_MODEL2_POLICY_PATH,
    DEFAULT_MODEL2_POLICY_SHA256,
    DEFAULT_SEARCH_ENGINE,
    effective_trained_policy_config,
    plan_for_advisor_mode,
    policy_guide_from_env,
    trained_policy_cache_identity,
)
from app.simulation.construction.router import routes_mode
from app.simulation.construction.state import PendingConstruction, build_initial_frame
from tests.cache_policy import assert_cache_policy_at_least
from tests.route_client import sign_in

REPO_ROOT = Path(__file__).resolve().parents[2]
TEXT = (
    "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 2a, BC = 3a, "
    "SA vuông góc với (ABC), SA = 4a. Tính thể tích khối chóp S.ABC."
)
MULTIPLAN_TEXT = (
    "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, "
    "SA vuông góc với (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC)."
)
P75_PATH = (
    REPO_ROOT
    / "docs"
    / "evaluation"
    / "geometry"
    / "runs"
    / "local-native-finalization-learned-policy-adoption"
    / "PROSPECTIVE_75_CONSTRUCTION_BENCHMARK.json"
)
UNSET_ENV_KEYS = (
    "HYBRID_ROUTE_MODE",
    "AXO_DYNAMIC_CONSTRUCTION_MODE",
    "AXO_CONSTRUCTION_SEARCH_ENGINE",
    "AXO_CONSTRUCTION_EXECUTION",
    "AXO_MODEL2_ADVISOR_MODE",
    "AXO_MODEL2_POLICY_PATH",
    "AXO_MODEL2_POLICY_SHA256",
    "AXO_MODEL2_POLICY_BETA",
    "AXO_MODEL2_POLICY_FIRST_PLAN_ONLY",
    "AXO_MODEL2_POLICY_STALL_EXPANSIONS",
    "AXO_MODEL2_POLICY_WARMUP_EXPANSIONS",
    "AXO_MODEL2_POLICY_RESTART",
    "AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS",
    "AXO_CONSTRUCTION_ROUTES",
    "GEMINI_API_KEY",
)


def _clear_config_env(monkeypatch) -> None:
    for k in UNSET_ENV_KEYS:
        monkeypatch.delenv(k, raising=False)


def test_step22_zero_manual_env_effective_configuration_and_cwd_resolution(monkeypatch, tmp_path):
    _clear_config_env(monkeypatch)
    monkeypatch.chdir(tmp_path)

    assert_cache_policy_at_least(165)
    assert M.hybrid_route_mode() == "local-only-scoped"
    assert resolve_dynamic_construction_mode() == "experimental"
    assert DEFAULT_SEARCH_ENGINE == "optimized"
    assert execution_mode() == "process"
    assert resolve_model2_advisor_mode() == "trained_policy"
    assert routes_mode() == "off"

    cfg = effective_trained_policy_config()
    assert cfg["configured"] is True
    assert cfg["raw_path"] == DEFAULT_MODEL2_POLICY_PATH
    assert cfg["sha256"] == DEFAULT_MODEL2_POLICY_SHA256 == "bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb"
    assert cfg["beta_str"] == "0.5"
    assert cfg["first_plan_only"] is True
    assert cfg["stall_expansions"] == 24
    assert cfg["share_operator_results"] is True
    assert cfg["restart_on_exhaustion"] is True

    guide, reason = policy_guide_from_env()
    assert reason is None and guide is not None
    assert guide.policy.file_sha256 == DEFAULT_MODEL2_POLICY_SHA256
    assert guide.beta == 0.5


def test_default_analyze_executes_v5_and_invalidates_164_cache(monkeypatch):
    init_db()
    _clear_config_env(monkeypatch)
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")

    scoped_key = prepare_local_slm_v9_hybrid(MULTIPLAN_TEXT, mode_tag="local-only-scoped").cache_key
    suffix_now = dynamic_cache_policy_suffix()
    stale_row_body = {"route_d": {"status": "SERVED", "answers": {"q1": "MARKER-164-STALE"}}, "envelope": {"status": "ok"}}
    with SessionLocal() as s:
        s.query(SimulationCache).filter_by(key=scoped_key).delete()
        s.add(
            SimulationCache(
                key=scoped_key,
                problem_text=MULTIPLAN_TEXT,
                simulation_id="generic.semantic_program",
                envelope_json=json.dumps(stale_row_body, ensure_ascii=False),
                dsl_version=next(iter(SUPPORTED_VERSIONS)),
                policy_version=f"164:route-d{suffix_now}",
            )
        )
        s.commit()

    try:
        from app.accounts.policy import Role
        with TestClient(M.app) as client:
            sign_in(client, role=Role.TEACHER)
            r = client.post("/api/analyze", json={"input": {"type": "text", "content": MULTIPLAN_TEXT}})
            assert r.status_code == 200
            body = r.json()
            assert body["route_d"]["status"] == "SERVED"
            assert body["route_d"]["answers"] == {"q1": "2a√5/5"}
            assert body["route_d"]["adaptive_telemetry"]["total_provider_calls"] == 0
            env = body["envelope"]
            dc = env["dynamic_construction"]
            assert dc["answer_agreement"] == "EQUIVALENT"
            assert dc["plans_count"] == 1 and len(env["alternative_plans"]) == 1
            assert dc.get("deduplicated_isomorphic_count", 0) >= 1 and dc.get("raw_plans_count", 0) >= 2
            m2 = dc["model2_policy"]
            assert m2["mode"] == "trained_policy"
            assert m2["loaded"] is True
            assert m2["load_failure"] is None
            assert m2["artifact_sha256"] == DEFAULT_MODEL2_POLICY_SHA256
            assert m2["policy_calls"] > 0
            assert m2["switch_or_fallback"] == "SWITCH_TO_M0_AFTER_FIRST_PLAN"
    finally:
        with SessionLocal() as s:
            s.query(SimulationCache).filter_by(key=scoped_key).delete()
            s.commit()


def test_cache_isolation_across_default_explicit_arm_c_m0_and_arm_b(monkeypatch):
    _clear_config_env(monkeypatch)
    s_default = dynamic_cache_policy_suffix()
    id_default = trained_policy_cache_identity()

    monkeypatch.setenv("AXO_MODEL2_ADVISOR_MODE", "trained_policy")
    monkeypatch.setenv("AXO_MODEL2_POLICY_PATH", DEFAULT_MODEL2_POLICY_PATH)
    monkeypatch.setenv("AXO_MODEL2_POLICY_SHA256", DEFAULT_MODEL2_POLICY_SHA256)
    monkeypatch.setenv("AXO_MODEL2_POLICY_FIRST_PLAN_ONLY", "1")
    monkeypatch.setenv("AXO_MODEL2_POLICY_STALL_EXPANSIONS", "24")
    monkeypatch.setenv("AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS", "1")
    s_explicit_arm_c = dynamic_cache_policy_suffix()
    id_explicit_arm_c = trained_policy_cache_identity()
    assert s_default == s_explicit_arm_c
    assert id_default == id_explicit_arm_c

    monkeypatch.setenv("AXO_MODEL2_ADVISOR_MODE", "off")
    s_m0 = dynamic_cache_policy_suffix()
    assert trained_policy_cache_identity() == ""

    monkeypatch.setenv("AXO_MODEL2_ADVISOR_MODE", "trained_policy")
    monkeypatch.setenv("AXO_MODEL2_POLICY_FIRST_PLAN_ONLY", "0")
    s_no_fp = dynamic_cache_policy_suffix()

    monkeypatch.setenv("AXO_MODEL2_POLICY_FIRST_PLAN_ONLY", "1")
    monkeypatch.setenv("AXO_MODEL2_POLICY_STALL_EXPANSIONS", "0")
    s_no_stall = dynamic_cache_policy_suffix()

    monkeypatch.setenv("AXO_MODEL2_POLICY_STALL_EXPANSIONS", "24")
    monkeypatch.setenv("AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS", "0")
    s_no_share = dynamic_cache_policy_suffix()

    monkeypatch.setenv("AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS", "1")
    monkeypatch.setenv("AXO_MODEL2_POLICY_SHA256", "a" * 64)
    s_other_pin = dynamic_cache_policy_suffix()

    assert len({s_default, s_m0, s_no_fp, s_no_stall, s_no_share, s_other_pin}) == 6


def test_actual_stall_fallback_execution_and_unchanged_search_budget(monkeypatch):
    _clear_config_env(monkeypatch)
    b = SearchBudget()
    assert (b.max_depth, b.max_expanded_states, b.max_plans, b.max_wall_clock_ms) == (8, 250, 3, 2000.0)

    cases = json.loads(P75_PATH.read_text(encoding="utf-8"))["cases"]
    stall_case = next(c for c in cases if c["case_id"] == "P75_47_mg_rtri")
    pend = [
        PendingConstruction(p["req_id"], p["operator_id"], p["output_label"], p["input_refs"], p.get("params") or {})
        for p in stall_case["pending"]
    ]
    fr = build_initial_frame(
        case_id=stall_case["case_id"],
        problem_text=stall_case["problem_text"],
        solid_spec=stall_case["solid_spec"],
        chart_premises=stall_case["chart_premises"],
        pending_constructions=pend,
        length_unit="a",
    )
    goals = tuple(GoalSpec(g["goal_kind"], dict(g["operands"]), g.get("length_unit", "a")) for g in stall_case["goal_specs"])
    res = plan_for_advisor_mode(
        DynamicConstructionPlanner(mode="v2"),
        resolve_model2_advisor_mode(),
        frame=fr,
        goal_specs=goals,
        budget=SearchBudget(max_plans=3),
    )
    m2 = res.telemetry["model2_policy"]
    assert m2["loaded"] is True
    assert m2["switch_or_fallback"] == "SWITCH_TO_M0_ON_STALL"
    assert m2["policy_calls"] == 24
    assert (
        m2["m0_restart"] is True
        or (m2["fallback_classification"] == "PER_STATE_M0_FALLBACK" and res.status == "GOAL_VERIFIED")
    )


def test_deployment_and_docker_config_parity():
    dockerfile = (REPO_ROOT / "backend" / "Dockerfile").read_text(encoding="utf-8")
    compose = (REPO_ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    env_ex = (REPO_ROOT / "backend" / ".env.example").read_text(encoding="utf-8")
    ops_doc = (REPO_ROOT / "docs" / "reference" / "configuration.md").read_text(encoding="utf-8")

    assert "libgomp1" in dockerfile
    assert "docker-compose.yml" in env_ex
    assert "docs/reference/configuration.md" in env_ex
    for needle in (
        "AXO_DYNAMIC_CONSTRUCTION_MODE",
        "AXO_CONSTRUCTION_SEARCH_ENGINE",
        "AXO_CONSTRUCTION_EXECUTION",
        "AXO_MODEL2_ADVISOR_MODE",
        "trained_policy",
        "axo-construction-policy-v5.json",
        DEFAULT_MODEL2_POLICY_SHA256,
        "AXO_MODEL2_POLICY_FIRST_PLAN_ONLY",
        "AXO_MODEL2_POLICY_STALL_EXPANSIONS",
        "AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS",
        "AXO_CONSTRUCTION_ROUTES",
    ):
        assert needle in compose, f"Missing {needle} in docker-compose.yml"
        assert needle in ops_doc, f"Missing {needle} in docs/reference/configuration.md"
