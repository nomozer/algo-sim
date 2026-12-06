# -*- coding: utf-8 -*-
"""SRFRA Cycle 1 (Phase B2): Executable Effective-Configuration Receipt & Negative Config-Drift Tests."""
from __future__ import annotations

from dataclasses import replace
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import subprocess

import pytest

from app.simulation.construction import operators as OP, planner as PL, policy as P, state as ST
from app.simulation.geometry import exact as E, metric as M, section as SEC

FROZEN_REL98_SHA256 = "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580"
CPSEQ_EVAL_COMMIT = "28b0d933a92c3d0a899826cdff7d6ab0ae5faf54"
CPSEQ_ENGINE = "optimized-s2-cpseq-stage-b-progress"


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _make_multigoal_pyramid_frame() -> tuple[ST.InitialGeometryFrame, tuple[OP.GoalSpec, ...]]:
    m = M.Metric(
        g=(
            (Fraction(1), Fraction(0), Fraction(0)),
            (Fraction(0), Fraction(1), Fraction(0)),
            (Fraction(0), Fraction(0), Fraction(1)),
        )
    )
    pts = {
        "S": E.Vec3(Fraction(0), Fraction(0), Fraction(12)),
        "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)),
        "B": E.Vec3(Fraction(5), Fraction(0), Fraction(0)),
        "C": E.Vec3(Fraction(5), Fraction(7), Fraction(0)),
        "D": E.Vec3(Fraction(0), Fraction(7), Fraction(0)),
    }
    poly = SEC.Polyhedron(
        vertices=(pts["S"], pts["A"], pts["B"], pts["C"], pts["D"]),
        faces=((1, 2, 3, 4), (0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1)),
    )
    fr = ST.InitialGeometryFrame(
        case_id="SRFRA_CONFIG_PROBE",
        problem_text="Chóp S.ABCD đáy chữ nhật AB=5a, BC=7a, SA=12a vuông đáy; tính d(A,(SBC)) và góc ((SBC),(ABC)).",
        length_unit="a",
        chart_metric=m,
        chart_metric_strs=(("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1")),
        points=pts,
        lines={},
        segments={},
        planes={},
        polyhedron=poly,
        given_relations=(),
        source_fact_refs={},
        pending_constructions=(),
    )
    gs = (
        OP.GoalSpec("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, "a"),
        OP.GoalSpec("angle_plane_plane", {"plane1": ["S", "B", "C"], "plane2": ["A", "B", "C"]}, "a"),
    )
    return fr, gs


def test_b2_baseline_tree_and_frozen_invariants() -> None:
    root = _repo_root()
    assert P.DEFAULT_SEARCH_ENGINE == "optimized"
    assert P.DEFAULT_MODEL2_POLICY_PROFILE == "v5_shipped"
    assert P.operator_contract_hash_v2() == "be5d09cbf387319c"
    lock = json.loads((root / "backend/cache_identity.lock.json").read_text(encoding="utf-8"))
    assert str(lock["cache_version"]) == "166"

    rel98_p = root / "backend" / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    assert hashlib.sha256(rel98_p.read_bytes()).hexdigest() == FROZEN_REL98_SHA256

    t_eval = subprocess.run(["git", "-C", str(root), "rev-parse", f"{CPSEQ_EVAL_COMMIT}:backend/app"], capture_output=True, text=True, check=True).stdout.strip()
    t_head = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD:backend/app"], capture_output=True, text=True, check=True).stdout.strip()
    assert t_eval == t_head, f"backend/app diverged from exact CPSEQ evaluated subject {CPSEQ_EVAL_COMMIT}"


def test_b2_live_effective_configuration_verification(monkeypatch: pytest.MonkeyPatch) -> None:
    fr, gs = _make_multigoal_pyramid_frame()
    monkeypatch.setenv("AXO_CONSTRUCTION_SEARCH_ENGINE", CPSEQ_ENGINE)
    monkeypatch.setenv("AXO_MODEL2_POLICY_PROFILE", "unified_rel98_consolidated")

    guide, reason = P.policy_guide_from_env()
    assert guide is not None and reason is None
    guide.timeout_mode = "work_units"
    guide.max_call_work_units = 4096

    bd = PL.SearchBudget(
        max_plans=3,
        max_depth=8,
        max_expanded_states=250,
        max_candidate_operators=600,
        max_wall_clock_ms=2500.0,
        **P.SEARCH_ENGINES[CPSEQ_ENGINE],
    )
    assert bd.enable_strategy_aware_prereq_heuristic is True
    assert bd.enable_fast_target_resolution is True
    assert bd.enable_fast_strategy_heuristic is True
    assert bd.stage_b_progress_window == 128
    assert bd.enable_partial_order_reduction is False
    assert bd.reuse_verified_proof_fragments is False

    pl = PL.DynamicConstructionPlanner(mode="v2")
    res = pl.plan(frame=fr, goal_specs=gs, budget=bd, policy_guide=guide)
    assert res.status == "GOAL_VERIFIED"
    tel = guide.telemetry()
    assert tel["model_id"].startswith("axo-amocl-unified_v5_rel98_linear")
    assert tel["beta"] == 0.75
    assert tel["local_offset_only"] is True
    assert tel["calibrated_adaptive_gate"] is True
    assert tel["m0_ambiguity_margin"] == 1.5
    assert tel["timeout_mode"] == "work_units"
    assert tel["max_call_work_units"] == 4096
    assert tel["calls"] >= 1
    assert tel["fallback_reason"] is None


def test_b2_negative_wrong_engine_and_silent_v5_fallback_detected(monkeypatch: pytest.MonkeyPatch) -> None:
    fr, gs = _make_multigoal_pyramid_frame()
    pl = PL.DynamicConstructionPlanner(mode="v2")

    # 1. Unknown search engine silently falls back to DEFAULT_SEARCH_ENGINE="optimized" in _apply_search_engine_env
    monkeypatch.setenv("AXO_CONSTRUCTION_SEARCH_ENGINE", "nonexistent-cpseq-profile")
    res = P.plan_for_advisor_mode(pl, "m0", frame=fr, goal_specs=gs, budget=PL.SearchBudget(max_plans=1))
    assert res.telemetry["search_engine"] == "optimized"
    assert res.telemetry["search_engine"] != CPSEQ_ENGINE

    # 2. Missing W128 engine profile explicitly detectable
    no_w128 = P.SEARCH_ENGINES["optimized-s2-cpseq"]
    assert no_w128.get("stage_b_progress_window") is None

    # 3. Unset Model 2 profile silently selects v5_shipped (NOT Rel98) -> caught by model_id & flags
    monkeypatch.delenv("AXO_MODEL2_POLICY_PROFILE", raising=False)
    monkeypatch.delenv("AXO_MODEL2_POLICY_PATH", raising=False)
    monkeypatch.delenv("AXO_MODEL2_POLICY_SHA256", raising=False)
    v5_guide, _ = P.policy_guide_from_env()
    assert v5_guide is not None
    assert v5_guide.telemetry()["model_id"] != "axo-amocl-unified_v5_rel98_linear@c2"
    assert v5_guide.calibrated_adaptive_gate is False
    assert v5_guide.local_offset_only is False


def test_b2_negative_tampered_artifact_timeout_and_schema_mismatch(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # 1. Wrong checksum fails closed
    art_p = _repo_root() / "backend" / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    monkeypatch.setenv("AXO_MODEL2_POLICY_PROFILE", "unified_rel98_consolidated")
    monkeypatch.setenv("AXO_MODEL2_POLICY_PATH", str(art_p))
    monkeypatch.setenv("AXO_MODEL2_POLICY_SHA256", "f" * 64)
    g_bad_sha, r_sha = P.policy_guide_from_env()
    assert g_bad_sha is None and r_sha == "CHECKSUM_MISMATCH"

    # 2. Feature-schema / weights corruption fails closed
    raw = json.loads(art_p.read_text(encoding="utf-8"))
    raw["weights"] = {"w": [0.0] * 10, "b": 0.0}
    raw.pop("weights_sha256", None)
    corrupt_p = tmp_path / "corrupt_schema.json"
    corrupt_bytes = json.dumps(raw).encode("utf-8")
    corrupt_p.write_bytes(corrupt_bytes)
    monkeypatch.setenv("AXO_MODEL2_POLICY_PATH", str(corrupt_p))
    monkeypatch.setenv("AXO_MODEL2_POLICY_SHA256", hashlib.sha256(corrupt_bytes).hexdigest())
    g_corrupt, r_corrupt = P.policy_guide_from_env()
    assert g_corrupt is None and r_corrupt is not None

    # 3. Wrong / missing work_units timeout mode detected & invalid mode disables guidance safely
    monkeypatch.delenv("AXO_MODEL2_POLICY_PATH", raising=False)
    monkeypatch.delenv("AXO_MODEL2_POLICY_SHA256", raising=False)
    g_env, _ = P.policy_guide_from_env()
    assert g_env is not None
    assert g_env.timeout_mode == "wall_clock"  # important J2 finding: not automatically work_units via env alone
    g_env.timeout_mode = "invalid_timeout_mode"
    assert g_env._call_budget_exceeded(0.1, 10) is True
    assert g_env.timeout_basis == "INVALID_TIMEOUT_MODE"
