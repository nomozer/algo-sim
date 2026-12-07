# -*- coding: utf-8 -*-
"""Cycle 1 regression & isolation tests: provenance alignment, orthogonal projections, Prospective-75 closures & multi-goal coordination."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from app.ai.local_geometry_parser import LOCAL_PARSE_COMPLETE, parse_geometry_problem_locally
from app.ai.slm_verified_normalizer import normalize_for_slm_grounding
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input
from app.simulation.construction.integration import analyze_text_with_dynamic_construction
from app.simulation.construction.operators import GoalSpec
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget
from app.simulation.construction.policy import OPTIMIZED_S2_SEARCH_FLAGS
from app.simulation.construction.state import PendingConstruction, build_initial_frame
from app.simulation.construction.verifier import verify_full_proof_and_scene

REPO_ROOT = Path(__file__).resolve().parents[3]
PROSP75_PATH = REPO_ROOT / "docs/evaluation/geometry/runs/local-native-finalization-learned-policy-adoption/PROSPECTIVE_75_CONSTRUCTION_BENCHMARK.json"
D144_PATH = REPO_ROOT / "docs/evaluation/geometry/runs/local-native-default-adoption/LOCAL_UNDERSTANDING_ACCEPTANCE_MANIFEST.json"


def test_p75_three_cycle1_closures_verified_end_to_end() -> None:
    raw = json.loads(PROSP75_PATH.read_text(encoding="utf-8"))
    cases = {c["case_id"]: c for c in (raw.get("problems") or raw.get("cases") or raw)}
    pl = DynamicConstructionPlanner(mode="v2")
    budget = SearchBudget(max_plans=2, max_wall_clock_ms=1500.0, **OPTIMIZED_S2_SEARCH_FLAGS)
    for cid in ("P75_23_int_mid_sq", "P75_34_proj_cuboid_foot", "P75_47_mg_rtri"):
        c = cases[cid]
        pends = [
            PendingConstruction(p["req_id"], p["operator_id"], p["output_label"], dict(p["input_refs"]), dict(p.get("params") or {}))
            for p in (c.get("pending") or ())
        ]
        fr = build_initial_frame(
            case_id=c["case_id"],
            problem_text=c["problem_text"],
            solid_spec=c["solid_spec"],
            chart_premises=c["chart_premises"],
            pending_constructions=pends,
            length_unit=c.get("length_unit", "a"),
        )
        goals = tuple(GoalSpec(g["goal_kind"], dict(g["operands"]), g.get("length_unit", "a")) for g in c["goal_specs"])
        res = pl.plan(frame=fr, goal_specs=goals, budget=budget)
        assert res.status == "GOAL_VERIFIED", f"{cid}: {res.status} / {res.failure_code}"
        assert res.best_plan is not None
        rep = verify_full_proof_and_scene(res.best_plan.proof_graph, fr.chart_metric, strict_node_replay=True)
        assert rep.passed, f"{cid}: {rep.failure_detail}"


def test_orthogonal_projections_ln057_to_ln064_dynamic_reuse() -> None:
    d144 = json.loads(D144_PATH.read_text(encoding="utf-8"))
    by_id = {(c.get("case_id") or c.get("id")): c for c in d144.get("cases", [])}
    pl = DynamicConstructionPlanner(mode="v2")
    budget = SearchBudget(max_plans=2, max_wall_clock_ms=1500.0, **OPTIMIZED_S2_SEARCH_FLAGS)

    expected = {
        "ln_057": "8a³√3",
        "ln_058": "32a³√3/3",
        "ln_059": "6a³√3",
        "ln_060": "8a³",
        "ln_061": "64a³",
        "ln_062": "60°",
        "ln_063": "9a³√3/4",
        "ln_064": "144a³",
    }
    for cid, exp_ans in expected.items():
        c = by_id[cid]
        raw_text = c.get("problem_text") or c.get("text")
        norm = normalize_for_slm_grounding(raw_text, normalizer_version="v4")
        pt = norm.canonical_text if norm.changed and not norm.typo_detected else raw_text
        pr = parse_geometry_problem_locally(pt)
        assert pr.status == LOCAL_PARSE_COMPLETE and pr.payload is not None
        br = bridge_verified_facts_to_construction_input(
            case_id=cid,
            problem_text=raw_text,
            raw_facts_payload=pr.payload,
            verified_canonical_source=pt if pt != raw_text else None,
            provenance_meta={"safety_verified": True, "normalizer_version": "v4"},
        )
        assert br.accepted and br.frame is not None
        # Pending derived point must be dynamically constructed (not pre-injected as GIVEN point)
        pend_labels = {p.output_label for p in br.frame.pending_constructions}
        assert len(br.frame.pending_constructions) == len({(p.operator_id, p.output_label) for p in br.frame.pending_constructions})
        assert not (pend_labels & set(br.frame.points.keys()))
        res = pl.plan(frame=br.frame, goal_specs=br.goal_specs, budget=budget)
        assert res.status == "GOAL_VERIFIED" and res.best_plan is not None, f"{cid}: {res.failure_code}"
        assert res.best_plan.answer == exp_ans


def test_bridge_provenance_fail_closed_and_integration_provenance() -> None:
    raw = (
        "Cho hình chóp M.PQRS có đáy PQRS là hình chữ nhật với PQ = 6a, PS = 8a. "
        "Hình chiếu vuông góc của M lên (PQRS) trùng với giao điểm O của hai đường chéo PR và QS và MO = 9a. "
        "Tính thể tích khối chóp M.PQRS."
    )
    norm = normalize_for_slm_grounding(raw, normalizer_version="v4")
    pr = parse_geometry_problem_locally(norm.canonical_text)
    assert pr.status == LOCAL_PARSE_COMPLETE and pr.payload is not None

    # Unsafe provenance must fall back to raw source and fail Source Gate fail-closed
    br_bad = bridge_verified_facts_to_construction_input(
        case_id="prov_bad",
        problem_text=raw,
        raw_facts_payload=pr.payload,
        verified_canonical_source=norm.canonical_text,
        provenance_meta={"safety_verified": False},
    )
    assert not br_bad.accepted
    assert br_bad.source_gate_code == "QUOTE_NOT_IN_SOURCE"

    out = analyze_text_with_dynamic_construction(problem_text=raw, case_id="prov_int", allow_model1_fallback=False)
    assert out["status"] == "SERVED"
    assert out["answer"] == "144a³"
    assert out["normalizer_provenance"]["safety_verified"] is True


def test_construction_core_imports_zero_app_ai() -> None:
    forbidden = ("app.ai.", "app.main")
    core_dir = REPO_ROOT / "backend/app/simulation/construction"
    for fname in ("bridge.py", "state.py", "planner.py", "operators.py", "policy.py", "objects.py", "verifier.py"):
        src = (core_dir / fname).read_text(encoding="utf-8")
        for pat in forbidden:
            assert pat not in src, f"Forbidden import {pat!r} found in {fname}"
