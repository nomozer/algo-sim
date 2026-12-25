# -*- coding: utf-8 -*-
"""Cycle 1 tests: Stage A->B switching, _state_h rekeying, ContinuationCheckpoint, mixed-domain fallback, deferred contradictions & objective-aware M0 selector."""
from __future__ import annotations

from dataclasses import replace
from fractions import Fraction
import json
import os
from pathlib import Path
import sys
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[3]
BACKEND = ROOT / "backend"
SCRIPTS = BACKEND / "scripts"
for p in (str(BACKEND), str(SCRIPTS)):
    if p not in sys.path:
        sys.path.insert(0, p)

import build_agci_benchmark_corpus as BG
import dcp_eval_core as DC
import eval_agci_symbolic_quality as C1
from app.simulation.construction import policy as P
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget
from app.simulation.construction.state import PendingConstruction
from app.simulation.construction.operators import GoalSpec
from app.simulation.geometry import exact as E
from app.simulation.geometry import metric as M

HIST_MANIFEST_PATH = ROOT / "backend/tests/fixtures/planning/deep-compositional-planning/manifests/historical_checkpoints_manifest.json"


def _load_external_split(subdir: str, filename: str) -> dict[str, Any]:
    root = os.environ.get("SESSION2_TMP_ROOT", "").strip()
    if not root:
        pytest.skip("Set SESSION2_TMP_ROOT to run external SS2 split tests")
    path = Path(root) / subdir / "splits" / filename
    if not path.is_file():
        pytest.skip(f"External SS2 split not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def _budget_deep(max_plans: int = 3) -> SearchBudget:
    return SearchBudget(
        max_plans=max_plans,
        max_depth=8,
        max_expanded_states=250,
        max_candidate_operators=600,
        max_wall_clock_ms=2000.0,
        **P.SEARCH_ENGINES["optimized-deep-prereq"],
    )


def _find_multiplan_dev_item(planner: DynamicConstructionPlanner) -> tuple[dict[str, Any], Any]:
    splits = _load_external_split("axo-session2-advanced-construction", "agci_splits.json")
    budget = _budget_deep(3)
    for sp in splits["agci_dev"]:
        it = BG.hydrate_agci_spec(sp)
        res = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=budget)
        if res.status == "GOAL_VERIFIED" and len(res.plans) >= 2:
            return it, res
    raise AssertionError("No multi-plan item found in agci_dev")


@pytest.mark.external_evidence
def test_continuation_checkpoint_and_m0_equivalence() -> None:
    planner = DynamicConstructionPlanner(mode="v2")
    budget = _budget_deep(3)
    it, full_res = _find_multiplan_dev_item(planner)

    ckpt_res = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=budget, stop_after_first_plan=True)
    assert ckpt_res.status == "GOAL_VERIFIED" and len(ckpt_res.plans) == 1
    ckpt = ckpt_res.continuation_checkpoint
    assert ckpt is not None

    cont_res = planner.plan(
        frame=it["frame"],
        goal_specs=it["goal_specs"],
        budget=budget,
        resume_checkpoint=ckpt,
        rekey_on_resume=False,
    )
    assert cont_res.status == "GOAL_VERIFIED"
    assert len(cont_res.plans) == len(full_res.plans)
    assert [p.answer for p in cont_res.plans] == [p.answer for p in full_res.plans]


def _locked_policy(name: str) -> P.ConstructionPolicy:
    entry = json.loads(HIST_MANIFEST_PATH.read_text(encoding="utf-8"))["checkpoints"][name]
    if not os.environ.get("STORAGE_ROOT") and name != "V5_shipped":
        pytest.skip("research checkpoints live under STORAGE_ROOT")
    return DC.load_locked_policy(entry)


def test_a_locked_checkpoint_is_found_by_its_hash_not_by_the_folder_it_was_locked_in(tmp_path, monkeypatch) -> None:
    entry = json.loads(HIST_MANIFEST_PATH.read_text(encoding="utf-8"))["checkpoints"]["V5_shipped"]
    monkeypatch.setenv("STORAGE_ROOT", str(tmp_path))
    moved = {**entry, "path": "Z:\\gone\\axo-construction-policy-v5.json"}
    assert DC.load_locked_policy(moved).artifact["weights_sha256"] == entry["weights_sha256"]
    with pytest.raises(P.PolicyLoadError, match="MISSING_MODEL_ARTIFACT"):
        DC.load_locked_policy({**moved, "file_sha256": "0" * 64})


def test_stage_b_switch_rekeys_and_never_sums_cross_schema_scores() -> None:
    pol_v5 = _locked_policy("V5_shipped")
    pol_93d = _locked_policy("DomainAware_93d")
    assert pol_v5.artifact["feature_schema"] != pol_93d.artifact["feature_schema"]

    planner = DynamicConstructionPlanner(mode="v2")
    it, _ = _find_multiplan_dev_item(planner)

    sb_guide = P.PolicyGuide(policy=pol_93d, **C1._MS_GUIDE_KW, post_first_plan_max_calls=8)
    sa_guide = P.PolicyGuide(
        policy=pol_v5,
        beta=0.5,
        first_plan_only=False,
        stage_b_mode="switch_policy",
        stage_b_guide=sb_guide,
        stage_b_rekey_frontier=True,
    )
    res = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=_budget_deep(3), policy_guide=sa_guide)
    assert res.status == "GOAL_VERIFIED"
    assert len(res.plans) >= 2
    assert sa_guide.stage_switch_event == "SWITCH_STAGE_A_TO_STAGE_B_POLICY"
    assert sa_guide.stage_b_policy_id == pol_93d.model_id
    assert sa_guide.stage_switch_rekey_ms >= 0.0
    assert sa_guide.calls == sa_guide.stage_a_calls + sa_guide.stage_b_calls


@pytest.mark.external_evidence
def test_objective_aware_m0_selector_zero_plan_loss_on_dcp_fresh_dcomp() -> None:
    fresh = _load_external_split("axo-session2-deep-compositional", "dcp_fresh_eval.json")
    planner = DynamicConstructionPlanner(mode="v2")
    for sp in fresh["strata"]["dcp_fresh_deep_prereq"]:
        if not sp["problem_id"].startswith("DCP_FRESH_DCOMP_"):
            continue
        it = BG.hydrate_agci_spec(sp)
        eng_mp3 = P.select_objective_aware_m0_engine(it["frame"], it["goal_specs"], max_plans=3)
        assert eng_mp3 == "optimized-deep-prereq", (sp["problem_id"], eng_mp3)
        r_sel = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES[eng_mp3]))
        assert r_sel.status == "GOAL_VERIFIED" and len(r_sel.plans) >= 1


@pytest.mark.external_evidence
def test_deferred_pending_contradiction_distinguished_from_budget_exhaustion() -> None:
    splits = _load_external_split("axo-session2-advanced-construction", "agci_splits.json")
    base_it = BG.hydrate_agci_spec(splits["agci_dev"][0])
    pts_keys = sorted(base_it["frame"].points.keys())
    a, b = pts_keys[0], pts_keys[1]
    bad_pending = (
        PendingConstruction(req_id="p_mid", operator_id="op.midpoint_segment", input_refs={"a": a, "b": b}, output_label="M_ab_bad"),
        PendingConstruction(req_id="p_bad_pl", operator_id="op.plane_through_three_points", input_refs={"a": a, "b": b, "c": "M_ab_bad"}, output_label="pl_col_bad"),
    )
    frame = replace(base_it["frame"], pending_constructions=bad_pending)
    planner = DynamicConstructionPlanner(mode="v2")
    res = planner.plan(frame=frame, goal_specs=base_it["goal_specs"], budget=_budget_deep(1))
    assert res.status in ("DEGENERATE_CONSTRUCTION", "CONTRADICTORY_CONSTRAINTS")
    assert res.status != "NO_PLAN_FOUND_WITHIN_BUDGET"


def test_mixed_domain_safe_fallback_preserved() -> None:
    pol_93d = _locked_policy("DomainAware_93d")
    guide = P.PolicyGuide(
        policy=pol_93d,
        enforce_trained_domain_guard=True,
        mixed_domain_mode="safe_fallback",
    )
    in_cands = [{"operator_id": "op.connect_segment", "goal_kind": "segment_length", "inputs": {"a": "A", "b": "B"}}]
    out_cands = [
        {"operator_id": "op.connect_segment", "goal_kind": "segment_length", "inputs": {"a": "A", "b": "B"}},
        {"operator_id": "op.unseen_custom_operator", "goal_kind": "segment_length", "inputs": {"a": "A", "b": "B"}},
    ]
    g = (GoalSpec(goal_kind="segment_length", operands={"a": "A", "b": "B"}, length_unit="1"),)
    assert guide.is_in_trained_domain(in_cands, g)
    assert not guide.is_in_trained_domain(out_cands, g)
